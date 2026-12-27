import json
from pathlib import Path

import pytest

from conflicts import CONFLICT_TYPES, arxiv_id, parse_output


def test_parse_output_reads_fenced_json_and_normalises_type():
    out = parse_output('```json\n{"conflicting_claim": "c", "conflict_type": "Effect size disagreement", "explanation": "e"}\n```')
    assert out["conflict_type"] == "effect_size_disagreement" and out["valid_type"]


@pytest.mark.parametrize("written,expected", [("Definition / scope mismatch", "definition_scope_mismatch"),
                                              ("Effect-size disagreement", "effect_size_disagreement")])
def test_parse_output_maps_table_spelling_to_category(written, expected):
    out = parse_output(f'{{"conflicting_claim": "c", "conflict_type": "{written}", "explanation": "e"}}')
    assert out["conflict_type"] == expected and out["valid_type"]


def test_parse_output_rejects_missing_keys():
    with pytest.raises(ValueError):
        parse_output('{"conflict_type": "replication_failure"}')


def test_unknown_type_is_flagged_not_hidden():
    assert parse_output('{"conflicting_claim": "c", "conflict_type": "other", "explanation": "e"}')["valid_type"] is False


def test_arxiv_id_from_url():
    assert arxiv_id("https://arxiv.org/abs/2203.15556") == "2203.15556"
    assert arxiv_id("https://arxiv.org/pdf/2203.15556v2") == "2203.15556"


def test_gold_files_follow_the_assignment_schema():
    for f in sorted((Path(__file__).parent / "gold").glob("*.json")):
        g = json.loads(f.read_text(encoding="utf-8"))
        assert set(g) == {"pair_id", "domain", "paper_a", "paper_b", "conflicting_claim",
                          "conflict_type", "evidence_a", "evidence_b", "explanation"}, f.name
        assert g["conflict_type"] in CONFLICT_TYPES, f.name
        for p in ("paper_a", "paper_b"):
            assert set(g[p]) == {"title", "authors", "year", "doi_or_url"}, f.name
