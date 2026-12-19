"""Unit tests for project tools. Requirement-independent (tooling)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from tools import check_branch, check_commit_msg, check_traceability, data, dfma, econ, fmea, wcca


@pytest.mark.parametrize(
    ("name", "ok"),
    [
        ("feature/12-suction-rig", True),
        ("cad/wheel-hub-hex", True),
        ("release/v1.2.0", True),
        ("hotfix/3-estop-relay", True),
        ("claude/magical-mendel-rphq63", True),
        ("main", True),
        ("Feature/x", False),
        ("feature/ab", False),
        ("random-branch", False),
    ],
)
def test_branch_names(name: str, ok: bool) -> None:
    assert check_branch.is_valid(name) is ok


def test_commit_messages() -> None:
    assert check_commit_msg.validate("feat(m3): add suction rig logger") == []
    assert check_commit_msg.validate("added stuff")
    assert check_commit_msg.validate("fix(m2): stop on overspeed.")


def test_traceability_rules() -> None:
    data = {
        "stakeholder": [{"id": "R1", "text": "x", "importance": 10}],
        "system": [
            {
                "id": "SR-001",
                "parent": "R1",
                "text": "The robot shall do X within 5 s.",
                "verification": "Test",
                "status": "draft",
            },
            {
                "id": "SR-002",
                "parent": "R9",
                "text": "The robot shall be fast and shall be robust.",
                "verification": "Test",
                "status": "approved",
            },
        ],
    }
    errors, warnings = check_traceability.check(data)
    assert any("SR-002: parent" in e for e in errors)
    assert any("exactly one 'shall'" in e for e in errors)
    assert any("verified_by" in e for e in errors)
    assert any("fast" in w for w in warnings)
    assert not any(e.startswith("SR-001") for e in errors)


def test_fmea_mandatory_action() -> None:
    rows = [
        {
            "id": "F1",
            "item": "a",
            "failure_mode": "b",
            "effect": "c",
            "severity": "9",
            "cause": "d",
            "occurrence": "2",
            "detection": "2",
            "action": "none",
            "req": "SR-001",
        },
        {
            "id": "F2",
            "item": "a",
            "failure_mode": "b",
            "effect": "c",
            "severity": "5",
            "cause": "d",
            "occurrence": "5",
            "detection": "5",
            "action": "test",
            "req": "SR-001",
        },
    ]
    ranked, errors = fmea.analyze(rows)
    assert any("F1" in e for e in errors)
    assert ranked[0][0] == "F1"


@pytest.mark.parametrize(
    ("s", "o", "cls"),
    [(10, 1, "YC"), (9, 1, "YC"), (8, 4, "YS"), (5, 10, "YS"), (8, 3, ""), (5, 3, ""), (4, 10, "")],
)
def test_special_class(s: int, o: int, cls: str) -> None:
    assert fmea.special_class(s, o) == cls


def test_sccaf_register() -> None:
    rows = [
        {"id": "F1", "severity": "9", "occurrence": "2"},
        {"id": "F2", "severity": "6", "occurrence": "5"},
        {"id": "F3", "severity": "3", "occurrence": "9"},
    ]
    errors = fmea.sccaf_errors(rows, [{"dfmea_id": "F2", "class": "YC"}])
    assert any(e.startswith("F1:") and "needs" in e for e in errors)
    assert any(e.startswith("F2:") and "'YS'" in e for e in errors)
    assert not any(e.startswith("F3") for e in errors)


def test_divider_worst_case() -> None:
    vin = {"min": 10.5, "nom": 12.8, "max": 14.7}
    r = wcca.divider_wc(vin, {"nom": 33000, "tol": 0.01}, {"nom": 8200, "tol": 0.01})
    assert 2.9 < r["vmax"] < 3.0
    assert r["vmin"] < r["vnom"] < r["vmax"]
    assert r["vmax_rss"] <= r["vmax"]


def test_logic_margin() -> None:
    hi, lo = wcca.logic_margin({"voh_min": 3.2, "vol_max": 0.1}, {"vih_min": 2.31, "vil_max": 0.99})
    assert hi > 0 and lo > 0


def test_dfma_efficiency() -> None:
    rows = [{"part": "a", "qty": "1", "min_theoretical": "1", "handling_s": "1.5", "insertion_s": "1.5"}]
    assert dfma.design_efficiency(rows)["design_efficiency"] == pytest.approx(1.0)


def test_econ_reproduces_activity06() -> None:
    r = econ.evaluate(econ.Params())
    assert r["net_annual"] == pytest.approx(56968, abs=5)
    assert r["npv"] == pytest.approx(105269, abs=5)
    assert r["payback_years"] * 12 == pytest.approx(6.6, abs=0.1)
    pe = econ.pessimistic(econ.Params())
    assert pe["npv"] == pytest.approx(7928, abs=5)


def test_fmea_reads_pfmea_process_step(tmp_path) -> None:
    f = tmp_path / "pfmea.csv"
    f.write_text(
        "id,process_step,failure_mode,effect,severity,cause,occurrence,detection,action,req\n"
        "P-1,Refill,Spill,Slip,5,Open pour,2,3,Funnel,SR-022\n",
        encoding="utf-8",
    )
    rows = fmea.load(f)
    assert rows[0]["item"] == "Refill"
    assert fmea.analyze(rows)[1] == []


def test_econ_degreaser_costs_more() -> None:
    dry = econ.evaluate(econ.Params())
    wet = econ.evaluate(econ.DEGREASER)
    sol = 0.020 * 71.5 * 900
    assert wet["opex"] - dry["opex"] == pytest.approx(sol * 0.03 * 65 + 0.005 * 900 * 1.347, abs=1)
    assert dry["waste_benefit"] - wet["waste_benefit"] == pytest.approx(sol * 6, abs=1)
    assert wet["investment"] == pytest.approx(21310.08 + 76 * 150, abs=1)


def test_data_changelog_and_release() -> None:
    text = "# Changelog\n\nIntro.\n\n## Unreleased\n\n## v0.1.0 · 2026-11-21 · Base\n\n### #1 · x\n"
    entry = data.changelog_entry(pr=7, kind="feat", title="T", changes=["a"], validation="ok", refs="SR-001", day="D")
    added = data.insert_unreleased(text, entry)
    assert data.unreleased(added) == ["#7 · D · feat · T"]
    released = data.release_text(added, "0.2.0", "Next", "", "D2")
    assert data.unreleased(released) == []
    assert released.index("## v0.2.0") < released.index("### #7") < released.index("## v0.1.0")
    with pytest.raises(SystemExit):
        data.release_text(text, "0.2.0", "Empty", "", "D2")


def test_data_log_index_row() -> None:
    text = "# Log\n\n| Date | Entry |\n|---|---|\n| 2026-11-26 | [Old](old.md) |\n"
    added = data.index_row(text, "2026-12-19", "New", "2026-12-19-new.md")
    assert added.index("2026-12-19-new.md") < added.index("old.md")
    assert data.index_row(added, "2026-12-19", "New", "2026-12-19-new.md") == added


def _hook():
    path = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "pre_bash_guard.py"
    spec = importlib.util.spec_from_file_location("pre_bash_guard", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize(
    ("command", "branch", "blocked"),
    [
        ("git push -u origin claude/fix-x", "claude/fix-x", False),
        ("git push -u origin docs/develop-notes", "docs/develop-notes", False),
        ("git -C repo -c push.negotiate=true push -u origin chore/x", "chore/x", False),
        ("git push --force-with-lease origin claude/fix-x", "claude/fix-x", False),
        ("git push origin --delete claude/fix-x", "main", False),
        ("git commit -m 'feat(m3): x'", "claude/fix-x", False),
        ("git reset --hard origin/develop", "develop", False),
        ("rm -rf cad/out build", "claude/fix-x", False),
        ("rm -rf /tmp/scratch", "claude/fix-x", False),
        ("git push origin main", "claude/fix-x", True),
        ("git push", "develop", True),
        ("git push -f origin HEAD:develop", "claude/fix-x", True),
        ("git push origin --delete develop", "claude/fix-x", True),
        ("git commit -m 'x'", "main", True),
        ("git commit --no-verify -m 'x'", "claude/fix-x", True),
        ("rm -rf ~/", "claude/fix-x", True),
        ("rm -rf /", "claude/fix-x", True),
        ("git add .env", "claude/fix-x", True),
        ("git add -f secrets/token.txt", "claude/fix-x", True),
    ],
)
def test_bash_guard(command: str, branch: str, blocked: bool) -> None:
    assert (_hook().check(command, branch) is not None) is blocked
