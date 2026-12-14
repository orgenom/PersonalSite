+++
title = "Opinonion"
summary = "Fact or opinion, sentence by sentence, in Chrome."
year = 2026
updated = 2026-12-14
stack = ["TypeScript", "Python", "PyTorch", "ONNX", "Transformers.js"]
status = "building"
order = 15
atlas = "opinonion"
aside = ["what-the-decision-models-are-asked"]
wide = ["how-it-shrank"]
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

## what the decision models are asked

<figure class="asks">
<figcaption class="asks__lead">One real article from the training corpus, as the teachers saw it. The whole article goes in once as context, then every question is asked against it.</figcaption>
<div class="asks__block">
<p class="asks__tag">context <span>sent once</span></p>
<p class="asks__quote">You are labeling how each sentence of a news or opinion article is presented. … Judge each sentence in the context of the whole article. Decision order (stop at the first that applies):</p>
<ol class="asks__order">
<li>No claim at all <b>context</b></li>
<li>Voiced by someone other than the author <b>attributed_claim</b></li>
<li>The author's own prediction or conjecture <b>speculation</b></li>
<li>The author evaluates <b>opinion</b></li>
<li>Otherwise <b>asserted_claim</b></li>
</ol>
<div class="asks__doc"><span>Title: A Case Study in Competition</span><span>[S1] … [S18]</span><span class="is-on">[S19] Consumers will undoubtedly continue to experience these benefits as more projects are completed.</span><span>[S20] … [S24]</span></div>
</div>
<div class="asks__block">
<p class="asks__tag">per sentence <span>24 × 2 questions</span></p>
<div class="ask">
<p class="ask__q"><code>s19</code> Classify sentence [S19]: “Consumers will undoubtedly continue to experience these benefits as more projects are completed.”</p>
<ul class="ask__opts">
<li class="is-top" title="the author's own prediction, guess or hedged conjecture"><span class="ask__opt">speculation</span><span class="ask__bar" style="--p: 0.853"></span><span class="ask__p">0.85</span></li>
<li title="the author's own opinion, judgment, recommendation, sarcasm or loaded framing"><span class="ask__opt">opinion</span><span class="ask__bar" style="--p: 0.119"></span><span class="ask__p">0.12</span></li>
<li title="a factual claim the author states in their own voice"><span class="ask__opt">asserted_claim</span><span class="ask__bar" style="--p: 0.024"></span><span class="ask__p">0.02</span></li>
<li title="a claim, quote or opinion attributed to a named or unnamed source"><span class="ask__opt">attributed_claim</span><span class="ask__bar" style="--p: 0.002"></span><span class="ask__p">0.00</span></li>
<li title="a heading, transition, byline, or sentence with no claim in it"><span class="ask__opt">context</span><span class="ask__bar" style="--p: 0.002"></span><span class="ask__p">0.00</span></li>
</ul>
</div>
<div class="ask">
<p class="ask__q"><code>t19</code> Persuasion technique in [S19]</p>
<ul class="ask__opts">
<li class="is-top" title="more certainty than the evidence allows (clearly, everyone knows, will definitely)"><span class="ask__opt">certainty_mismatch</span><span class="ask__bar" style="--p: 0.911"></span><span class="ask__p">0.91</span></li>
<li title="presupposes a contested premise, states motives as fact, hides who acted"><span class="ask__opt">slanted_framing</span><span class="ask__bar" style="--p: 0.028"></span><span class="ask__p">0.03</span></li>
<li title="plain reporting, fair attribution, honest hedging, or no persuasive move"><span class="ask__opt">none</span><span class="ask__bar" style="--p: 0.027"></span><span class="ask__p">0.03</span></li>
<li title="one cause for a complex outcome, false either/or, slippery slope, straw man"><span class="ask__opt">faulty_reasoning</span><span class="ask__bar" style="--p: 0.010"></span><span class="ask__p">0.01</span></li>
</ul>
<p class="ask__more">+ vague_sourcing, misleading_numbers, appeal, loaded_language, each under 0.01</p>
</div>
</div>
<div class="asks__block">
<p class="asks__tag">per article <span>2 questions</span></p>
<div class="ask">
<p class="ask__q"><code>doc_genre</code> What kind of article is this, as a whole?</p>
<ul class="ask__opts">
<li class="is-top" title="column, editorial, op-ed, review, or advocacy arguing a position"><span class="ask__opt">opinion</span><span class="ask__bar" style="--p: 0.957"></span><span class="ask__p">0.96</span></li>
<li title="interprets or explains events, with the author drawing conclusions"><span class="ask__opt">analysis</span><span class="ask__bar" style="--p: 0.036"></span><span class="ask__p">0.04</span></li>
<li title="mainly reports events and what people said"><span class="ask__opt">news_report</span><span class="ask__bar" style="--p: 0.004"></span><span class="ask__p">0.00</span></li>
<li title="satire, press release, listing, interview transcript, or anything else"><span class="ask__opt">other</span><span class="ask__bar" style="--p: 0.003"></span><span class="ask__p">0.00</span></li>
</ul>
</div>
<div class="ask">
<p class="ask__q"><code>doc_headline</code> How does the title relate to the body of the article?</p>
<ul class="ask__opts">
<li class="is-top" title="the title states what the body supports, with similar certainty"><span class="ask__opt">fair</span><span class="ask__bar" style="--p: 0.915"></span><span class="ask__p">0.92</span></li>
<li title="the title withholds the key fact to tease, or uses a hook the body does not back"><span class="ask__opt">clickbait</span><span class="ask__bar" style="--p: 0.043"></span><span class="ask__p">0.04</span></li>
<li title="the title claims more, or more certainly, than the body supports"><span class="ask__opt">overstates</span><span class="ask__bar" style="--p: 0.042"></span><span class="ask__p">0.04</span></li>
</ul>
</div>
</div>
<p class="asks__foot">50 questions for this 24-sentence article. Each answer is a probability per option; Gemini Decisions' and Jev's answers are averaged, and that average is what the student learns. Article: <a href="https://fee.org/articles/a-case-study-in-competition/" target="_blank" rel="noopener">“A Case Study in Competition”</a>, FEE, CC BY 4.0.</p>
</figure>

## how it shrank

<figure class="towers">
<div class="towers__intro">
<p class="towers__title">The same 184M-weight student, four ways</p>
<p class="towers__note">Each row is one part of the model: the word embeddings at the bottom, the 12 transformer layers, then the output heads on top. A block's top face scales with its size in bytes. Brighter means more bits per weight.</p>
<div class="towers__legend"><span class="towers__ramp"></span><span>bits per weight</span><span class="towers__ticks"><span>4</span><span>8</span><span>16</span><span>32</span></span></div>
</div>
<div class="towers__plot">
<ol class="towers__heads">
<li>32-bit export</li>
<li>int8 everything<b>breaks it</b></li>
<li>int8 embeddings only</li>
<li class="is-on">4-bit layers, int8 embeddings<b>shipped</b></li>
</ol>
<img class="towers__art" src="static:projects/opinonion/towers.svg" width="600" height="214" alt="Four towers of stacked blocks. The 32-bit export stands on a wide slab of word embeddings under a thick tower of 12 layers. Making everything int8 shrinks both; int8 embeddings alone shrink only the slab; the shipped file pairs the small slab with the thinnest tower.">
</div>
<table class="towers__table">
<colgroup><col><col><col><col><col></colgroup>
<thead><tr><th>On a desktop CPU</th><th>32-bit</th><th>int8</th><th>int8 emb.</th><th class="is-on">shipped</th></tr></thead>
<tbody>
<tr><td>File on disk</td><td>739 MB</td><td>244 MB</td><td>444 MB</td><td class="is-on">212 MB</td></tr>
<tr><td>Memory while running</td><td>1,028 MB</td><td>452 MB</td><td>713 MB</td><td class="is-on">424 MB</td></tr>
<tr><td>Speed, sentences a second</td><td>28.9</td><td>35.3</td><td>29.6</td><td class="is-on">22.8</td></tr>
<tr><td>Five-way macro-F1, 300 sentences</td><td>0.759</td><td>0.023</td><td>0.757</td><td class="is-on">0.784</td></tr>
<tr><td>Yes/no macro-F1, 2,076 sentences</td><td>0.798</td><td>0.391</td><td>0.800</td><td class="is-on">0.797</td></tr>
</tbody>
</table>
<p class="towers__foot">The int8 and 4-bit layers each keep two 768×768 attention weights at 32 bits (the exporter copies them for DeBERTa's relative-position attention), so the 4-bit layers average 10.4 bits per weight. Memory and speed: onnxruntime on a Ryzen 9 5900X, 4 threads, batches of 16, best of three runs. The 4-bit file is the smallest but not the fastest on a CPU, since it unpacks its weights as it goes. The extension runs the same 212 MB file in the browser with Transformers.js. The 32-bit scores are the PyTorch checkpoint's.</p>
</figure>
