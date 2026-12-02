"""Thin wrapper around the Claude API that returns validated Pydantic objects.

We force a single tool call whose input schema is the Pydantic model, so the
model must answer in exactly that shape. Validation errors are fed back once.
"""
from __future__ import annotations

import copy
import json
from typing import TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


def _inline_refs(schema: dict) -> dict:
    """Replace $ref/$defs with inline definitions (simpler for tool schemas)."""
    schema = copy.deepcopy(schema)
    defs = schema.pop("$defs", {})

    def walk(node):
        if isinstance(node, dict):
            if "$ref" in node:
                name = node["$ref"].split("/")[-1]
                return walk(copy.deepcopy(defs[name]))
            return {k: walk(v) for k, v in node.items()}
        if isinstance(node, list):
            return [walk(v) for v in node]
        return node

    return walk(schema)


class LLM:
    def __init__(self, model: str, max_tokens: int = 16000):
        import anthropic  # imported lazily so --offline works without the SDK

        self.client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
        self.model = model
        self.max_tokens = max_tokens

    def structured(self, system: str, prompt: str, schema: type[T], tool_name: str) -> T:
        tool = {
            "name": tool_name,
            "description": f"Return the {schema.__name__} exactly in this structure.",
            "input_schema": _inline_refs(schema.model_json_schema()),
        }
        messages = [{"role": "user", "content": prompt}]

        for attempt in range(2):
            resp = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system,
                tools=[tool],
                tool_choice={"type": "tool", "name": tool_name},
                messages=messages,
            )
            block = next(b for b in resp.content if b.type == "tool_use")
            try:
                return schema.model_validate(block.input)
            except ValidationError as err:
                if attempt == 1:
                    raise
                messages += [
                    {"role": "assistant", "content": resp.content},
                    {
                        "role": "user",
                        "content": [{
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "is_error": True,
                            "content": "Validation failed, fix and call the tool again:\n"
                                       + json.dumps(err.errors(include_url=False), default=str)[:4000],
                        }],
                    },
                ]
        raise RuntimeError("unreachable")
