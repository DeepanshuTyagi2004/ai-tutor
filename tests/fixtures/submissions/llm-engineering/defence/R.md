**On revoked access:** The index may lag by 5 minutes, so the 50 candidates are checked against the live system before reranking. Nothing forbidden reaches the model.
**On the threshold:** I set it from the 40 unanswerable questions and the answerable ones, and accept some false "not found".
**On a sentence with a number that does not support it:** The server cannot tell. The reviewed sample measures it, and a release needs 95%.
**On the large model:** It fits the budget at $0.0175, and keeping strictly to the passages matters most here. The test set can tell whether a cheaper one would do.
**On the model being down:** We show the found passages with their links and no written answer.
**On documents that contradict each other:** The model cites both and says that they disagree.
