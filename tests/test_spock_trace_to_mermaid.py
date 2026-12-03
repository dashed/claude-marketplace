"""Offline unit tests for spock's single-trace Mermaid renderer."""

from __future__ import annotations

import importlib.util
import io
import json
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


def _render_json(payload: Any, **kwargs: Any) -> str:
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    diagram = ttm.parse_input(raw, failure_index=kwargs.pop("failure_index", 0))
    return ttm.render_mermaid(diagram, **kwargs)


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
    assert "status = {w1: Busy(0), w2: Pair(r1, Prepared)}" in s1_line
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
    assert "note right of S1 : breaks property eventually_done" in explicit
    assert "class S1 breaks" in explicit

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
    assert "note right of S1 : breaks step_inductive: ind_inv" in unreachable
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
    assert "S0 --> Diverge : pc[a]: seen Done != spec Working" in diverges
    assert "class Diverge breaks" in diverges


def test_raw_ndjson_lines_and_cli_out(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ndjson_path = tmp_path / "run.jsonl"
    ndjson_path.write_text(
        '{"pc": "Idle", "msg": {"PreparedMsg": {"rm": "r1"}}}\n'
        '{"action": "State::finish", "args": ["r1"], "state": {"pc": "Done", "msg": "None"}}\n',
        encoding="utf-8",
    )
    out_path = tmp_path / "trace.mmd"

    rc = ttm.main([str(ndjson_path), "-o", str(out_path)])
    assert rc == 0
    written = out_path.read_text(encoding="utf-8")
    assert "msg = PreparedMsg(rm=r1)" in written
    assert "S0 --> S1 : finish(r1)" in written

    monkeypatch.setattr(sys, "stdin", io.StringIO('{"pc": "Solo"}\n'))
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

    # 4. spock test --json summary report rejected cleanly instead of 1-box diagram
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

    # 7. Valid 1-line NDJSON objects with reserved keys render cleanly
    for ndjson_obj in [
        {"obligations": ["t1"], "pc": "Idle"},
        {"behavior": "active", "step": 1},
        {"outcome": "Committed", "rm": "r1"},
    ]:
        rendered = _render_json(json.dumps(ndjson_obj) + "\n")
        assert "  [*] --> S0" in rendered
        assert "state " in rendered

    # 8. --diff-only distinguishes bool vs int (top-level and nested)
    diff_out = _render_json(
        [
            {"v": 0, "flag": 1, "xs": [0]},
            {"v": False, "flag": True, "xs": [False]},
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
