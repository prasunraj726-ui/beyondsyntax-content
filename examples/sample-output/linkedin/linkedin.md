# LinkedIn: Your RAG Chatbot Quotes Last Year's Policy. Why?

## Post

Your RAG chatbot quotes a policy that changed six months ago. The new PDF is in the index. What do you fix?

I see teams reach for fine-tuning here. It's usually the wrong layer.

In RAG, the model doesn't know your policy. It reads whatever the retriever hands it. If two versions of a policy are indexed, they are almost the same text, so they sit almost on top of each other in embedding space. A query like "how many days of leave" is equally close to both. Similarity has no idea which one is in force.

The trade-off:
→ Fine-tuning: expensive, slow to update, and it still answers from whatever is retrieved.
→ Better embeddings: won't separate two near-identical texts.
→ Metadata filtering: cheap and exact, but needs discipline at ingestion.

What I check, in order:
1. Log the retrieval trace for the failing question: doc IDs, versions, scores.
2. Old doc in the top results? It's indexing or freshness.
3. New doc retrieved but answer still old? Look at the prompt and conflicting context.
4. Fix: effective_date + superseded_by on every chunk, filter before ranking.
5. Add a regression eval whose answer depends on the latest version.

Principle: a RAG system is only as current as what it retrieves.

Where does your team enforce freshness: at ingestion, at query time, or both?

#RAG #AIEngineering #LLM

_1319 characters_

## Poll

**Your RAG bot quotes an outdated policy. What do you check first?**

- Fine-tune the model
- Retrieval & indexing
- Raise temperature
- Rewrite the prompt

## Discussion prompt

Have you shipped a RAG system where document versions mattered? How did you handle superseded documents?

## First comment (link)

Full walkthrough with runnable code and a debugging challenge: https://beyondsyntax.example/lessons/rag-chatbot-outdated-policy

## Follow-up comment (post 24-48h later)

Poll explanation: retrieval and indexing is the right first check. Log which chunks came back. If the old version is there, filter on effective date and superseded status before ranking. If the new version came back but the answer is still old, look at conflicting context in the prompt. Fine-tuning and temperature don't change which documents the model reads.
