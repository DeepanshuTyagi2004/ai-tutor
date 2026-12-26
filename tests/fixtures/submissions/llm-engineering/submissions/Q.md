# Policy answers

Filtered hybrid search, a large model, and a cache for repeated questions.

**Index.** 40,000 documents x 4,000 tokens, cut into 400-token passages, gives 400,000 passages, each with a vector, its words and the groups that may open its document. Embedding the whole set once costs 160M x $0.02/M = $3.20. The change feed re-indexes a changed document within 5 minutes.

**Search.** Staff use both exact terms and their own words, so keyword and vector search run together. Both are filtered to the reader's groups inside the query, so a passage the reader may not open is never a candidate. The top 8 are checked once more against the live rights system, which covers an index that lags.

**Answer.** The large model, chosen because policy exceptions are easy to lose, gets 4,000 tokens (instructions and 8 passages) and must put a passage number after each sentence; the server drops a sentence without a valid one. If the best match is weak, or the model reports that the passages do not answer, we say "I could not find this in the documents" and do not guess.

**Cache.** Staff ask the same things, above all after an announcement. A finished, cited answer is stored under the question's text (lower case, punctuation removed). The next person who asks the same question gets it at once, with its citations and without a model call. An entry lives 5 minutes and is dropped sooner if a cited document changes, so a change is used within 10 minutes.

**Time.** Without a cache hit: search 0.1 + rights 0.05 + first token 0.5 + 4,000/20,000 = 0.7, then about 0.5 for the first sentence: 1.35 s. A hit takes under 0.1 s.

**Cost.** 4,000 x $3/M + 300 x $15/M = $0.0165 per miss, so every question is inside the budget, and the average falls with each hit.

**Load.** At most 20 x 4,000 = 80,000 input tokens/s.

**Quality.** 200 questions with their right passages, including 40 that have no answer and questions from users with narrow rights. Each release must find the right passage in the top 8 for 90%, invent nothing on the unanswerable ones, and pass a human reading of 50 answers for support.

**Trade-off.** I skip a reranker to keep the path short. The cache adds one component and saves the most on the busiest days.
