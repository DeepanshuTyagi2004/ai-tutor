**On different wording:** The rewrite adds synonyms from the glossary, and 30 sections is wide. If recall on the test set falls under 95%, the release stops.
**On revoked access:** The live check runs on every question before any text reaches the model, so a stale index cannot leak.
**On a quote that exists but does not support the answer:** The check cannot catch that. The reviewed sample measures it.
**On the wait before the first word:** The quotes are written and checked first; my 2.6 s includes that.
**On 30 sections being too much to read:** It costs under a cent and 1.11 s to the first token, both inside the limits.
**On new documents:** They come through the same feed, within 2 minutes.
