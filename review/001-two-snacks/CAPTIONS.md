# DSA Challenge #001: Two snacks. One budget.

Status: **awaiting_approval** · Tests: 8/8 cases passed (case 0 is the slide example)

## Post 1: Challenge caption

DSA Challenge #001 · Easy · Arrays & Hashing 🧩

You have ₹100. Which two snacks spend it exactly?

Prices are listed in rupees. Return the zero-based positions of two different snacks that add up to your budget. Return an empty list if there is no match.

Swipe for 2 hints 👉

💬 Pick your level and answer in the comments:
1️⃣ Why does one ₹50 snack fail?
2️⃣ Can you solve it in one pass?
3️⃣ Why keep the first index for each price?

Explain your reasoning so others can learn from it.

#dsa #codinginterview #algorithms #arrayshashing #beyondsyntax

## Post 2: Walkthrough caption

Challenge #001, fully explained 🧠

The trap: Search the entire list, including the current snack → With [50, 70] and ₹100, the only ₹50 is the snack you just picked. You would count it twice.

Swipe to see it in real life, the core concepts, a step-by-step trace, the code and what interviewers ask next.

💡 Look up the missing price before storing the current price.

Same pattern, other problems:
→ Find two prices with a fixed difference
→ Count all pairs that meet the budget

💾 Save this for your interview prep.

#dsa #codinginterview #algorithms #arrayshashing #beyondsyntax

## Answer key (don't post until the walkthrough)

- L1: One index cannot be used twice.
- L2: Check the complement in a dictionary before adding each price.
- L3: It breaks ties in favor of the earliest starting position.

Time O(n) average · Space O(n)

## Before you post

- [ ] Read every slide once; check the trace numbers against the example
- [ ] Run the code yourself: tests already passed, but you are the final check
- [ ] Set winners: `python run.py dsa winners output/dsa/001-two-snacks --first @x --clearest @y --boss @z`
