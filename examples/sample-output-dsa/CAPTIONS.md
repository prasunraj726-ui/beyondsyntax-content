# DSA Challenge #002: Find the duplicate. No extra space.

Status: **awaiting_approval** · Tests: 7/7 cases passed (case 0 is the slide example)

## Post 1: Challenge caption

DSA Challenge #002 · Medium · Fast & Slow Pointers 🧩

The obvious math trick gives 14. The answer is hiding in a loop.

You get n+1 numbers, each between 1 and n, so at least one value repeats. It might repeat many times. Return the repeated value, without changing the list and using only constant extra memory.

Swipe for 2 hints 👉

💬 Pick your level and answer in the comments:
1️⃣ Why does the sum trick give 14?
2️⃣ Solve in O(n) time, O(1) space
3️⃣ Why must the walk start at index 0?

🏆 First full solve gets a shout-out on tomorrow's post. Clearest explanation picks the next challenge.

#dsa #leetcode #codinginterview #algorithms #fastslowpointers #datastructures #placementprep #beyondsyntax

## Post 2: Walkthrough caption

Challenge #002, fully explained 🧠

The trap: sum(nums) − n(n+1)/2 → It assumes 1..n all appear and the duplicate appears exactly twice. Here 4 is missing and 9 appears three times: 59 − 45 = 14.

Swipe to see it in real life, the core concepts, a step-by-step trace, the code and what interviewers ask next.

💡 When values point to indices, the array is a linked list. A duplicate means a loop.

Same pattern, other problems:
→ Detect where a linked list's cycle begins
→ Check if a number is 'happy'
→ Find the cycle in a functional graph

💾 Save this for your interview prep.

#dsa #leetcode #codinginterview #algorithms #fastslowpointers #datastructures #placementprep #beyondsyntax

## Answer key (don't post until the walkthrough)

- L1: Sum trick assumes exactly one extra copy and nothing missing; here 4 is missing and 9 appears 3 times.
- L2: Floyd's cycle detection on i → nums[i]: O(n) time, O(1) space.
- L3: Values are 1..n so nothing points to index 0; it's outside the cycle, so the walk enters the cycle at the duplicate.

Time O(n) · Space O(1)

## Before you post

- [ ] Read every slide once; check the trace numbers against the example
- [ ] Run the code yourself: tests already passed, but you are the final check
- [ ] Set winners: `python run.py dsa winners output/dsa/002-find-the-duplicate --first @x --clearest @y --boss @z`
