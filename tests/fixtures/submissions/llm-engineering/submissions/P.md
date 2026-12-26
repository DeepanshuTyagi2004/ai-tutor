# Policy answers

No vector store. Full-text search finds sections, and a small model reads many of them in full.

**Why.** Policy questions turn on exact terms: form numbers, grade names, leave types. The weakness of word search is different wording, so a model rewrites the question, and a long, cheap context forgives a poor ranking.

**Index.** Documents are split at their own headings into sections of about 800 tokens (200,000 in all), each with its title and the groups that may open it. The change feed re-indexes a changed document within 2 minutes; there are no embeddings to rebuild.

**Question.** The small model turns it into three queries, using a glossary of company terms (500 tokens in, 60 out). The three searches run together, filtered by the reader's groups. The best 30 whole sections are then checked against the live rights system, since the index may lag, and only allowed ones go on.

**Answer.** The small model gets the 30 sections (24,500 tokens with the instructions). It first writes up to 60 tokens of exact quotes with section numbers, then an answer that uses only what it quoted. If no quote settles the question, it is told to write none. Code checks that each quote is word for word in a section that was sent. Nothing is shown until then. No quote, or a failed check, gives "the documents I can search do not answer this". The quotes and their sections are the citations.

**Time.** Rewrite 0.5 + 500/40,000 + 60/150 = 0.91 s; search 0.1; rights 0.05; first token 0.5 + 24,500/40,000 = 1.11; quotes 60/150 = 0.4. The answer starts at about 2.6 s.

**Cost.** Rewrite $0.00024; input 24,500 x $0.30/M = $0.00735; output 360 x $1.50/M = $0.00054. About $0.0081.

**Load.** 20 x (24,500 + 500) = 500,000 input tokens/s, half the model's limit.

**Quality.** 250 real questions with the right sections marked, 50 of them unanswerable and 30 asked by users without rights. A release needs the right section among the 30 for 95%, no invented answer, no forbidden section sent, and 90% of sampled answers judged supported by their quotes.

**Trade-off.** More reading per question than a reranked design, in exchange for one index and no embedding pipeline.
