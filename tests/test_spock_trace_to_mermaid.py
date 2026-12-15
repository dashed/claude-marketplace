"""Offline unit tests for spock's single-trace Mermaid renderer."""

from __future__ import annotations

import importlib.util
import io
import itertools
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

SCRIPT_PATH = (
    Path(__file__).resolve().parents[1] / "plugins/spock/skills/spock/scripts/trace_to_mermaid.py"
)
spec = importlib.util.spec_from_file_location("spock_trace_to_mermaid", SCRIPT_PATH)
assert spec is not None and spec.loader is not None
ttm = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = ttm
spec.loader.exec_module(ttm)

FIXTURES = Path(__file__).resolve().parent / "fixtures/spock"
MAIN = FIXTURES / "main"


def _render_json(payload: Any, **kwargs: Any) -> str:
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    diagram = ttm.parse_input(
        raw, failure_index=kwargs.pop("failure_index", 0), model=kwargs.pop("model", None)
    )
    return ttm.render_mermaid(diagram, **kwargs)


def _report_cases() -> list[tuple[Path, str | None]]:
    """Each real report with something to draw: a 0.11.0 file, or one model's line on main."""
    cases: list[tuple[Path, str | None]] = [(path, None) for path in FIXTURES.glob("*.json")]
    for path in MAIN.glob("*.jsonl"):
        for line in path.read_text().splitlines():
            report = json.loads(line)
            if report.get("trace") or report.get("failures"):
                cases.append((path, report["model"]))
    return sorted(cases, key=lambda case: (case[0].name, case[1] or ""))


def test_check_invariant_with_maps_enums_diff_only_and_fields() -> None:
    report = {
        "version": 1,
        "spec": "jobs.spock",
        "model": "small",
        "outcome": {"kind": "invariant", "name": "State::no_job_lost"},
        "trace": [
            {
                "action": None,
                "args": [],
                "state": {
                    "todo": [0, 1],
                    "status": [["w1", "Idle"], ["w2", "Idle"]],
                    "done": [],
                    "note": 'quoted "x"',
                },
            },
            {
                "action": "State::take",
                "args": ["w1"],
                "state": {
                    "todo": [1],
                    "status": [["w1", {"Busy": 0}], ["w2", {"Pair": ["r1", "Prepared"]}]],
                    "done": [],
                    "note": 'quoted "x"',
                },
            },
            {
                "action": "State::tick",
                "args": [],
                "state": {
                    "todo": [1],
                    "status": [["w1", {"Busy": 0}], ["w2", {"Pair": ["r1", "Prepared"]}]],
                    "done": [],
                    "note": 'quoted "x"',
                },
            },
        ],
    }

    out = _render_json(
        report,
        diff_only=True,
        fields=["status", "todo", "note"],
        direction="LR",
        title="Job Loss Trace",
    )
    assert "stateDiagram-v2" in out
    assert "  %% Job Loss Trace" in out
    assert "  direction LR" in out
    assert "  [*] --> S0" in out
    assert "status = {w1: Idle, w2: Idle}" in out
    assert "note = quoted #quot;x#quot;" in out
    assert "done =" not in out
    assert "S0 --> S1 : take(w1)" in out
    s1_line = next(line for line in out.splitlines() if "as S1" in line)
    s2_line = next(line for line in out.splitlines() if "as S2" in line)
    assert "status[w1] = Busy(0)<br/>status[w2] = Pair(r1, Prepared)" in s1_line
    assert "note =" not in s1_line
    assert "(unchanged)" in s2_line
    assert "S1 --> S2 : tick" in out
    assert "note right of S2 : breaks no_job_lost" in out
    assert "classDef breaks fill:#fee2e2,stroke:#dc2626,color:#7f1d1d" in out
    assert "class S2 breaks" in out


def test_check_temporal_lasso_explicit_and_stutter_back_step() -> None:
    base_trace = [
        {"action": None, "args": [], "state": {"pc": "Wait"}},
        {"action": "State::retry", "args": [], "state": {"pc": "Retry"}},
    ]

    explicit = _render_json(
        {
            "version": 1,
            "outcome": {"kind": "property", "name": "eventually_done"},
            "trace": base_trace,
            "back_to": 0,
            "back_step": {"action": "State::reset", "args": ["r1"]},
        }
    )
    assert "S0 --> S1 : retry" in explicit
    assert "S1 --> S0 : reset(r1)" in explicit
    assert (
        "note right of S1 : goes back to Init and repeats forever, so it breaks property "
        "eventually_done" in explicit
    )
    assert "class S0 repeats" in explicit
    assert "class S1 repeats" in explicit
    assert "breaks" not in explicit.split("note right of")[0]
    assert "classDef breaks" not in explicit

    stutter = _render_json(
        {
            "version": 1,
            "outcome": {"kind": "property", "name": "eventually_done"},
            "trace": base_trace,
            "back_to": 1,
            "back_step": None,
        }
    )
    assert "S1 --> S1 : stutter (loops forever)" in stutter
    assert "note right of S1 : repeats here forever, so it breaks property eventually_done" in (
        stutter
    )
    assert "class S1 repeats" in stutter
    assert "class S0 repeats" not in stutter


def test_symbolic_check_counterexample() -> None:
    report = {
        "version": 1,
        "mode": "symbolic",
        "spec": "quota.spock",
        "model": "unbounded",
        "outcome": {"kind": "step_property", "name": "State::monotonic"},
        "depth_checked": 2,
        "trace": [
            {"action": None, "args": [], "state": {"count": 0}},
            {"action": "State::bump", "args": [1000000000], "state": {"count": -1}},
        ],
    }

    out = _render_json(report)
    assert "  [*] --> S0" in out
    assert "S0 --> S1 : bump(1000000000)" in out
    assert "note right of S1 : breaks step property monotonic" in out
    assert "class S1 breaks" in out


def test_prove_unreachable_and_reachable_cti() -> None:
    report = {
        "version": 1,
        "spec": "two_phase.spock",
        "model": "unbounded",
        "outcome": {"kind": "failed"},
        "obligations": 4,
        "proved": 2,
        "failed": 2,
        "unknown": 0,
        "failures": [
            {
                "kind": "step_inductive",
                "label": "State::ind_inv",
                "action": "State::abort",
                "target": "State::ind_inv",
                "pre": {
                    "action": None,
                    "args": [],
                    "state": {"rm": [["RM_0", "Committed"]]},
                },
                "post": {
                    "action": "State::abort",
                    "args": ["RM_0"],
                    "state": {"rm": [["RM_0", "Aborted"]]},
                },
                "reachability": {"kind": "unreachable", "depth": 6},
            },
            {
                "kind": "safety_invariant",
                "label": "State::consistent",
                "action": "State::commit",
                "target": "State::consistent",
                "pre": {
                    "action": None,
                    "args": [],
                    "state": {"phase": "Prepared"},
                },
                "post": {
                    "action": "State::commit",
                    "args": [],
                    "state": {"phase": "Split"},
                },
                "reachability": {
                    "kind": "reachable",
                    "steps": 1,
                    "witness": [
                        {"action": None, "args": [], "state": {"phase": "Init"}},
                        {"action": "State::prepare", "args": [], "state": {"phase": "Prepared"}},
                    ],
                },
            },
        ],
    }

    unreachable = _render_json(report, failure_index=0)
    assert "[*] --> S0" not in unreachable
    assert "CTI pre-state (unreached within depth 6)" in unreachable
    assert "CTI post-state" in unreachable
    assert "S0 --> S1 : abort(RM_0)" in unreachable
    assert "note right of S1 : breaks step_inductive#58; ind_inv" in unreachable
    assert "class S1 breaks" in unreachable

    reachable = _render_json(report, failure_index=1)
    assert "  [*] --> S0" in reachable
    assert "S0 --> S1 : prepare" in reachable
    assert "S1 --> S2 : commit" in reachable
    assert "phase = Split" in reachable
    assert "class S2 breaks" in reachable


def test_trace_matches_hidden_and_diverges() -> None:
    matched = _render_json(
        {
            "version": 1,
            "spec": "worker.spock",
            "model": "small",
            "trace": "run.jsonl",
            "outcome": {"kind": "matches"},
            "behavior": [
                {"line": 1, "action": None, "args": [], "state": {"pc": "Idle"}},
                {"line": None, "action": "State::wake", "args": [], "state": {"pc": "Ready"}},
                {"line": 2, "action": None, "args": [], "state": {"pc": "Ready"}},
            ],
        }
    )
    assert "Step 0 (L1)" in matched
    assert "Step 1 (hidden)" in matched
    assert "Step 2 (L2)" in matched
    assert "S0 --> S1 : wake" in matched
    assert "S1 --> S2 : stutter" in matched
    assert "classDef breaks" not in matched

    diverges = _render_json(
        {
            "version": 1,
            "spec": "worker.spock",
            "model": "small",
            "trace": "bad.jsonl",
            "outcome": {
                "kind": "diverges",
                "line": 4,
                "misses": [
                    {
                        "from": None,
                        "why": {
                            "kind": "differs",
                            "step": None,
                            "differences": [{"path": "pc[a]", "seen": "Done", "spec": "Working"}],
                        },
                    }
                ],
            },
            "behavior": [
                {"line": 1, "action": None, "args": [], "state": {"pc": [["a", "Working"]]}},
            ],
        }
    )
    assert "  [*] --> S0" in diverges
    assert 'state "Line 4 diverges" as Diverge' in diverges
    assert "S0 --> Diverge : pc[a]#58; seen Done != spec Working" in diverges
    assert "class Diverge breaks" in diverges


def test_raw_ndjson_lines_and_cli_out(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ndjson_path = tmp_path / "run.jsonl"
    ndjson_path.write_text(
        '{"state": {"pc": "Idle", "msg": {"PreparedMsg": {"rm": "r1"}}}}\n'
        '{"action": "State::finish", "args": ["r1"], "state": {"pc": "Done", "msg": "None"}}\n',
        encoding="utf-8",
    )
    out_path = tmp_path / "trace.mmd"

    rc = ttm.main([str(ndjson_path), "-o", str(out_path)])
    assert rc == 0
    written = out_path.read_text(encoding="utf-8")
    assert "msg = PreparedMsg(rm=r1)" in written
    assert "S0 --> S1 : finish(r1)" in written

    monkeypatch.setattr(sys, "stdin", io.StringIO('{"state": {"pc": "Solo"}}\n'))
    buf = io.StringIO()
    monkeypatch.setattr(sys, "stdout", buf)
    assert ttm.main([]) == 0
    assert "pc = Solo" in buf.getvalue()


def test_error_paths(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    for raw in [
        "",
        "{not json",
        json.dumps({"version": 1, "outcome": {"kind": "ok"}, "trace": []}),
        json.dumps({"version": 1, "outcome": {"kind": "proved"}, "obligations": 2}),
        json.dumps(
            {
                "version": 1,
                "outcome": {"kind": "failed"},
                "obligations": 1,
                "failures": [{"kind": "step_inductive", "pre": None, "post": None}],
            }
        ),
    ]:
        monkeypatch.setattr(sys, "stdin", io.StringIO(raw))
        rc = ttm.main(["--failure-index", "0"])
        assert rc == 1
        assert "error:" in capsys.readouterr().err

    monkeypatch.setattr(
        sys,
        "stdin",
        io.StringIO(
            json.dumps(
                {
                    "version": 1,
                    "outcome": {"kind": "failed"},
                    "obligations": 1,
                    "failures": [
                        {"kind": "step_inductive", "pre": {"state": {"x": 1}}, "post": None}
                    ],
                }
            )
        ),
    )
    assert ttm.main(["--failure-index", "3"]) == 1
    assert "out of range" in capsys.readouterr().err


def test_audit_regressions(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 1. --out with missing parent directory returns clean exit 1
    valid_check = json.dumps(
        {
            "version": 1,
            "outcome": {"kind": "invariant", "name": "State::safe"},
            "trace": [{"action": None, "args": [], "state": {"x": 0}}],
        }
    )
    monkeypatch.setattr(sys, "stdin", io.StringIO(valid_check))
    assert ttm.main(["-o", str(tmp_path / "missing_dir" / "out.mmd")]) == 1
    assert "error:" in capsys.readouterr().err

    # 2. Non-UTF-8 input bytes return clean exit 1 (no UnicodeDecodeError traceback)
    bad_bytes = tmp_path / "bad.bin"
    bad_bytes.write_bytes(b"\xff\xfe\x00\x00")
    assert ttm.main([str(bad_bytes)]) == 1
    assert "error:" in capsys.readouterr().err

    # 3. Malformed prove witness/failure, non-dict outcome, and non-list misses return exit 1
    for bad_payload in [
        {
            "version": 1,
            "outcome": {"kind": "failed"},
            "obligations": 1,
            "failures": [
                {
                    "kind": "step_inductive",
                    "pre": {"state": {"x": 0}},
                    "post": {"state": {"x": 1}},
                    "reachability": {"kind": "reachable", "witness": True},
                }
            ],
        },
        {
            "version": 1,
            "outcome": {"kind": "failed"},
            "obligations": 1,
            "failures": ["bad"],
        },
        {
            "version": 1,
            "outcome": "failed",
            "trace": [{"action": None, "args": [], "state": {"x": 0}}],
        },
        {
            "version": 1,
            "outcome": {"kind": "diverges", "line": 2, "misses": "not-a-list"},
            "behavior": [{"line": 1, "action": None, "args": [], "state": {"x": 0}}],
        },
    ]:
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(bad_payload)))
        assert ttm.main([]) == 1
        assert "error:" in capsys.readouterr().err

    # 4. spock 0.13's `spock test --json` summary rejected cleanly instead of 1-box diagram
    test_summary = json.dumps(
        {
            "version": 1,
            "passed": 1,
            "failed": 0,
            "seconds": 0.05,
            "results": [{"spec": "a.spock", "model": "m", "passed": True}],
        }
    )
    monkeypatch.setattr(sys, "stdin", io.StringIO(test_summary))
    assert ttm.main([]) == 1
    assert "spock test --json" in capsys.readouterr().err

    # 5. Boolean back_to / out-of-range back_to rejected cleanly (never STrue)
    for bad_back_to in [True, False, -1, 5]:
        monkeypatch.setattr(
            sys,
            "stdin",
            io.StringIO(
                json.dumps(
                    {
                        "version": 1,
                        "outcome": {"kind": "property", "name": "live"},
                        "trace": [{"action": None, "args": [], "state": {"x": 0}}],
                        "back_to": bad_back_to,
                    }
                )
            ),
        )
        assert ttm.main([]) == 1
        assert "back_to" in capsys.readouterr().err

    # 6. Boolean trace step line rejected cleanly (never LTrue)
    monkeypatch.setattr(
        sys,
        "stdin",
        io.StringIO(
            json.dumps(
                {
                    "version": 1,
                    "outcome": {"kind": "matches"},
                    "behavior": [{"line": True, "action": None, "args": [], "state": {"x": 0}}],
                }
            )
        ),
    )
    assert ttm.main([]) == 1
    assert "non-integer 'line'" in capsys.readouterr().err

    # 7. A state whose fields share names with a report's keys renders cleanly
    for state in [
        {"obligations": ["t1"], "pc": "Idle"},
        {"behavior": "active", "step": 1},
        {"outcome": "Committed", "rm": "r1"},
    ]:
        rendered = _render_json(json.dumps({"state": state}) + "\n")
        assert "  [*] --> S0" in rendered
        assert "state " in rendered

    # 8. --diff-only distinguishes bool vs int (top-level and nested)
    diff_out = _render_json(
        [
            {"state": {"v": 0, "flag": 1, "xs": [0]}},
            {"state": {"v": False, "flag": True, "xs": [False]}},
        ],
        diff_only=True,
    )
    s1_line = next(line for line in diff_out.splitlines() if "as S1" in line)
    assert "(unchanged)" not in s1_line
    assert "v = false" in s1_line
    assert "flag = true" in s1_line
    assert "xs = [false]" in s1_line

    # 9. Closed stdout pipe exits 0 silently without BrokenPipeError or exit 120
    probe_file = tmp_path / "probe.json"
    probe_file.write_text(valid_check, encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, str(SCRIPT_PATH), str(probe_file)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert proc.stdout is not None and proc.stderr is not None
    proc.stdout.close()
    stderr_text = proc.stderr.read().decode("utf-8")
    assert proc.wait() == 0
    assert stderr_text == ""


def test_partial_observations_action_only_and_input_kinds(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 1. Exact case from review: partial trace with --diff-only must NOT emit y = (removed)
    partial_raw = '{"state":{"x":0,"y":0}}\n{"action":"increment","state":{"x":1}}\n'
    partial_diagram = ttm.parse_input(partial_raw)
    assert partial_diagram.input_kind == "partial_observation"
    out = ttm.render_mermaid(partial_diagram, diff_only=True)
    assert "%% partial runtime observations (omitted fields are unobserved)" in out
    assert "(removed)" not in out
    assert "S0 --> S1 : increment" in out
    s1_line = next(line for line in out.splitlines() if "as S1" in line)
    assert "x = 1" in s1_line
    assert "y =" not in s1_line

    # 2. Cumulative last-observed tracking across 3 partial steps
    cumulative = _render_json(
        '{"state":{"x":0,"y":0}}\n'
        '{"action":"increment","state":{"x":1}}\n'
        '{"action":"check","state":{"y":0}}\n',
        diff_only=True,
    )
    assert "(removed)" not in cumulative
    s2_line = next(line for line in cumulative.splitlines() if "as S2" in line)
    assert "(unchanged)" in s2_line

    # 3. Action-only observations render "(unobserved)" state with action edge label
    action_only = _render_json(
        '{"state":{"x":0,"y":0}}\n'
        '{"action":"increment"}\n'
        '{"action":"take","args":["w1"],"state":{"x":2}}\n',
        diff_only=True,
    )
    assert "(removed)" not in action_only
    assert "action = increment" not in action_only
    assert "S0 --> S1 : increment" in action_only
    assert "S1 --> S2 : take(w1)" in action_only
    a_s1 = next(line for line in action_only.splitlines() if "as S1" in line)
    a_s2 = next(line for line in action_only.splitlines() if "as S2" in line)
    assert "(unobserved)" in a_s1
    assert "x = 2" in a_s2

    # Without --diff-only, action-only also shows (unobserved)
    action_only_full = _render_json('{"state":{"x":0}}\n{"action":"increment"}\n')
    assert "(unobserved)" in next(line for line in action_only_full.splitlines() if "as S1" in line)

    # 4. Line 0 explicit action labels [*] --> S0 edge
    init_action_out = _render_json('{"action":"State::init","state":{"x":0}}\n')
    assert "  [*] --> S0 : init" in init_action_out

    # 5. Distinct input_kind tags across check / prove / trace / ndjson
    assert (
        ttm.parse_input(
            json.dumps(
                {
                    "version": 1,
                    "outcome": {"kind": "invariant", "name": "safe"},
                    "trace": [{"action": None, "args": [], "state": {"x": 0}}],
                }
            )
        ).input_kind
        == "complete_model"
    )
    assert (
        ttm.parse_input(
            json.dumps(
                {
                    "version": 1,
                    "outcome": {"kind": "failed"},
                    "obligations": 1,
                    "failures": [{"kind": "step_inductive", "pre": {"state": {"x": 0}}}],
                }
            )
        ).input_kind
        == "complete_model"
    )
    assert (
        ttm.parse_input(
            json.dumps(
                {
                    "version": 1,
                    "outcome": {"kind": "matches"},
                    "behavior": [{"line": 1, "action": None, "args": [], "state": {"x": 0}}],
                }
            )
        ).input_kind
        == "reconstructed_behavior"
    )

    # 6. Invalid observation envelope field types return clean exit 1
    for bad_obs in [
        '{"action": 123}\n',
        '{"action": "go", "args": "bad"}\n',
        '{"state": 42}\n',
    ]:
        monkeypatch.setattr(sys, "stdin", io.StringIO(bad_obs))
        assert ttm.main([]) == 1
        assert "error:" in capsys.readouterr().err


def _box(out: str, node_id: str) -> str:
    return next(line for line in out.splitlines() if line.endswith(f" as {node_id}"))


def test_unchecked_rules_are_named_in_the_last_note(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    out = _render_json((FIXTURES / "check_two_owned_and_liveness.json").read_text())
    assert (
        "note right of S2 : breaks not_two_owned<br/>spock stops at the first rule it finds "
        "broken, so other rules may break too<br/>this run did not check all of ends_locked" in out
    )

    matched = _render_json(
        {
            "version": 1,
            "outcome": {"kind": "matches"},
            "unchecked": ["State::a", "b"],
            "behavior": [{"line": 1, "action": None, "args": [], "state": {"x": 0}}],
        }
    )
    assert "note right of S0 : this run did not check all of a, b" in matched

    for bad in ["State::a", [1]]:
        payload = {
            "version": 1,
            "outcome": {"kind": "invariant", "name": "safe"},
            "unchecked": bad,
            "trace": [{"action": None, "args": [], "state": {"x": 0}}],
        }
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
        assert ttm.main([]) == 1
        assert "'unchecked'" in capsys.readouterr().err


def test_real_lasso_marks_the_loop_not_a_state() -> None:
    out = _render_json((FIXTURES / "check_liveness.json").read_text())
    assert "S1 --> S0 : rotate" in out
    assert (
        "note right of S1 : goes back to Init and repeats forever, so it breaks property "
        "ends_locked" in out
    )
    assert "class S0 repeats" in out and "class S1 repeats" in out
    assert "classDef breaks" not in out


@pytest.mark.parametrize(
    ("path", "model"), _report_cases(), ids=lambda case: getattr(case, "stem", case)
)
def test_labels_and_notes_have_no_colon(path: Path, model: str | None) -> None:
    # Mermaid 10 and 11 fail to parse a colon in an arrow's label or a note.
    for diff_only in (False, True):
        out = _render_json(path.read_text(), diff_only=diff_only, model=model)
        for line in out.splitlines():
            if " --> " in line or line.lstrip().startswith("note "):
                head, sep, text = line.partition(" : ")
                assert ":" not in text, line


def test_colon_in_arguments_and_misses_is_an_entity() -> None:
    out = _render_json((FIXTURES / "check_map_arg.json").read_text())
    assert "S0 --> S1 : set_flags({0#58; true, 1#58; true})" in out

    deadlock = _render_json((FIXTURES / "check_locked_deadlocks.json").read_text())
    assert "note right of S2 : deadlock#58; no enabled action" in deadlock

    diverges = _render_json((FIXTURES / "trace_run_bad.json").read_text())
    assert "S1 --> Diverge : phase#58; seen Locked != spec Closed" in diverges

    init = _render_json('{"action": "State::init", "args": [{"k": 1}], "state": {"x": 0}}\n')
    assert "[*] --> S0 : init({k#58; 1})" in init


def test_diff_only_prints_changed_map_entries() -> None:
    out = _render_json((FIXTURES / "check_two_owned_and_liveness.json").read_text(), diff_only=True)
    assert _box(out, "S1").endswith('"Step 1<br/>owner[0] = Some(0)<br/>n = 1" as S1')

    entries = _render_json(
        [
            {"state": {"m": [["a", 1], ["b", 2], ["c", 3]]}},
            {"state": {"m": [["a", 1], ["b", 5], ["d", 4]]}},
        ],
        diff_only=True,
    )
    assert "m[b] = 5<br/>m[d] = 4<br/>m[c] = (removed)" in _box(entries, "S1")


@pytest.mark.parametrize(
    ("before", "after", "line"),
    [
        # A reordered sequence of pairs changes no entry.
        ([[1, 0], [2, 1]], [[2, 1], [1, 0]], "q = {2: 1, 1: 0}"),
        # A new entry in front: replaying it at the end gives another order.
        ([[1, 0]], [[0, 0], [1, 0]], "q = {0: 0, 1: 0}"),
        # Keys that repeat, and an empty list, aren't entries.
        ([[1, 0], [1, 1]], [[1, 0]], "q = {1: 0}"),
        ([], [[1, 0]], "q = {1: 0}"),
        ([[1, 0]], [], "q = []"),
    ],
)
def test_diff_only_prints_whole_value_when_entries_cannot_rebuild_it(
    before: list[Any], after: list[Any], line: str
) -> None:
    out = _render_json([{"state": {"q": before}}, {"state": {"q": after}}], diff_only=True)
    assert _box(out, "S1").endswith(f'"Step 1<br/>{line}" as S1')


def _rebuild(read: list[list[int]], lines: list[str]) -> list[list[int]]:
    """Replay a box's lines for field `q` as a reader does (notes/spock/trace_to_mermaid/)."""
    if lines == ["(unchanged)"]:
        return read
    whole = [line for line in lines if line.startswith("q = ")]
    if whole:
        text = whole[0][len("q = ") :]
        # `k: v` entries, or `(k, v)` pairs when a key repeats.
        return [[int(k), int(v)] for k, v in re.findall(r"(\d+)(?:: |, )(\d+)", text)]
    out = [list(pair) for pair in read]
    for line in lines:
        match = re.fullmatch(r"q\[(\d+)\] = (.+)", line)
        assert match is not None, line
        key, value = match.groups()
        at = next((i for i, pair in enumerate(out) if pair[0] == int(key)), None)
        if value == "(removed)":
            assert at is not None
            del out[at]
        elif at is None:
            out.append([int(key), int(value)])
        else:
            out[at][1] = int(value)
    return out


def test_diff_only_lines_rebuild_every_value() -> None:
    # The Python side of notes/spock/trace_to_mermaid/diff_only.spock: every list of up to three
    # pairs over three keys and two values, then any other, is rebuilt from the lines alone.
    pairs = [[k, v] for k in range(3) for v in range(2)]
    values = [
        list(map(list, combo)) for n in range(4) for combo in itertools.product(pairs, repeat=n)
    ]
    for before, after in itertools.product(values, repeat=2):
        lines = ttm._select_fields(
            {"q": after},
            {"q": before},
            fields_filter=None,
            diff_only=True,
            input_kind="complete_model",
        )
        assert _rebuild(before, lines) == after, (before, after, lines)


def test_json_lines_of_reports_need_a_model_when_there_are_several(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    lines = (MAIN / "check.jsonl").read_text()
    with pytest.raises(ttm.TraceError, match="6 reports, for models fixed, skips_signoff, "):
        ttm.parse_input(lines)
    with pytest.raises(ttm.TraceError, match="no report for model 'nope'; the input has fixed"):
        ttm.parse_input(lines, model="nope")

    out = _render_json(lines, model="tries_wrap")
    assert "S3 --> S4 : retry" in out and "class S4 breaks" in out
    assert "%% expect = invariant(State.tries_not_zero): met" in out

    one = next(line for line in lines.splitlines() if '"model":"tries_wrap"' in line)
    assert _render_json(one) == out
    with pytest.raises(ttm.TraceError, match="no report for model 'fixed'"):
        ttm.parse_input(one, model="fixed")

    other = one.replace('"spec":"features.spock"', '"spec":"other.spock"')
    with pytest.raises(ttm.TraceError, match="2 reports for model 'tries_wrap', from features"):
        ttm.parse_input(f"{one}\n{other}\n", model="tries_wrap")
    with pytest.raises(ttm.TraceError, match="mixes spock reports with other JSON lines"):
        ttm.parse_input(f'{one}\n{{"state": {{"x": 0}}}}\n')
    with pytest.raises(ttm.TraceError, match="--model picks a spock report"):
        ttm.parse_input('{"state": {"x": 0}}\n{"state": {"x": 1}}\n', model="m")

    path = tmp_path / "check.jsonl"
    path.write_text(lines)
    assert ttm.main([str(path)]) == 1
    assert "pick one with --model NAME" in capsys.readouterr().err
    assert ttm.main([str(path), "--model", "tries_wrap"]) == 0
    assert capsys.readouterr().out == out

    proofs = (MAIN / "prove.jsonl").read_text()
    unreached = _render_json(proofs, model="proof", failure_index=1)
    assert 'state "CTI pre-state (unreached within depth 6)<br/>x = 2<br/>y = 0" as S0' in unreached
    witness = _render_json(proofs, model="with_helper")
    assert "S2 --> S3 : inc" in witness and "class S3 breaks" in witness


def test_branching_and_probability_rules_say_what_they_are_about() -> None:
    lines = (MAIN / "check.jsonl").read_text()
    branching = _render_json(lines, model="may_cancel")
    assert (
        "note right of S1 : breaks property can_still_ship here#58; a branching rule, about the "
        "paths that can start here" in branching
    )
    assert "class S1 breaks" in branching

    chance = _render_json(lines, model="may_park")
    assert (
        "note right of S0 : breaks property ships from here#58; a probability rule, about all "
        "the runs that start here" in chance
    )

    report = json.loads(next(line for line in lines.splitlines() if "may_park" in line))
    report["trace_kind"] = "sideways"
    with pytest.raises(ttm.TraceError, match="unknown 'trace_kind' 'sideways'"):
        ttm.parse_input(json.dumps(report))


def test_the_note_says_spock_stops_at_the_first_broken_rule() -> None:
    lines = (MAIN / "check.jsonl").read_text()
    queue = (MAIN / "check_queue.jsonl").read_text()
    stops = ttm._STOPS_HERE  # noqa: SLF001
    # The search stops at an invariant, a step property or a deadlock.
    for text, model in [
        (lines, "tries_wrap"),
        (queue, "step_only"),
        (queue, "locked_deadlocks"),
        ((MAIN / "symbolic.jsonl").read_text(), "proof"),
    ]:
        assert stops in _render_json(text, model=model), model
    # A temporal property is checked after the search, and a proof checks every obligation.
    for text, model in [
        (lines, "skips_signoff"),
        (lines, "may_cancel"),
        (lines, "may_park"),
        (queue, "liveness"),
        ((MAIN / "prove.jsonl").read_text(), "with_helper"),
    ]:
        assert stops not in _render_json(text, model=model), model

    bad_run = _render_json((FIXTURES / "trace_run_bad.json").read_text())
    assert stops not in bad_run
    trace_break = _render_json(
        {
            "version": 1,
            "outcome": {"kind": "invariant", "name": "safe"},
            "behavior": [{"line": 1, "action": None, "args": [], "state": {"x": 0}}],
        }
    )
    assert f"note right of S0 : breaks safe<br/>{stops}" in trace_break


def test_expectation_is_a_comment_when_the_report_has_one() -> None:
    queue = _render_json((MAIN / "check_queue.jsonl").read_text(), model="reorder")
    assert "  %% expect = ok: not met" in queue
    old = _render_json((FIXTURES / "check_reorder.json").read_text())
    assert "%% expect" not in old


def test_fixed_width_integers_print_as_spock_prints_them() -> None:
    assert ttm.format_value({"type": "u8", "value": "254"}) == "254u8"
    assert ttm.format_value({"type": "i64", "value": "-9"}) == "-9i64"
    assert ttm.format_value({"type": "u9", "value": "1"}) == "{type: u9, value: 1}"
    assert ttm.format_value({"type": "u8", "value": 1}) == "{type: u8, value: 1}"
    out = _render_json((MAIN / "check.jsonl").read_text(), model="tries_wrap", diff_only=True)
    assert 'state "Step 4<br/>tries = 0u8" as S4' in out


V016 = FIXTURES / "v0.16"


def test_merged_stdout_and_stderr_skip_spock_notes() -> None:
    """spock 0.16 writes notes, diagnostics and errors on stderr as JSON lines under --json.

    The fixture is `spock check specs/fair_recovery.spock --json 2>&1` from upstream
    `fb6b99b`, answered from the cache, so a note line comes before each report.
    """
    raw = (V016 / "fair_recovery.jsonl").read_text()
    assert any(json.loads(line).get("kind") == "note" for line in raw.splitlines())
    out = _render_json(raw, model="unfair_parking")
    assert "fair_park" in out

    error = json.dumps({"kind": "error", "message": "no models named `x` found", "version": 1})
    with pytest.raises(ttm.TraceError, match="only spock notes, diagnostics or errors"):
        ttm.parse_input(error)
    with pytest.raises(ttm.TraceError, match="only spock notes, diagnostics or errors"):
        ttm.parse_input(error + "\n" + error)


def test_a_passing_possibly_report_draws_its_witness() -> None:
    raw = (V016 / "fair_recovery.jsonl").read_text()
    fair = _render_json(raw, model="fair")
    assert "%% witness for fair_repair: one example, not every path" in fair
    assert "S0 --> S1 : move_to(2)" in fair
    assert "where a fair run can go on" in fair
    assert "classDef breaks" not in fair

    ordinary = _render_json(raw, model="ordinary")
    assert "a shortest path from Init to a state it asks for" in ordinary
    assert "fair run" not in ordinary

    diagram = ttm.parse_input(raw, model="fair", witness="State::fair_repair")
    assert diagram.comments[-1] == "witness for fair_repair: one example, not every path"
    with pytest.raises(ttm.TraceError, match="no witness named 'State::nope'"):
        ttm.parse_input(raw, model="fair", witness="State::nope")
    with pytest.raises(ttm.TraceError, match="no trace steps to render"):
        ttm.parse_input(raw, model="plant")
    with pytest.raises(ttm.TraceError, match="--witness picks a report's witness"):
        ttm.parse_input('{"state": {"x": 0}}', witness="State::p")


V017 = FIXTURES / "v0.17"


def test_pairs_with_a_repeated_key_print_as_pairs_not_a_map() -> None:
    out = _render_json((V017 / "relations.jsonl").read_text(), model="fan_out")
    assert "edges = {A: B}<br/>" in out
    assert "edges = {(A, B), (A, C)}<br/>load = 2/3<br/>#links = 2" in out
    assert ttm.format_value([["A", "B"], ["A", "C"]]) == "{(A, B), (A, C)}"
    assert ttm.format_value([["A", "B"], ["B", "C"]]) == "{A: B, B: C}"


V018 = FIXTURES / "v0.18"


def test_a_diverging_trace_with_prefix_coverage_draws_as_before() -> None:
    """spock 0.18 adds the matched prefix's `coverage` to a diverging trace report.

    The fixture is `spock trace queue.spock run_bad.jsonl --model traced --json` from the
    `v0.18.0` tag. Apart from `coverage` and timing, it is the 0.11.0 report.
    """
    new = json.loads((V018 / "trace_run_bad.json").read_text())
    old = json.loads((FIXTURES / "trace_run_bad.json").read_text())
    assert "coverage" not in old
    assert "State::lock" in new["coverage"]["missing_actions"]
    assert _render_json(new) == _render_json(old)


@pytest.mark.parametrize(
    ("fixture", "says"),
    [
        ("test_pool.json", "a `spock test --json` report has counts, not a run"),
        ("test_pool_leak_fails.json", "a failing test's `replay` command reruns its seed"),
        ("test_list_pool.json", "`spock test --list --json` lists `test` blocks, not a run"),
        ("lint_queue.jsonl", "a `spock lint --json` report lists findings, not a run"),
        ("gen_pool.json", "a `spock trace gen --json` summary holds its runs under `traces`"),
        ("migrate_user_no_deadlock.json", "a `spock migrate --json` report holds the translated"),
    ],
)
def test_a_report_that_holds_no_run_is_refused_not_drawn(fixture: str, says: str) -> None:
    """spock 0.18's `test`, `test --list`, `lint`, `trace gen` and `migrate` reports hold no run.

    Before spock skill 1.7.1 the script drew each as one box of the report's fields, and
    exited 0. The fixtures are from spock 0.18.0. In
    `plugins/spock/skills/spock/references/examples/testing`:

        spock test pool.spock --runtime python --json > test_pool.json
        spock test pool.spock --list --json > test_list_pool.json
        spock trace gen pool.spock --model two_slots --count 2 --steps 3 --json > gen_pool.json
        spock trace gen pool.spock --model two_slots --steps 3 > gen_pool.jsonl

    and in a copy of it with `expect = diverges;` taken out of `pool_leak`:

        spock test pool.spock --test pool_leak --json > test_pool_leak_fails.json

    `lint_queue.jsonl` is `spock lint queue.spock --json` here, and
    `migrate_user_no_deadlock.json` is `spock migrate UserNoDeadlock.tla --json` in
    `tests/fixtures/statechart/corpus/UserNoDeadlock`.
    """
    raw = (V018 / fixture).read_text()
    with pytest.raises(ttm.TraceError, match=re.escape(says)):
        ttm.parse_input(raw)
    with pytest.raises(ttm.TraceError, match=re.escape(says)):
        ttm.parse_input(raw, model="two_slots")


def test_the_failing_test_fixture_failed() -> None:
    (report,) = json.loads((V018 / "test_pool_leak_fails.json").read_text())
    assert report["passed"] is False
    assert report["replay"].startswith("spock test pool.spock --test pool_leak")


def test_a_generated_run_draws_from_init() -> None:
    out = _render_json((V018 / "gen_pool.jsonl").read_text())
    assert "[*] --> S0 : init" in out
    assert "S0 --> S1 : reserve" in out
    assert "S1 --> S2 : release" in out


def test_several_generated_runs_between_headers_say_how_to_draw_one() -> None:
    raw = (
        "generated 2 trace(s) for pool.spock [two_slots] (strategy=coverage, seed=1)\n"
        "--- trace 1 (1 events) ---\n"
        '{"action":"State::init","state":{"free":2,"held":0}}\n'
    )
    with pytest.raises(ttm.TraceError, match=re.escape("pass `--count 1`, or `--out DIR`")):
        ttm.parse_input(raw)


def test_a_line_with_another_key_is_refused_with_the_key_spock_names() -> None:
    with pytest.raises(ttm.TraceError, match="observation step 1: .* not `a`, and spock trace"):
        ttm.parse_input('{}\n{"b": 1, "a": 2}\n')
    with pytest.raises(ttm.TraceError, match="observation step 0: .* not `pc`"):
        ttm.parse_input('{"pc": "Solo"}')


def _has_spock_018() -> bool:
    if shutil.which("spock") is None:
        return False
    version = subprocess.run(
        ["spock", "--version"], capture_output=True, text=True, check=False
    ).stdout
    return version.startswith("spock 0.18.")


# A run's second line: shapes `spock trace` reads, and shapes it refuses with exit 150.
_LINE_SHAPES = [
    "{}",
    '{"state": {"n": 7}}',
    '{"action": "State::grab", "args": [0]}',
    '{"args": []}',
    '{"phase": "Open"}',
    '{"state": {}, "kind": "note"}',
    '{"b": 1, "a": 2}',
    '{"lints": [], "version": 1}',
    '{"mode": "drive", "entry": "x"}',
]


@pytest.mark.skipif(not _has_spock_018(), reason="needs spock 0.18 on PATH")
@pytest.mark.parametrize("line", _LINE_SHAPES)
def test_the_script_refuses_a_line_when_spock_trace_refuses_it(line: str) -> None:
    """`spock trace` decides which lines make a run; the script draws the same ones.

    spock refuses a line with a key other than `action`, `args` and `state`, and names the
    first such key in sorted order. A line it reads may still not match the model (exit 14).
    """
    raw = "{}\n" + line + "\n"
    run = subprocess.run(
        ["spock", "trace", "queue.spock", "-", "--model", "traced"],
        input=raw,
        capture_output=True,
        text=True,
        cwd=FIXTURES,
        check=False,
    )
    spock_refuses = run.returncode == 150 and "a line has" in run.stderr
    try:
        ttm.parse_input(raw)
    except ttm.TraceError as err:
        assert spock_refuses, run.stderr
        named = re.search(r"not `[^`]+`", run.stderr)
        if "a line of a run has" in str(err):
            assert named is not None and named.group(0) in str(err)
    else:
        assert not spock_refuses, run.stderr
