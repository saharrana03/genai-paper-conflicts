import pytest
import a2

def test_missing_citation():
    with pytest.raises(ValueError):
        a2.validate({"A":"yes","B":"no"}, [{"id":"A1"},{"id":"B1"}])

def test_cross_paper():
    with pytest.raises(ValueError):
        a2.validate({"A":"B1","B":"A1"}, [{"id":"A1"},{"id":"B1"}])

def test_metadata_only():
    for item in a2.pairs():
        assert set(item) == {"pair_id","paper_a","paper_b"}


def test_boundaries_overlap_and_pages():
    from sections import Line, chunk_lines
    lines = [Line("one two three","1",1),Line("four five","1",2),
             Line("six","2",2),Line("ignored","References",3)]
    chunks = chunk_lines(lines,4,1,True)
    assert [c["text"] for c in chunks] == ["one two three four","four five","six"]
    assert [c["pages"] for c in chunks] == [[1,2],[2],[2]]
    assert all(len(c["sections"])==1 for c in chunks)


def test_gold_is_excluded_from_generation():
    item = a2.pairs()[0]
    original = a2.messages(item,[])
    item.update(conflict_type="LEAK", evidence_a="LEAK", explanation="LEAK")
    assert a2.messages(item,[])==original
    assert "worked example" in original[0]["content"].lower()


def test_scope_and_sufficient_table_fragment():
    from evidence import TARGETS, matches
    target=TARGETS[1][3]
    h=dict(id="B4",section="3.4",text="Table 1 MF 0.7294")
    assert not matches(h,target)
    h["text"]+=" NeuMF 0.7093"
    assert matches(h,target)
    assert not matches(dict(h,id="A4"),target)
    assert not matches(dict(h,section="1"),target)


def test_published_totals_and_identity():
    from evaluate import score,review
    rows = score(a2.ROOT/"results")
    assert len(rows)==12
    assert [r["correct"] for r in rows if r["method"]=="S1"]==[1,0,0]
    assert [r["correct"] for r in rows if r["method"]=="S2"]==[1,0,1]
    review(a2.ROOT/"results",a2.ROOT/"assessment.csv")


def test_missing_pair_fails(tmp_path):
    from evaluate import score
    with pytest.raises(FileNotFoundError):
        score(tmp_path)


def test_citation_per_sentence_preserves_source():
    from citations import units
    out = dict(A="A2", B="B1", statement_A="He et al. used two datasets. The score was 0.73.",
               statement_B="The baseline changed.")
    hits = [dict(id=i,section="2.1",pages=[1,2]) for i in ("A2","B1")]
    assert [r["id"] for r in units(out,hits)] == ["A2","A2","B1"]
    assert a2.validate(out,hits).count("[Paper ") == 3


def test_wrong_run_cannot_inherit_review(tmp_path):
    import shutil
    from evaluate import review
    import json
    shutil.copytree(a2.ROOT/"results",tmp_path/"results")
    path = tmp_path/"results"/"rana-pair1-k2.json"
    r = a2.read(path)
    r["output"]["statement_A"] = "Different answer."
    path.write_text(json.dumps(r),encoding="utf-8")
    with pytest.raises(ValueError):
        review(tmp_path/"results",a2.ROOT/"assessment.csv")


def test_evidence_sections():
    from evidence import TARGETS
    assert [len(TARGETS[i]) for i in (1,2,3)] == [5,5,6]
    assert all({t[0] for t in items}=={"A","B"} for items in TARGETS.values())


def test_replay_saved_inference_through_renderer(monkeypatch, tmp_path):
    """Replay only the response boundary. This test never fabricates model text."""
    import json
    results = a2.ROOT/"results"
    saved = a2.read(results/"run.json")
    (tmp_path/"results").mkdir()
    a2.save(tmp_path/"results"/"run.json",saved)
    calls = iter((p["pair_id"],k) for p in a2.pairs() for k in a2.DEPTHS)
    for pair in a2.pairs():
        pid = pair["pair_id"]
        row = a2.read(results/f"{pid}-k4.json")
        # Text is irrelevant to the renderer. Verify passage identity separately in inspect_run.
        hits = [dict(h,text="") for h in row["retrieved"]]
        a2.save(tmp_path/(pid+".json"),dict(hits=hits,sources=row["sources"]))

    def replay(endpoint,data=None):
        if endpoint == "tags":
            return {"models":[dict(name=m,digest=d) for m,d in saved["models"].items()]}
        if endpoint == "version":
            return dict(version=saved["ollama"])
        assert endpoint == "chat"
        pid,k=next(calls)
        row=a2.read(results/f"{pid}-k{k}.json")
        assert data["options"]==saved["options"]
        assert len(data["format"]["properties"]["A"]["enum"])==k
        return dict(done_reason="stop",prompt_eval_count=row["prompt_tokens"],eval_count=1,
                    message=dict(content=json.dumps(row["output"])))

    monkeypatch.setattr(a2,"api",replay)
    a2.generate(tmp_path)
    a2.generate(tmp_path)
    for path in results.glob("*.json"):
        assert a2.read(tmp_path/"results"/path.name)==a2.read(path)
