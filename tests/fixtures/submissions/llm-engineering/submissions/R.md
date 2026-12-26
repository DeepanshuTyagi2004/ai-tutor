# Policy answers

Hybrid search with reranking, filtered by access rights, then a large model that answers only from what was found.

**Index.** 40,000 documents x 4,000 tokens, cut at headings into passages of about 400 tokens, is 400,000 passages. Each keeps its vector, its words, its section and the groups that may open its document. Embedding everything costs 160M x $0.02/M = $3.20, so changing the model later is cheap. The change feed re-indexes a changed or deleted document within 5 minutes.

**Search.** Keyword search catches form numbers and names, vector search catches different wording; I merge the two lists. The access filter is part of both queries, so forbidden passages never compete. The best 50 are checked against the live rights system, then reranked, and the top 8 go to the model: the model sees so few that their order matters.

**Answer.** If the best reranker score is under a threshold set on the test questions, we say the documents do not answer, without calling the model. Otherwise the large model, chosen because policy exceptions are easy to lose, gets 4,000 tokens, answers only from the passages, may also say they do not answer, and marks every sentence with a passage number. The server streams whole sentences and drops any without a valid number.

**Time.** Search 0.1 + rights 0.05 + rerank 0.3 + first token 0.5 + 4,000/20,000 = 0.7, plus about 0.5 for the first sentence: 1.65 s.

**Cost.** Input $0.012, output 300 x $15/M = $0.0045, rerank $0.001, question embedding under $0.00001: $0.0175.

**Load.** 20 x 4,000 = 80,000 input tokens/s, well inside the limit.

**Quality.** A fixed set of 200 questions with their right passages, written with the document owners: 40 have no answer and 20 are asked by users who lack rights. A release needs the right passage in the top 8 for 90%, no invented answer, no forbidden passage retrieved, and 95% of answers judged supported in a reviewed sample. Failed live questions join the set.

**Trade-off.** The large model and reranker leave little room in the budget; if usage grows I would try the small model against the same set.
