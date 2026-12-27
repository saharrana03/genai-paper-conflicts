# Assignment 2 · Grounding conflict detection with RAG

[Coursework overview](../README.md) · [Assignment 1](../assignment-1/README.md)

Run commands from the repository root with both assignment folders present. [a2.py](a2.py) reuses the prompts, labels and saved queries in [Assignment 1](../assignment-1/). The six full PDFs and generated search indexes stay local. The report is submitted separately.

### Verify the recorded experiment

With Python 3.11 run `python assignment-2/evaluate.py`. This offline command recomputes exact type matches by pair, checks all methods have three predictions and joins each assessed sentence to its saved response. It needs no model or PDFs. `results/` contains the six outputs, model digests, inference options, source hashes and passage IDs. The qualitative grades in `assessment.csv` are AI-assisted judgements, separate from the automatic class matches. See [evaluation notes](evaluation.md).

### Run the full experiment

The reference run used Windows, Python 3.11.9, Ollama 0.40.25 and the versions in [requirements.txt](requirements.txt). Start Ollama locally on port 11434. In a clean environment run the following PowerShell commands.

```powershell
python -m venv ../a2-env
$py = '../a2-env/Scripts/python.exe'
& $py -m pip install -r assignment-2/requirements.txt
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
& $py assignment-2/a2.py --papers ../papers --run ../replication
& $py assignment-2/evaluate.py --results ../replication/results
& $py assignment-2/evidence.py ../replication
& $py assignment-2/inspect_run.py ../replication --papers ../papers --verify-ranks
```

Use a new run directory each time. If all three retrieval files exist and generation was interrupted, use `assignment-2/a2.py --run ../replication --resume-generation` in the same environment. Open `../replication/Review.html` locally to check every citation against its supporting passage. Only inspect indexes you created yourself. Keep this folder private. Different model builds, hardware or PDF versions may change ranks or answers even at temperature 0 and seed 42. Reassess changed answers independently.
