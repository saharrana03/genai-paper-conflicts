# Detecting scientific conflicts between paper pairs

## Assignment 2 · Grounding conflict detection with RAG

Run commands from the repository root. The six full PDFs and generated search indexes stay local. The report is submitted separately.

### Verify the recorded experiment

With Python 3.11 run `python evaluate.py`. This offline command recomputes exact type matches by pair, checks all methods have three predictions and joins each assessed sentence to its saved response. It needs no model or PDFs. `results/` contains the six outputs, model digests, inference options, source hashes and passage IDs. The qualitative grades in `assessment.csv` are AI-assisted judgements, separate from the automatic class matches. See [evaluation notes](evaluation.md).

### Run the full experiment

The reference run used Windows, Python 3.11.9, Ollama 0.40.25 and the versions in [requirements.txt](requirements.txt). Start Ollama locally on port 11434. In a clean environment run the following PowerShell commands.

```powershell
python -m venv ../a2-env
$py = '../a2-env/Scripts/python.exe'
& $py -m pip install -r requirements.txt
& $py -m pip check
& $py -m pytest -q
ollama pull nomic-embed-text
ollama pull qwen2.5:7b
```

Save these arXiv versions in a folder named `papers` beside the repository. Use exactly one PDF per prefix. The pipeline checks the identifier and records each file's SHA-256. Check those hashes and the model digests against the saved results when comparing runs.

| Pair | Paper A | Paper B |
|---|---|---|
| 1 | [Pair1-A.pdf](https://arxiv.org/pdf/1708.05031v2) | [Pair1-B.pdf](https://arxiv.org/pdf/2005.09683v2) |
| 2 | [Pair2-A.pdf](https://arxiv.org/pdf/2001.08361v1) | [Pair2-B.pdf](https://arxiv.org/pdf/2203.15556v1) |
| 3 | [Pair3-A.pdf](https://arxiv.org/pdf/2206.07682v2) | [Pair3-B.pdf](https://arxiv.org/pdf/2304.15004v2) |

```powershell
& $py a2.py --papers ../papers --run ../replication
& $py evaluate.py --results ../replication/results
& $py evidence.py ../replication
& $py inspect_run.py ../replication --papers ../papers --verify-ranks
```

Use a new run directory each time. If all three retrieval files exist and generation was interrupted, use `a2.py --run ../replication --resume-generation` in the same environment. Open `../replication/Review.html` locally to check every citation against its supporting passage. Only inspect indexes you created yourself. Keep this folder private. Different model builds, hardware or PDF versions may change ranks or answers even at temperature 0 and seed 42. Reassess changed answers independently.

The original Assignment 1 commands below regenerate its files in place. Use a disposable copy if repeating that experiment. The tests for Assignment 1 alone can be run with `python -m pytest test_conflicts.py`.

## Assignment 1 · Abstracts and prompting

Engineering with Generative AI, WS 2026/27. This repository is used for all three assignments; Assignment 1 is prompting only.

## Contents

| Path | What it is |
|---|---|
| `gold/rana-pair1.json` … `rana-pair3.json` | My reference answers (gold labels), one per paper pair |
| `conflicts.py` | Sends both abstracts of each pair to an LLM with two prompting strategies and saves the JSON answers |
| `data/abstracts/` | The abstracts, downloaded once from the arXiv API and cached, so every run uses the same text |
| `outputs/` | Model answers, one file per pair and strategy (`<pair>__<strategy>.json`) |
| `test_conflicts.py` | Small tests for output parsing and the gold-label schema |
| Report | The report is submitted separately via OLAT |

## The three pairs

| Pair | Paper A | Paper B | Gold conflict type |
|---|---|---|---|
| 1 | He et al. 2017, Neural Collaborative Filtering | Rendle et al. 2020, NCF vs. Matrix Factorization Revisited | methodological_disagreement |
| 2 | Kaplan et al. 2020, Scaling Laws for Neural Language Models | Hoffmann et al. 2022, Training Compute-Optimal LLMs | effect_size_disagreement |
| 3 | Wei et al. 2022, Emergent Abilities of LLMs | Schaeffer et al. 2023, Are Emergent Abilities a Mirage? | definition_scope_mismatch |

All six papers are on arXiv with open PDFs (links in the gold files).

## How to run

Needs Python 3.9 or newer. No packages are needed to run the script (standard library only); `pytest` only for the tests.

The script talks to any OpenAI-compatible chat API, set with three environment variables:

| Variable | Example |
|---|---|
| `LLM_BASE_URL` | `https://api.openai.com/v1` (default), `https://api.groq.com/openai/v1`, or `http://localhost:11434/v1` for Ollama |
| `LLM_MODEL` | the model name of that provider |
| `LLM_API_KEY` | your key (not needed for Ollama) |

PowerShell:

```powershell
$env:LLM_BASE_URL = "https://api.openai.com/v1"
$env:LLM_MODEL = "<model name>"
$env:LLM_API_KEY = "<your key>"
python conflicts.py
```

The outputs in this repository were produced locally with Ollama 0.40.19 and `qwen2.5:7b` (`ollama pull qwen2.5:7b`, then `LLM_BASE_URL=http://localhost:11434/v1`, `LLM_MODEL=qwen2.5:7b`, no key); the run took 7 minutes on a laptop CPU.

This writes six files to `outputs/` (3 pairs × 2 strategies) and prints a table comparing the predicted conflict type with the gold label. Temperature is 0, so reruns give the same or nearly the same answers.

Other options:

```powershell
python conflicts.py --dry-run                         # print the exact prompts, no API call
python conflicts.py --strategies zero_shot            # run one strategy only
python -m pytest -q                                   # tests
```

## Prompting strategies

1. `zero_shot`: a direct instruction with the list of conflict categories and the required JSON keys.
2. `structured_one_shot`: the model first summarises each paper's claim and evidence and lists the differences in setup, then picks the conflict. The prompt includes one invented worked example, so none of the test pairs leaks into the prompt.

The paper texts are identical across strategies; only the system prompt changes.
