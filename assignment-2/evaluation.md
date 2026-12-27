# Evaluation protocol

The unit of classification is one paper pair. The denominator for each method is three. Each prediction is compared directly to the category in the unchanged gold JSON with the same pair ID. Success on one field cannot compensate for a mistake on another. The three pairs are a small, deliberately selected case study. They do not support generalisation to unseen papers.

## Baselines and model selection

The six preserved answers in `assignment-1/outputs/` give 1/3 for S1 and 2/3 for S2. Pair 3 splits the two methods. S1 has the higher original explanation ratings, but S2 was selected for its higher exact classification accuracy. The report's original narrative gave S1 an extra correct case. All six file-level predictions remain unchanged.

The retrieval query is the frozen S1 conflicting claim, identical at both depths. That field contains a complete proposition for all three pairs. Several S2 claim fields only name a topic. Using an earlier model hypothesis can bias retrieval toward confirming it. Generation reuses S2 including its worked example and category definitions. A schema asks for the two sides of the explanation with their source IDs. The renderer copies each model-selected ID to every sentence of its field, together with the section and PDF pages. It never substitutes a better citation. The saved output fields preserve the model wording, including mistakes.

Neither search nor generation uses gold categories, gold claims, target phrases, gold explanations or evidence locations. They consume paper metadata, the frozen S1 query and the PDF text. The papers can themselves contain bibliographic discussion of one another. The authors' descriptions of previous work require careful attribution. Prompt selection and earlier exploratory runs used these same pairs. These are descriptive comparisons, with no independent holdout.

## Evidence and judgement

* Compare the standalone conflicting claim to the gold proposition. Full means the disputed relationship and its direction or competing interpretations are identifiable. Partial means an identifiable topic or only part of the contrast. A miss changes the question. Apply this criterion to S2 and both depths independently of the explanation.
* For citation support, inspect only the exact identified passage. Count a citation as correct only when every material assertion in the sentence follows, including attribution, numerical details and conditions. A partial rating receives no full credit. When one field contains multiple sentences, the same source may support one sentence and fail another. An auxiliary list of differences is outside this count.
* evidence.py groups the original evidence fields into 16 selected checks (5, 5 and 6). A hit needs the right side, eligible section and all listed patterns within a single retrieved passage. Repeated matches count once. This proxy can miss paraphrases or match text with the wrong meaning. It measures recovery of selected facts at specified locations, not exhaustive recall or citation correctness. The checks are evaluated after retrieval.
* Passage IDs start with the paper side, followed by its one-based similarity rank within that paper. The index position is zero-based. The page list uses one-based PDF pages. Text extraction can flatten mathematical notation, merge headers or omit details in images. The section detector is tailored to the six PDF outlines. Abstract labels may include front matter.
* Compare the two retrieval depths directly. The historical comparison also changes the prompt format, endpoint and Ollama version. It cannot isolate the causal effect of adding retrieval.

## Reproducing the assessment

The six saved responses are the complete two-depth S2 experiment. The assessment uses sentence-level citations, including repeated use of one model-selected passage when a response field contains two sentences. At depth two, pair 1 contributes four sentences. At depth four each pair contributes two. AI-assisted support counts are 3/8 and 2/6 respectively. Partial grades receive no full credit.

Claim judgements refer to the central disputed proposition. The four-passage emergence claim identifies a sharp unpredictable change, matching the central proposition. Its blanket wording about scaling laws is stronger than Wei's narrower point about simple extrapolation. This is the only full claim under the rubric. A stricter rule rejecting that wording would reduce the count from 1/3 to 0/3 without changing type accuracy.

The submitted A1 claim marks are historical. The new comparison scores the standalone S2 claim field consistently. Pair 1 names NCF effectiveness without saying which method wins. Pair 2 mixes the scaling prescription and sample efficiency. Pair 3 names emergence without describing the measurement dispute. All three are partial under this stricter rule. This changes neither the historical labels nor the historical type scores.

| Selected gold evidence recovered | First two per paper | First four per paper |
|---|---|---|
| 1A He | None | None |
| 1B Rendle | None | B4, section 3.3.2, MF versus NeuMF |
| 2A Kaplan | A2, section 1.1, stopping early | A2 and A3, section 1.2, exponent 0.73 |
| 2B Hoffmann | None | None |
| 3A Wei | None | A4, section 2, emergence definition |
| 3B Schaeffer | None | None |

The total rises from 1/16 to 4/16. The two Hoffmann passages at depth two discuss the equal-scaling result but omit Table 2's coefficients. Likewise, Schaeffer's abstract explains the metric hypothesis without the particular experiments specified by the gold evidence. These are examples of useful context that the location-specific checks intentionally exclude.

Run the commands in the README. The frozen AI-assisted sentence judgements in assessment.csv are linked to exact output text. They are provisional until checked by the student. The software checks identity and totals. No automated test certifies semantic correctness. Changed statements require a new review. The original source documents are linked in the README and gold files.
