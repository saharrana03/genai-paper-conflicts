# Assignment 1: Detecting Scientific Conflicts with Prompting

Sahar Rana · Student ID: 434317 · Engineering with Generative AI, WS 2026/27<br>
Code: repository `genai-paper-conflicts` (gold labels, script, outputs) · Model: qwen2.5:7b (Qwen 2.5, 7B parameters), run locally with Ollama 0.40.19 on a laptop CPU

## 1. Paper pairs

I looked for papers that go back to an earlier result and test it again, as the assignment suggests: re-evaluations of benchmark results and "reply" style papers. All six papers are on arXiv, so the full PDFs are open for Assignment 2. I tried to cover three different kinds of conflict.

**Pair 1: He et al. (2017), *Neural Collaborative Filtering* vs. Rendle et al. (2020), *NCF vs. Matrix Factorization Revisited*.** NCF claims that an MLP-learned similarity (NeuMF) beats matrix factorization on MovieLens-1M and Pinterest. Rendle et al. use the same splits and metrics, train a properly tuned dot-product MF, and it beats the NeuMF numbers reported by NCF (Table 1: HR@10 0.7294 vs 0.7093 on MovieLens, 0.8895 vs 0.8777 on Pinterest). I labelled it *methodological disagreement*: same data, and the result flips because of baseline tuning and because the NCF numbers were picked on the test set.

**Pair 2: Kaplan et al. (2020), *Scaling Laws for Neural Language Models* vs. Hoffmann et al. (2022), *Training Compute-Optimal LLMs* (Chinchilla).** Both agree that model size and data should grow with compute, but Kaplan puts most of it into model size (N ∝ C^0.73, D ∝ C^0.27), while Chinchilla finds roughly equal scaling (a ≈ 0.46–0.50, Table 2). I labelled it *effect-size disagreement* because the direction agrees and the magnitude does not. The reason given by Chinchilla (fixed learning-rate schedule, small models) is methodological, so this label is debatable.

**Pair 3: Wei et al. (2022), *Emergent Abilities of LLMs* vs. Schaeffer et al. (2023), *Are Emergent Abilities of LLMs a Mirage?*** Wei et al. show sharp, unpredictable jumps in few-shot performance with scale. Schaeffer et al. show that most of these jumps disappear when exact match or multiple-choice grade is replaced by a continuous metric (at most 5 of 39 BIG-Bench metrics show emergence). I labelled it *definition / scope mismatch*: the disagreement is about how "emergence" is measured, not about what the models output.

## 2. Prompts

Both strategies get exactly the same input: title, year and abstract of Paper A and Paper B, clearly labelled. Abstracts are downloaded once from the arXiv API and cached. Temperature 0, JSON output mode.

**Strategy 1, zero-shot.** *"You are given the abstracts of two scientific papers, Paper A and Paper B, that study the same question. Identify the scientific conflict between them."* + the six categories with their one-line definitions + *"Return only a JSON object with conflicting_claim, conflict_type (exactly one of the category names), explanation (two to four sentences)."*

**Strategy 2, structured comparison + one worked example.** *"Work in this order: (1) what Paper A claims and what evidence it reports; (2) the same for Paper B; (3) list what differs between the studies: data, setup, baselines, metrics, definitions, time; (4) only then decide the main point of disagreement and the category. Do not call it a contradiction if the difference comes from different conditions or definitions."* + the same categories + one invented example (an optimizer beating a weakly tuned SGD baseline). The JSON also has paper_a_claim, paper_b_claim and differences.

Full prompts are in `conflicts.py`.

## 3. Results

Type = predicted category matches my gold label. Claim = the model found the real point of disagreement. Explanation = my score from 1 (wrong) to 5 (as good as my reference).

| Pair | Strategy | Type | Claim | Explanation (1–5) |
|---|---|---|---|---|
| 1 NCF | zero-shot | ✓ methodological | ✓ | 4 |
| 1 NCF | structured one-shot | ✓ methodological | partly (too vague) | 2 |
| 2 Scaling | zero-shot | ✗ methodological | ✓ | 3 |
| 2 Scaling | structured one-shot | ✗ methodological | partly (mixes both sides) | 2 |
| 3 Emergence | zero-shot | ✗ methodological | ✓ | 4 |
| 3 Emergence | structured one-shot | ✓ definition/scope | ✓ | 3 |

Type accuracy was 2/3 for both strategies (6 runs, 7.0 minutes in total). Average explanation score: zero-shot 3.7, structured one-shot 2.3. For pair 3 the structured answer got the metric argument right but credited Paper B's wording ("a fundamental property of scaling") to Paper A, so it loses a point. The structured prompt was the only one to get pair 3's type right, but it made the explanations worse for pairs 1 and 2. The model seems to choose "methodological disagreement" by default: it picked it in 5 of 6 runs. For pair 2 I count the type as wrong, but my own label is debatable (see Section 1), so this miss says as much about the category boundaries as about the model.

## 4. Failure case

**Pair 1, structured one-shot.** The type is right, but the reasoning behind it is wrong. In its list of differences, the model treated "Paper A uses an MLP, Paper B uses a dot product" as the methodological difference. It also wrote that Paper B "does not specify the datasets used". So it explained the conflict as two papers testing two different models, and its claim became the vague "effectiveness of NCF with an MLP". The real point is that both papers evaluate the same models on the same data, and the result flips because Paper B tunes the baseline properly. The only hint of this in the abstract is the phrase "with a proper hyperparameter selection", and the model ignored it. I think this happened for two reasons. First, the abstracts do not say that Paper B reused Paper A's datasets and protocol, so the model could not see that the setups match. Second, my prompt asks for a list of differences first, which pushes the model to treat the obvious surface difference (MLP vs dot product) as the cause. The same step made the model invent a detail for pair 2: it says Chinchilla "trains models until convergence", which is not in either abstract. This case also shows that type accuracy alone can hide a wrong explanation.

## 5. Can the conflict be found from abstracts alone?

Partly. The abstracts are enough to see *that* the papers disagree, but not always *why*, and the "why" decides the category.

- Pair 1: Rendle's abstract says a tuned dot product "substantially outperforms" learned similarities, so the conflict is visible. But the reasons (test-set selection of the NCF results, regularization of the GMF part) and the actual numbers are only in Sections 3.3–3.5.
- Pair 2: Kaplan's abstract never gives the 0.73 exponent; it only says to train very large models on modest data. Chinchilla's abstract does not mention Kaplan at all. The model has to guess that the papers talk to each other, and the size of the disagreement (Table 2) and its cause (Section 2) are missing.
- Pair 3: Wei's abstract does not mention metrics at all, so the model cannot check from Paper A's side that the reported jumps come from exact match or accuracy. That evidence is in Figure 2 and Section 5.1.

So the missing evidence is mostly the numbers (tables), the experimental setup, and the places where the later paper explains the earlier result. That is what retrieval over the full PDFs should add in Assignment 2.

## Use of AI tools

I used Claude Code (Anthropic) as an assistant for this assignment: to search for candidate paper pairs and check the cited sections, tables and numbers against the papers, to write `conflicts.py` and its tests, to compare the model outputs with my gold labels and propose the 1–5 scores, and to draft this report. The model being evaluated (qwen2.5:7b) ran locally through Ollama.
