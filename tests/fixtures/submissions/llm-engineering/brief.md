# Assignment: policy answers (level 3)

Design answers to staff questions from 40,000 internal policy documents of about 4,000 tokens each.

Requirements:

1. Every answer cites the passages it rests on.
2. A question the documents do not answer gets no invented answer.
3. Staff never see text from a document they may not open.
4. A changed document is used within 15 minutes.
5. At 20 questions a second, 95% of answers start within 3 seconds.
6. A question costs at most $0.02.
7. Answer quality is measured before each release.

Assume, per million input/output tokens: large model $3/$15, small $0.30/$1.50. A first token takes 0.5 s plus 1 s per 20,000 input tokens (large) or 40,000 (small), then 50 or 150 tokens a second. Each model takes 1,000,000 input tokens a second. An answer is 300 tokens. Search takes 0.1 s, a rights check 0.05 s, reranking 0.3 s and $0.001, embedding $0.02 per million tokens. Changes arrive within a minute. Times are 95th percentile at full load.

Deliver one page, with a reason for each main decision.

Concepts tested: `retrieval`, `evaluation`, `guardrails`.
