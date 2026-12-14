+++
title = "Opinonion"
summary = "Fact or opinion, sentence by sentence, in Chrome."
year = 2026
updated = 2026-12-13
stack = ["TypeScript", "Python"]
status = "prototype"
order = 50
atlas = "opinonion"
private = true
+++

## description

Chrome extension which reads an article and marks each sentence as presented as fact or as opinion, explaining each call on hover. A persuasion meter counts loaded language, hedging and vague sourcing. It says how a sentence is presented, never whether it is true.

## features

Offline rules baseline in the browser; hosted and local model backends to compare against it.

## plan

1. **Hosted model:** prototype on a hosted decision model.
2. **Eval set:** pick the best teacher by score.
3. **Teacher labels:** label a few thousand allowed articles.
4. **Student in the browser:** distil to a small model, ONNX, no server or key.
