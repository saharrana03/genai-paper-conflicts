# Assignment 1 · Comparing prompts on abstracts

[Coursework overview](../README.md) · [Assignment 2](../assignment-2/README.md)

Each pair has two [cached abstracts](data/abstracts/) and a [reference answer](gold/). Both strategies use the same paper titles, years and abstracts. Each answer contains a disputed claim, a conflict category and an explanation.

- **S1** (`zero_shot`) asks for the conflict directly and gives the category definitions.
- **S2** (`structured_one_shot`) asks for each paper's claim and evidence, then compares the studies before classifying the conflict. It includes a worked example unrelated to the three pairs.

Read the [prompts and implementation](conflicts.py) or inspect the [six saved answers](outputs/).

## Reproduce the experiment

Run these PowerShell commands from the **repository root**. The script uses the Python standard library. The recorded run used Ollama 0.40.19 with Qwen 2.5 7B and temperature 0. Model versions and hardware can affect the answers.

Preview the prompts without calling a model.

```powershell
python assignment-1/conflicts.py --dry-run
```

The script writes directly to `assignment-1/outputs/`, which also supplies the queries for Assignment 2. To preserve the saved answers, run the experiment in a fresh copy. Start Ollama locally first.

```powershell
git clone --local . ../a1-replication
Set-Location ../a1-replication
ollama pull qwen2.5:7b
$env:LLM_BASE_URL = "http://127.0.0.1:11434/v1"
$env:LLM_MODEL = "qwen2.5:7b"
python assignment-1/conflicts.py
```

For S1 alone use `python assignment-1/conflicts.py --strategies zero_shot`. For another OpenAI-compatible endpoint, set `LLM_BASE_URL`, `LLM_MODEL` and, if required, `LLM_API_KEY` in the environment. Keep credentials private.

Run `python -m pytest -q assignment-1/test_conflicts.py` with pytest installed to check parsing and the reference files. Return to the original repository before running Assignment 2.
