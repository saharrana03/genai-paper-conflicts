"""Assignment 1: ask an LLM to find the conflict between two papers, with two prompting strategies.

Run:  python conflicts.py            (all pairs, both strategies)
      python conflicts.py --dry-run  (print the prompts, no LLM call)
"""
import argparse
import json
import os
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).parent
GOLD_DIR, ABSTRACT_DIR, OUT_DIR = ROOT / "gold", ROOT / "data" / "abstracts", ROOT / "outputs"

CONFLICT_TYPES = {
    "contradictory_results": "The studies report opposing findings for the same question.",
    "methodological_disagreement": "Differences in methods, data, or experimental setups lead to different conclusions.",
    "replication_failure": "A later study cannot reproduce a result reported by an earlier study.",
    "definition_scope_mismatch": "The apparent conflict comes from different definitions, populations, or conditions.",
    "effect_size_disagreement": "Both studies find an effect in the same direction but estimate very different magnitudes.",
    "outdated_information": "A claim from an earlier paper is challenged by more recent evidence.",
}
TYPE_LIST = "\n".join(f"- {k}: {v}" for k, v in CONFLICT_TYPES.items())

OUTPUT_SPEC = """Return only a JSON object with these keys:
- "conflicting_claim": the main claim on which the papers disagree (one sentence)
- "conflict_type": exactly one of the category names above
- "explanation": two to four sentences explaining the disagreement"""

# Strategy 1: plain zero-shot instruction.
ZERO_SHOT = f"""You are given the abstracts of two scientific papers, Paper A and Paper B, that study the same question.
Identify the scientific conflict between them.

Conflict categories:
{TYPE_LIST}

{OUTPUT_SPEC}"""

# Strategy 2: one worked example + a structured comparison of the evidence before the verdict.
# The example is invented on purpose so it cannot leak any of the three test pairs.
STRUCTURED_ONE_SHOT = f"""You are a careful reviewer who compares scientific papers.
You are given the abstracts of two papers, Paper A and Paper B, that study the same question.

Work in this order:
1. State in one sentence what Paper A claims and what evidence it reports.
2. State in one sentence what Paper B claims and what evidence it reports.
3. List what differs between the two studies: data, setup, baselines, metrics, definitions, time.
4. Only then decide the single main point of disagreement and the category that best explains it.
   Do not call it a contradiction if the difference comes from different conditions or definitions.

Conflict categories:
{TYPE_LIST}

Return only a JSON object with the keys "paper_a_claim", "paper_b_claim", "differences" (a list of strings),
"conflicting_claim", "conflict_type" (exactly one category name) and "explanation" (two to four sentences).

Worked example (invented, for format only):
Paper A: "Our new optimizer X reaches 2% higher accuracy than SGD on image benchmark Y."
Paper B: "Re-running benchmark Y with SGD tuned over a wider learning-rate grid, X gives no gain."
Answer:
{{"paper_a_claim": "Optimizer X beats SGD by 2% on benchmark Y.",
 "paper_b_claim": "With a properly tuned SGD baseline, X shows no gain on Y.",
 "differences": ["Paper B tunes the SGD baseline much more carefully", "Same benchmark and metric"],
 "conflicting_claim": "Optimizer X improves accuracy over SGD on benchmark Y.",
 "conflict_type": "methodological_disagreement",
 "explanation": "Both papers use the same benchmark, but Paper B gives the baseline a fair tuning budget. The gain reported in Paper A disappears, so it most likely came from a weak baseline rather than from the optimizer."}}"""

STRATEGIES = {"zero_shot": ZERO_SHOT, "structured_one_shot": STRUCTURED_ONE_SHOT}


def arxiv_id(url):
    return re.search(r"arxiv\.org/(?:abs|pdf)/([\w.]+?)(?:v\d+)?$", url).group(1)


def fetch_abstract(aid):
    """Download the abstract once from the arXiv API and cache it, so every run uses the same text."""
    path = ABSTRACT_DIR / f"{aid}.txt"
    if path.exists():
        return path.read_text(encoding="utf-8")
    with urllib.request.urlopen(f"https://export.arxiv.org/api/query?id_list={aid}", timeout=30) as r:
        root = ET.fromstring(r.read())
    ns = {"a": "http://www.w3.org/2005/Atom"}
    summary = root.find("a:entry/a:summary", ns)
    if summary is None:
        raise RuntimeError(f"arXiv returned no abstract for {aid}")
    text = " ".join(summary.text.split())
    ABSTRACT_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return text


def build_messages(strategy, pair):
    a, b = pair["paper_a"], pair["paper_b"]
    user = (f"Paper A: \"{a['title']}\" ({a['year']})\nAbstract: {fetch_abstract(arxiv_id(a['doi_or_url']))}\n\n"
            f"Paper B: \"{b['title']}\" ({b['year']})\nAbstract: {fetch_abstract(arxiv_id(b['doi_or_url']))}")
    return [{"role": "system", "content": STRATEGIES[strategy]}, {"role": "user", "content": user}]


def call_llm(messages):
    """Any OpenAI-compatible chat endpoint (OpenAI, Groq, a local Ollama server, ...)."""
    base = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    body = {"model": os.environ["LLM_MODEL"], "messages": messages, "temperature": 0,
            "response_format": {"type": "json_object"}}
    req = urllib.request.Request(f"{base}/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {os.environ.get('LLM_API_KEY', 'none')}"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:  # show the provider's reason, e.g. a model that rejects response_format
        raise SystemExit(f"LLM API error {e.code}: {e.read().decode(errors='replace')[:500]}")


def parse_output(text):
    """Pull the JSON object out of the reply (some models wrap it in ``` fences) and check the required fields."""
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("no JSON object in model output")
    out = json.loads(match.group(0))
    missing = {"conflicting_claim", "conflict_type", "explanation"} - out.keys()
    if missing:
        raise ValueError(f"missing keys: {sorted(missing)}")
    # "Definition / scope mismatch" and "effect-size disagreement" must map to the snake_case names
    out["conflict_type"] = re.sub(r"[^a-z]+", "_", out["conflict_type"].lower()).strip("_")
    out["valid_type"] = out["conflict_type"] in CONFLICT_TYPES
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategies", nargs="+", default=list(STRATEGIES), choices=list(STRATEGIES))
    ap.add_argument("--dry-run", action="store_true", help="print the prompts instead of calling the LLM")
    args = ap.parse_args()

    pairs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(GOLD_DIR.glob("*.json"))]
    OUT_DIR.mkdir(exist_ok=True)
    rows = []
    for pair in pairs:
        for strategy in args.strategies:
            messages = build_messages(strategy, pair)
            if args.dry_run:
                print(f"===== {pair['pair_id']} / {strategy}\n{messages[0]['content']}\n---\n{messages[1]['content']}\n")
                continue
            raw = call_llm(messages)
            try:
                out = parse_output(raw)
            except ValueError as e:  # keep the failure as evidence instead of crashing the whole run
                out = {"error": str(e), "raw": raw}
            record = {"pair_id": pair["pair_id"], "strategy": strategy, "model": os.environ["LLM_MODEL"], "output": out}
            (OUT_DIR / f"{pair['pair_id']}__{strategy}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
            rows.append((pair["pair_id"], strategy, pair["conflict_type"], out.get("conflict_type", "ERROR")))

    if rows:
        print(f"{'pair':<12} {'strategy':<20} {'gold type':<28} {'model type':<28} match")
        for pid, s, gold, pred in rows:
            print(f"{pid:<12} {s:<20} {gold:<28} {pred:<28} {'yes' if gold == pred else 'no'}")


if __name__ == "__main__":
    main()
