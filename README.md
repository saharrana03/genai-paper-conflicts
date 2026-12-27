# Detecting scientific conflicts in research papers

**Engineering with Generative AI · Winter semester 2026/27**

Can a language model explain why two studies disagree? Assignment 1 compares two prompts using only abstracts. Assignment 2 tests whether adding passages from the full papers helps the model identify the disagreement and cite evidence for its explanation.

| Assignment | How to run | Code | Saved answers |
|---|---|---|---|
| 1 · Comparing prompts | [Assignment 1 guide](assignment-1/README.md) | [conflicts.py](assignment-1/conflicts.py) | [Six answers from abstracts](assignment-1/outputs/) |
| 2 · Retrieval-augmented generation (RAG) | [Assignment 2 guide](assignment-2/README.md) | [a2.py](assignment-2/a2.py) | [Six answers with citations](assignment-2/results/) |

## The three paper pairs

Both assignments use the same [reference labels and evidence](assignment-1/gold/). The first experiment uses [cached abstracts](assignment-1/data/abstracts/). The second searches each paper separately.

| Pair | Research question | Reference category |
|---|---|---|
| [1 · He and Rendle](assignment-1/gold/rana-pair1.json) | Does a neural recommender outperform a well-tuned dot product? | Methodological disagreement |
| [2 · Kaplan and Hoffmann](assignment-1/gold/rana-pair2.json) | How should model size and training data grow as computing resources increase? | Effect-size disagreement |
| [3 · Wei and Schaeffer](assignment-1/gold/rana-pair3.json) | Can the choice of metric explain sudden jumps in performance? | Definition or scope mismatch |

Keep both folders together. Assignment 2 reads the original prompts, reference labels and saved S1 answers from Assignment 1. The root script forwards the evaluation command used in the report to Assignment 2.

## Check the saved results

From the repository root, run the following with Python 3.11. This check works offline without Ollama or the PDFs.

```sh
python evaluate.py
```

| Experiment | Correct conflict types | Fully supported sentences |
|---|---:|---:|
| Assignment 1 · Direct prompt (S1) | 1/3 | — |
| Assignment 1 · Structured comparison (S2) | 2/3 | — |
| Assignment 2 · Two passages per paper | 2/3 | 3/8 |
| Assignment 2 · Four passages per paper | 2/3 | 2/6 |

S2 classified pairs 1 and 3 correctly, so Assignment 2 reused its instructions. Both retrieval settings classified the same two pairs correctly. Adding passages improved coverage of the reference evidence from 1/16 to 4/16, but fewer sentences had full support from their cited passage. These observations cover three pairs only.

The script recomputes classification from the saved predictions and summarises the [recorded judgements](assignment-2/assessment.csv). Assignment 1 did not require passage citations. See the [evaluation notes](assignment-2/evaluation.md) for the scoring rules and the correction to the original S1 total.

The reports are submitted separately. Full papers and local search indexes stay outside this repository.
