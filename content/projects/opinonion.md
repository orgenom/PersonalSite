+++
title = "Opinonion"
summary = "Fact or opinion, sentence by sentence, in Chrome."
year = 2026
updated = 2026-12-14
stack = ["TypeScript", "Python", "PyTorch", "ONNX", "Transformers.js"]
status = "building"
order = 15
atlas = "opinonion"
private = true
+++

## description

Chrome extension which uses a locally-run decision model to mark sentences as either presented facts or opinion, explaining each call on hover. A persuasion meter counts loaded language, hedging and vague sourcing, all running locally on your machine.

## how I built it

1. **Picked the approach.** Decision models (Gemini Decisions, Jev and others) score typed questions in one pass and return calibrated probabilities. Each article goes in as the context, with one question per sentence, so every call sees the whole article. They are too slow and costly to run on every page, so they became teachers for a small model that runs in the browser.
2. **Built an eval set.** 300 news sentences from the CheckThat! 2025 subjectivity task, labelled five ways: asserted claim, attributed claim, opinion, speculation and context. All 2,076 English CheckThat! sentences check the yes/no version, where the best published system scores 0.81 macro-F1.
3. **Picked the teachers.** Gemini Decisions scored 0.81 five-way and Jev 0.80. Averaging their probabilities beat both: 0.82 five-way and 0.83 yes/no.
4. **Labelled a corpus.** The teachers labelled 4,600 Global Voices and FEE articles, both licensed for reuse: about 260,000 sentences, each with a label and a persuasion technique, plus each article's type and whether its headline is fair.
5. **Distilled a student.** A DeBERTa-v3-base model learned all four outputs at once from the averaged labels, on my RTX 3080 Ti. It scores 0.78 five-way, within 0.03 of Gemini, and 0.80 yes/no. The same model untrained scores 0.04 and 0.39.
6. **Shrunk it for the browser.** Plain int8 quantisation broke it (five-way 0.76 to 0.02). 4-bit weights with int8 embeddings kept the full score at 212 MB. The extension downloads it once and runs it with Transformers.js: no server, no API key, and the page never leaves the machine.

| Model | Yes/no, 2,076 sentences | Five-way, 300 sentences |
|---|---|---|
| Untrained student | 0.39 | 0.04 |
| Zero-shot NLI classifier | 0.50 | 0.18 |
| v1 student (small, one teacher) | 0.785 | 0.725 |
| **v2 student (base, two teachers, 4-bit)** | **0.797** | **0.784** |
| Jev | 0.820 | 0.801 |
| Gemini Decisions | 0.808 | 0.813 |
| Gemini + Jev averaged | 0.826 | 0.824 |

Scores are macro-F1. The v1 row is the model before compression; the int8 file v1 shipped scored 0.66 five-way.
