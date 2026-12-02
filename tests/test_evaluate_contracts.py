"""The exam-based contract set is well formed and the scoring runs."""

from collections import Counter

from scripts.evaluate_contracts import contract_text, evaluate_contracts, load_manifest, to_markdown

TYPES = ("loan", "lease", "sale", "mandate", "labor", "work")


def test_contract_set_shape() -> None:
    rows = load_manifest()
    assert len(rows) == 31
    assert len({r["id"] for r in rows}) == 31
    assert Counter(r["kind"] for r in rows) == {"single": 13, "multi": 6, "direct": 10, "stress": 2}
    for row in rows:
        assert row["contract_type"] in TYPES, row["id"]
        text = contract_text(row)
        for clause in row["planted"]:
            assert clause["label"] in ("risk", "normal"), row["id"]
            assert text.count(clause["text"]) == 1, (row["id"], clause["text"][:20])


def test_scoring_report() -> None:
    result = evaluate_contracts()
    risk_total = result["tally"][("全部", "risk")][1]
    normal_total = result["tally"][("全部", "normal")][1]
    # B1 (post-employment trade-secret confidentiality) relabelled normal on 2026-12-02.
    assert (risk_total, normal_total) == (36, 34)
    assert "題庫合約評測" in to_markdown(result)
