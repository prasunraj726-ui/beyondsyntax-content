# Instagram: Your RAG Chatbot Quotes Last Year's Policy. Why?

## Caption

Your RAG chatbot says 12 days of leave. The policy changed to 18 in April. The new PDF is uploaded. What's going on?

Here's the thing most people miss: the model never "knows" your policy. It only sees what your retriever hands it. And two versions of the same policy look almost identical to an embedding model, so similarity search can happily return the old one.

Fix it in the retrieval layer, not the model: store effective_date and superseded_by on every chunk, filter to current documents, then rank.

What would you check first: A, B or C? Comment your answer, then swipe for the reveal.

Full lesson with runnable code and a hands-on challenge: link in bio.

#rag #aiengineering #llm #generativeai #vectordatabase #machinelearning #softwareengineering #beyondsyntax

## Alt text

A 9-slide carousel explaining why a RAG chatbot quotes an outdated policy: both versions are in the index, similarity search can't tell them apart, and the fix is filtering on effective date and superseded status before ranking.

## Carousel slides

1. **[hook] Your RAG chatbot quotes last year's policy. Why?**  
   The new PDF is uploaded. The bot still says 12 days of leave. The real answer is 18.
2. **[question] What would you check first?**
   - A. Fine-tune the model
   - B. Retrieval freshness & indexing
   - C. Increase the temperature
3. **[clue] The model never 'knows' your policy.**  
   It only sees the chunks your retriever hands it at question time.
4. **[clue] Both PDFs are in the index.**  
   2024 and 2026 versions are almost identical, except for one number.
5. **[reveal] B: check what was retrieved**  
   Similarity search can't tell two near-identical versions apart. The old one gets retrieved, so the answer is old.
   - A. Fine-tune the model
   - B. Retrieval freshness & indexing
   - C. Increase the temperature
6. **[insight] Freshness is a filter, not a vibe**  
   Store effective_date and superseded_by on every chunk. Filter to current docs first, then rank by similarity.
7. **[code] The fix in 3 lines**
8. **[challenge] Your turn**  
   Bot says ₹50k laptop limit. Policy says ₹70k. Top result: it-policy-2025.pdf (0.91). What do you fix, and how do you prove it stays fixed?
9. **[cta] Debug it yourself**  
   Full lesson, runnable code and the challenge solution: link in bio. Next: why your vector DB isn't enough.

## Story frames

1. **quiz**: Your RAG bot quotes an outdated policy. First thing to check?. Sticker options: Fine-tune, Retrieval & index, Temperature
2. **slider**: How sure are you about your answer?.
3. **reveal**: Check retrieval first. The model can only be as current as what it retrieves..
4. **question_box**: What's the weirdest bug your RAG app has thrown?.

## Reel script

**Hook:** Your chatbot just told an employee the wrong leave policy. Here's why.

- 0-3s: Show the bot answering '12 days'. Text: 'Policy says 18.'
- 3-10s: 'Is it the model? Fine-tune? Temperature?' Cross them out.
- 10-20s: Show two near-identical PDFs landing in the same spot in vector space.
- 20-30s: Show the 3-line metadata filter. Old doc greyed out.
- 30-38s: Bot now answers '18 days'. 'Freshness is a retrieval problem.'

**On-screen text:** Bot: 12 days ❌ / Policy: 18 days / Both PDFs are indexed / Filter, then rank / Bot: 18 days ✅

**CTA:** Full lesson and a debugging challenge: link in bio.
