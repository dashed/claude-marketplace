"""Tests for the statechart skill's command.

The corpus in tests/fixtures/statechart/corpus came with the skill from pstack
(cursor/plugins): each case has a spec, what TLC printed for each run when the corpus was
recorded, and the chart.mmd and report.md that the command must write. `runs.log` lists
the configs that the command gives TLC. The fixture `java` replays the recorded
output, so these tests need no TLC or Java. With TLA2TOOLS set to tla2tools.jar, the last
test runs real TLC on each spec.

The lifecycle tests replay the paths that TLC found in a model of the command
(notes/statechart/): the command killed at each point, Ctrl-C, a reader of stdout that goes
away, and each step that can fail. After each, no process of the check may run and no folder
of the command may stay.
"""

from __future__ import annotations

import errno
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
COMMAND = ROOT / "plugins/statechart/skills/statechart/scripts/statechart.py"
FIXTURES = ROOT / "tests/fixtures/statechart"
CORPUS = FIXTURES / "corpus"
CASES = sorted(p.name for p in CORPUS.iterdir() if p.is_dir())


def run(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(COMMAND), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, **(env or {})},
        check=False,
    )


def replay(case: Path, log: Path | None = None) -> dict[str, str]:
    env = {
        "JAVA": str(FIXTURES / "java"),
        "TLA2TOOLS": "replay",
        "EVERYSTATE": str(FIXTURES / "no-everystate"),
        "STATECHART_REPLAY": str(case),
    }
    if log:
        env["STATECHART_LOG"] = str(log)
    return env


def as_everystate(report: str) -> str:
    return report.replace("TLC", "everystate")


def expected_exit(case: Path) -> int:
    first = case / "verdict-1.exit"
    plain = int(first.read_text()) if first.exists() else 0
    return 0 if plain == 0 else 1 if plain in (11, 12, 13) else 2


def view_args(case: Path) -> list[str]:
    view = case / "view.py"
    return ["--view", str(view)] if view.exists() else []


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def chart_md(chart: str, report: str) -> str:
    """chart.md: chart.mmd in a mermaid block, then the Chart key that report.md gives."""
    key = report.partition("\n## Chart key\n")[2].split("\n\n", 1)[0].rstrip("\n")
    return f"```mermaid\n{chart}```\n" + (f"\n**Chart key**\n\n{key}\n" if key else "")


@pytest.mark.parametrize("name", CASES)
def test_corpus_case_gives_its_chart_report_and_tlc_runs(name: str, tmp_path: Path) -> None:
    case = CORPUS / name
    out = tmp_path / "out"
    log = tmp_path / "runs.log"
    r = run(str(case / f"{name}.tla"), *view_args(case), "--out", str(out), env=replay(case, log))
    assert r.stderr == ""
    assert r.returncode == expected_exit(case)
    assert read(log) == read(case / "runs.log")
    assert read(out / "report.md") == read(case / "report.md")
    chart = case / "chart.mmd"
    if chart.exists():
        assert read(out / "chart.mmd") == read(chart)
        assert read(out / "chart.md") == chart_md(read(chart), read(case / "report.md"))
    else:
        assert not (out / "chart.mmd").exists()
        assert not (out / "chart.md").exists()
    assert r.stdout == f"{read(case / 'report.md')}\nWrote {out}\n"


def test_a_spec_in_a_folder_whose_name_is_not_ascii_checks_under_the_posix_locale(
    tmp_path: Path,
) -> None:
    case = tmp_path / "spec-é"
    shutil.copytree(CORPUS / "Login", case)
    out = case / "out"
    env = {**replay(case), "LC_ALL": "POSIX", "LC_CTYPE": "", "LANG": ""}
    r = run(str(case / "Login.tla"), "--view", str(case / "view.py"), "--out", str(out), env=env)
    assert r.stderr == ""
    assert r.returncode == 0
    assert read(out / "chart.mmd") == read(CORPUS / "Login" / "chart.mmd")


def test_the_command_writes_only_to_a_new_or_empty_folder(tmp_path: Path) -> None:
    case = CORPUS / "Counter"
    out = tmp_path / "out"
    out.mkdir()
    (out / "b.txt").write_text("")
    (out / "a.txt").write_text("")
    r = run(str(case / "Counter.tla"), "--out", str(out), env=replay(case))
    assert r.returncode == 2
    assert r.stderr == (
        f"{out} is not empty. It has a.txt. The command writes only to a new or empty folder. "
        "Pass --out with a new folder.\n"
    )
    assert sorted(p.name for p in out.iterdir()) == ["a.txt", "b.txt"]


def test_an_empty_output_folder_gets_the_files(tmp_path: Path) -> None:
    case = CORPUS / "Counter"
    out = tmp_path / "out"
    out.mkdir()
    r = run(str(case / "Counter.tla"), "--out", str(out), env=replay(case))
    assert r.returncode == expected_exit(case)
    assert sorted(p.name for p in out.iterdir()) == [
        "chart.md",
        "chart.mmd",
        "report.md",
        "tlc.out",
    ]


def test_a_missing_config_is_named(tmp_path: Path) -> None:
    spec = tmp_path / "Lone.tla"
    spec.write_text("---- MODULE Lone ----\n====\n")
    r = run(str(spec))
    assert r.returncode == 2
    assert r.stderr == f"Cannot find the TLC config {tmp_path / 'Lone.cfg'}. Pass --config FILE.\n"


def test_usage_errors_print_the_usage() -> None:
    r = run("--colour", "x", "a.tla")
    assert r.returncode == 2
    assert r.stderr.startswith("Unknown option '--colour'.")
    assert "Usage: statechart SPEC.tla" in r.stderr
    r = run("a.tla", "b.tla")
    assert r.stderr.startswith("Give one SPEC.tla.\n\nUsage:")


def check_with_view(tmp_path: Path, source: str) -> subprocess.CompletedProcess[str]:
    case = CORPUS / "Login"
    view = tmp_path / "view.py"
    view.write_text(source)
    return run(
        str(case / "Login.tla"),
        "--view",
        str(view),
        "--out",
        str(tmp_path / "out"),
        env=replay(case),
    )


def test_a_view_name_that_the_command_does_not_read_is_refused(tmp_path: Path) -> None:
    r = check_with_view(tmp_path, "def states(v):\n    return v['main']\n")
    assert r.returncode == 2
    assert r.stderr == (
        "The view defines states, which the command does not read. Define only state, step, "
        "group, colors and title, and start any other name with _.\n"
    )


def test_private_names_and_imports_in_a_view_are_not_read(tmp_path: Path) -> None:
    source = (
        "from __future__ import annotations\n"
        "import re\n"
        "from typing import Any\n"
        "_SPLIT = re.compile(r'\\.')\n\n"
        "def state(v: dict[str, Any]) -> list[str]:\n"
        "    return _SPLIT.split(v['main'])\n"
    )
    r = check_with_view(tmp_path, source)
    assert r.stderr == ""
    assert read(tmp_path / "out" / "chart.mmd") == read(CORPUS / "Login" / "chart.mmd")


def test_a_view_gets_functions_as_dicts_with_index_keys_first() -> None:
    code = (
        "from frontends.value import parse_value\n"
        "from frontends.view import json\n"
        'print(json(parse_value(\'(2 :> "b" @@ 1 :> "a" @@ "k" :> "c")\')))\n'
        "print(json(parse_value('[b |-> 1, a |-> {3, 1}]')))\n"
    )
    r = subprocess.run(
        [sys.executable, "-c", code],
        cwd=COMMAND.parent,
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.stderr == ""
    assert r.stdout == "{'1': 'a', '2': 'b', 'k': 'c'}\n{'b': 1, 'a': [3, 1]}\n"


def processes_naming(path: Path) -> list[str]:
    listing = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True, check=True)
    return [line for line in listing.stdout.splitlines() if str(path) in line]


def settle(path: Path) -> list[str]:
    deadline = time.monotonic() + 10
    while processes_naming(path) and time.monotonic() < deadline:
        time.sleep(0.2)
    return processes_naming(path)


def slow_check(tmp_path: Path) -> tuple[list[str], dict[str, str]]:
    case = CORPUS / "Counter"
    (tmp_path / "tmp").mkdir()
    env = {**replay(case), "STATECHART_DELAY": "3", "TMPDIR": str(tmp_path / "tmp")}
    return [str(case / "Counter.tla"), "--out", str(tmp_path / "out")], env


def test_a_reader_who_stops_reading_does_not_change_the_exit_code(tmp_path: Path) -> None:
    case = CORPUS / "Counter"
    out = tmp_path / "out"
    p = subprocess.Popen(
        [sys.executable, str(COMMAND), str(case / "Counter.tla"), "--out", str(out)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, **replay(case)},
    )
    assert p.stdout is not None and p.stderr is not None
    p.stdout.close()
    assert p.wait() == expected_exit(case)
    assert p.stderr.read() == b""
    assert sorted(f.name for f in out.iterdir()) == [
        "chart.md",
        "chart.mmd",
        "report.md",
        "tlc.out",
    ]


lifecycle_only_posix = pytest.mark.skipif(sys.platform == "win32", reason="SIGKILL and ps")


@lifecycle_only_posix
@pytest.mark.parametrize("when", ["before-worker", "after-worker"])
def test_a_command_killed_while_it_starts_leaves_no_check_and_no_folders(
    when: str, tmp_path: Path
) -> None:
    args, env = slow_check(tmp_path)
    r = subprocess.run(
        [sys.executable, str(FIXTURES / "die_at.py"), when, str(COMMAND), *args],
        capture_output=True,
        env={**os.environ, **env},
        check=False,
    )
    assert r.returncode == -signal.SIGKILL
    assert settle(tmp_path) == []
    assert sorted(p.name for p in tmp_path.iterdir()) == ["tmp"]
    assert list((tmp_path / "tmp").iterdir()) == []


@lifecycle_only_posix
@pytest.mark.parametrize(
    ("when", "said"),
    [
        ("janitor-fails", os.strerror(errno.EAGAIN)),
        ("janitor-dies", "The janitor process ended, so the command stopped the check."),
        ("worker-fails", os.strerror(errno.EAGAIN)),
        ("temp-fails", os.strerror(errno.EACCES)),
        ("report-fails", os.strerror(errno.EIO)),
    ],
)
def test_a_command_that_cannot_finish_a_step_exits_2_and_leaves_no_check_and_no_folders(
    when: str, said: str, tmp_path: Path
) -> None:
    args, env = slow_check(tmp_path)
    r = subprocess.run(
        [sys.executable, str(FIXTURES / "die_at.py"), when, str(COMMAND), *args],
        capture_output=True,
        text=True,
        env={**os.environ, **env},
        check=False,
    )
    assert r.returncode == 2
    assert said in r.stderr
    assert settle(tmp_path) == []
    assert sorted(p.name for p in tmp_path.iterdir()) == ["tmp"]
    assert list((tmp_path / "tmp").iterdir()) == []


@lifecycle_only_posix
@pytest.mark.parametrize(
    ("sent", "status"), [(signal.SIGKILL, -signal.SIGKILL), (signal.SIGINT, 130)]
)
def test_a_command_stopped_while_tlc_runs_leaves_no_check_and_no_folders(
    sent: signal.Signals, status: int, tmp_path: Path
) -> None:
    args, env = slow_check(tmp_path)
    p = subprocess.Popen(
        [sys.executable, str(COMMAND), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, **env},
    )
    deadline = time.monotonic() + 10
    while len(processes_naming(tmp_path)) < 3 and time.monotonic() < deadline:
        time.sleep(0.1)
    p.send_signal(sent)
    assert p.wait() == status
    assert settle(tmp_path) == []
    assert sorted(f.name for f in tmp_path.iterdir()) == ["tmp"]
    assert list((tmp_path / "tmp").iterdir()) == []


@lifecycle_only_posix
def test_a_file_put_into_out_while_tlc_runs_keeps_the_command_from_writing(
    tmp_path: Path,
) -> None:
    args, env = slow_check(tmp_path)
    out = tmp_path / "out"
    p = subprocess.Popen(
        [sys.executable, str(COMMAND), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env={**os.environ, **env},
    )
    deadline = time.monotonic() + 10
    while len(processes_naming(tmp_path)) < 3 and time.monotonic() < deadline:
        time.sleep(0.1)
    out.mkdir()
    (out / "a.txt").write_text("")
    stdout, stderr = p.communicate()
    assert p.returncode == 2
    assert stderr == (
        f"{out / 'a.txt'} appeared while the check ran, so the command wrote nothing. "
        "Pass --out with a new folder.\n"
    )
    assert stdout == ""
    assert sorted(f.name for f in out.iterdir()) == ["a.txt"]
    assert settle(tmp_path) == []
    assert sorted(f.name for f in tmp_path.iterdir()) == ["out", "tmp"]
    assert list((tmp_path / "tmp").iterdir()) == []


@pytest.mark.skipif(not os.environ.get("TLA2TOOLS"), reason="set TLA2TOOLS to run TLC")
@pytest.mark.parametrize("name", CASES)
def test_corpus_case_gives_its_chart_and_report_when_tlc_runs(name: str, tmp_path: Path) -> None:
    case = CORPUS / name
    out = tmp_path / "out"
    r = run(str(case / f"{name}.tla"), *view_args(case), "--engine", "tlc", "--out", str(out))
    assert r.stderr == ""
    assert r.returncode == expected_exit(case)
    assert read(out / "report.md") == read(case / "report.md")
    if (case / "chart.mmd").exists():
        assert read(out / "chart.mmd") == read(case / "chart.mmd")


def _tlc_msg(code: int, level: int, text: str) -> str:
    return f"@!@!@STARTMSG {code}:{level} @!@!@\n{text}\n@!@!@ENDMSG {code} @!@!@"


def _tlc_hold_out(distinct: int = 2) -> str:
    return "\n".join(
        [
            _tlc_msg(2262, 0, "TLC2 Version 2.19 of 08 August 2024"),
            _tlc_msg(2185, 0, "Starting..."),
            _tlc_msg(2190, 0, "Finished computing initial states: 1 distinct state generated."),
            _tlc_msg(2193, 0, "Model checking completed. No error has been found."),
            _tlc_msg(
                2199,
                0,
                f"{distinct} states generated, {distinct} distinct states found, 0 states left on queue.",
            ),
            _tlc_msg(2186, 0, "Finished in 10ms"),
        ]
    )


def _tlc_break_out(inv: str, var_name: str, var_val: str) -> str:
    return "\n".join(
        [
            _tlc_msg(2262, 0, "TLC2 Version 2.19 of 08 August 2024"),
            _tlc_msg(2185, 0, "Starting..."),
            _tlc_msg(2190, 0, "Finished computing initial states: 1 distinct state generated."),
            _tlc_msg(2110, 1, f"Invariant {inv} is violated."),
            _tlc_msg(2121, 1, "The behavior up to this point is:"),
            _tlc_msg(2217, 4, f"1: <Initial predicate>\n/\\ {var_name} = {var_val}"),
            _tlc_msg(
                2199, 0, "2 states generated, 2 distinct states found, 0 states left on queue."
            ),
            _tlc_msg(2186, 0, "Finished in 10ms"),
        ]
    )


def _tlc_stop_out(message: str) -> str:
    return "\n".join(
        [
            _tlc_msg(2262, 0, "TLC2 Version 2.19 of 08 August 2024"),
            _tlc_msg(2185, 0, "Starting..."),
            _tlc_msg(1000, 1, message),
            _tlc_msg(2186, 0, "Finished in 10ms"),
        ]
    )


def _sany_xml(
    module: str,
    variables: list[str],
    ops: list[tuple[str, int, int | None]],
) -> str:
    entries: list[str] = []
    refs: list[str] = []
    uid = 100
    for var in variables:
        uid += 1
        entries.append(
            f"<entry><UID>{uid}</UID><OpDeclNode><uniquename>{var}</uniquename>"
            "<kind>3</kind></OpDeclNode></entry>"
        )
        refs.append(f"<OpDeclNodeRef><UID>{uid}</UID></OpDeclNodeRef>")
    for name, arity, param_arity in ops:
        uid += 1
        op_uid = uid
        params_xml = ""
        if arity > 0 and param_arity is not None:
            param_items: list[str] = []
            for p_idx in range(arity):
                uid += 1
                entries.append(
                    f"<entry><UID>{uid}</UID><FormalParamNode><uniquename>p{p_idx}</uniquename>"
                    f"<arity>{param_arity}</arity></FormalParamNode></entry>"
                )
                param_items.append(
                    f"<leibnizparam><FormalParamNodeRef><UID>{uid}</UID></FormalParamNodeRef>"
                    "<leibniz/></leibnizparam>"
                )
            params_xml = f"<params>{''.join(param_items)}</params>"
        entries.append(
            f"<entry><UID>{op_uid}</UID><UserDefinedOpKind><uniquename>{name}</uniquename>"
            f"<arity>{arity}</arity><level>1</level>{params_xml}</UserDefinedOpKind></entry>"
        )
        refs.append(f"<UserDefinedOpKindRef><UID>{op_uid}</UID></UserDefinedOpKindRef>")
    mod_xml = f"<entry><UID>1</UID><ModuleNode><uniquename>{module}</uniquename>{''.join(refs)}</ModuleNode></entry>"
    return (
        f'<?xml version="1.0" encoding="UTF-8"?><modules><RootModule>{module}</RootModule>'
        f"<context>{mod_xml}{''.join(entries)}</context><ModuleNodeRef><UID>1</UID></ModuleNodeRef></modules>"
    )


def test_overridden_constants_and_assume_run_helpers() -> None:
    code = (
        "from backends.cfg import assume_run\n"
        "from frontends.config import read_config\n"
        "from frontends.spec import overridden_constants\n"
        "cfg = read_config('Sub.cfg', 'CONSTANT A = 1 B = {1, 2} C(1) = 2 D <- E F <- [Mod] G Mod!H <- X')\n"
        "print(sorted(overridden_constants(cfg.sections)))\n"
        "print(assume_run('Sub', {0, 2}))\n"
    )
    r = subprocess.run(
        [sys.executable, "-c", code],
        cwd=COMMAND.parent,
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.stderr == ""
    assert r.returncode == 0
    lines = r.stdout.splitlines()
    assert lines[0] == "['A', 'B', 'C', 'D', 'F']"
    generated = "\n".join(lines[1:])
    assert "EXTENDS Sub" in generated
    assert "ChartTrue0 == TRUE" in generated
    assert "ChartTrue2(ChartArg1, ChartArg2) == TRUE" in generated


def test_assume_operators_report_rule_dependencies_offline(tmp_path: Path) -> None:
    case = tmp_path / "case"
    case.mkdir()
    (case / "Sub.tla").write_text("---- MODULE Sub ----\n====\n", encoding="utf-8")
    (case / "Sub.cfg").write_text(
        "INIT Init\nNEXT Next\nINVARIANT NoPaidTrial\nCONSTANT Assume_Overridden <- TRUE\n",
        encoding="utf-8",
    )
    (case / "sany.out").write_text(
        _sany_xml(
            "Sub",
            ["plan"],
            [
                ("Assume_NoUpgradeDuringTrial", 0, None),
                ("Assume_MigrateNoTrial", 0, None),
                ("Assume_Overridden", 0, None),
                ("Assume_Param", 1, 0),
                ("Assume_HigherOrder", 1, 1),
            ],
        ),
        encoding="utf-8",
    )
    (case / "verdict-1.out").write_text(_tlc_hold_out(2), encoding="utf-8")
    (case / "ChartRun.out").write_text(_tlc_hold_out(2), encoding="utf-8")
    (case / "graph.dot").write_text(
        'strict digraph DiskGraph {\nsubgraph cluster_graph {\n1 [label="plan = \\"free\\"",style = filled]\n}\n}\n',
        encoding="utf-8",
    )
    (case / "assume-Assume_NoUpgradeDuringTrial-1.out").write_text(
        _tlc_break_out("NoPaidTrial", "plan", '"paid"'), encoding="utf-8"
    )
    (case / "assume-Assume_NoUpgradeDuringTrial-1.exit").write_text("12", encoding="utf-8")
    (case / "assume-Assume_NoUpgradeDuringTrial-2.out").write_text(
        _tlc_hold_out(2), encoding="utf-8"
    )
    (case / "assume-Assume_MigrateNoTrial-1.out").write_text(_tlc_hold_out(2), encoding="utf-8")
    (case / "assume-Assume_Param-1.out").write_text(_tlc_hold_out(2), encoding="utf-8")
    (case / "assume-all-1.out").write_text(_tlc_hold_out(2), encoding="utf-8")

    out = tmp_path / "out"
    log = tmp_path / "runs.log"
    r = run(str(case / "Sub.tla"), "--out", str(out), env=replay(case, log))

    assert r.stderr == ""
    assert r.returncode == 0
    runs_log = read(log)
    assert "CONSTANT Assume_NoUpgradeDuringTrial <- ChartTrue0" in runs_log
    assert "CONSTANT Assume_MigrateNoTrial <- ChartTrue0" in runs_log
    assert "CONSTANT Assume_Param <- ChartTrue1" in runs_log
    assert "Assume_Overridden <- ChartTrue" not in runs_log
    assert "Assume_HigherOrder <- ChartTrue" not in runs_log
    assert "CONSTRAINT ChartBound" in runs_log
    report_text = read(out / "report.md")
    assert "## Assumptions" in report_text
    assert "- NoPaidTrial holds only under Assume_NoUpgradeDuringTrial." in report_text
    assert "- Every holding rule still holds without Assume_MigrateNoTrial." in report_text
    assert "- Every holding rule still holds without Assume_Param." in report_text
    assert "together" not in report_text


def test_assume_combined_interaction_bound_and_stop_offline(tmp_path: Path) -> None:
    # Case A: two assumptions break NoBad only when relaxed together
    case_a = tmp_path / "case_a"
    case_a.mkdir()
    (case_a / "Mix.tla").write_text("---- MODULE Mix ----\n====\n", encoding="utf-8")
    (case_a / "Mix.cfg").write_text(
        "INIT Init\nNEXT Next\nINVARIANT NoBad\nCHECK_DEADLOCK FALSE\n", encoding="utf-8"
    )
    (case_a / "sany.out").write_text(
        _sany_xml("Mix", ["x"], [("Assume_A", 0, None), ("Assume_B", 0, None)]), encoding="utf-8"
    )
    (case_a / "verdict-1.out").write_text(_tlc_hold_out(1), encoding="utf-8")
    (case_a / "ChartRun.out").write_text(_tlc_hold_out(1), encoding="utf-8")
    (case_a / "graph.dot").write_text(
        'strict digraph DiskGraph {\nsubgraph cluster_graph {\n1 [label="x = 0",style = filled]\n}\n}\n',
        encoding="utf-8",
    )
    (case_a / "assume-Assume_A-1.out").write_text(_tlc_hold_out(2), encoding="utf-8")
    (case_a / "assume-Assume_B-1.out").write_text(_tlc_hold_out(2), encoding="utf-8")
    (case_a / "assume-all-1.out").write_text(_tlc_break_out("NoBad", "x", "1"), encoding="utf-8")
    (case_a / "assume-all-1.exit").write_text("12", encoding="utf-8")

    out_a = tmp_path / "out_a"
    r_a = run(str(case_a / "Mix.tla"), "--out", str(out_a), env=replay(case_a))
    assert r_a.returncode == 0
    assert "- NoBad holds only under Assume_A and Assume_B together." in read(out_a / "report.md")

    # Case B: assumption relaxation hits the 100,000-state bound
    case_b = tmp_path / "case_b"
    case_b.mkdir()
    (case_b / "Big.tla").write_text("---- MODULE Big ----\n====\n", encoding="utf-8")
    (case_b / "Big.cfg").write_text(
        "INIT Init\nNEXT Next\nINVARIANT Safe\nCHECK_DEADLOCK FALSE\n", encoding="utf-8"
    )
    (case_b / "sany.out").write_text(
        _sany_xml("Big", ["x"], [("Assume_Big", 0, None)]), encoding="utf-8"
    )
    (case_b / "verdict-1.out").write_text(_tlc_hold_out(1), encoding="utf-8")
    (case_b / "ChartRun.out").write_text(_tlc_hold_out(1), encoding="utf-8")
    (case_b / "graph.dot").write_text(
        'strict digraph DiskGraph {\nsubgraph cluster_graph {\n1 [label="x = 0",style = filled]\n}\n}\n',
        encoding="utf-8",
    )
    (case_b / "assume-Assume_Big-1.out").write_text(_tlc_hold_out(100_000), encoding="utf-8")

    out_b = tmp_path / "out_b"
    r_b = run(str(case_b / "Big.tla"), "--out", str(out_b), env=replay(case_b))
    assert r_b.returncode == 0
    assert (
        "- Without Assume_Big, TLC reached the 100,000-state bound before checking Safe."
        in read(out_b / "report.md")
    )

    # Case C: assumption relaxation stops with a TLC error
    case_c = tmp_path / "case_c"
    case_c.mkdir()
    (case_c / "Err.tla").write_text("---- MODULE Err ----\n====\n", encoding="utf-8")
    (case_c / "Err.cfg").write_text(
        "INIT Init\nNEXT Next\nINVARIANT Safe\nCHECK_DEADLOCK FALSE\n", encoding="utf-8"
    )
    (case_c / "sany.out").write_text(
        _sany_xml("Err", ["x"], [("Assume_Err", 0, None)]), encoding="utf-8"
    )
    (case_c / "verdict-1.out").write_text(_tlc_hold_out(1), encoding="utf-8")
    (case_c / "ChartRun.out").write_text(_tlc_hold_out(1), encoding="utf-8")
    (case_c / "graph.dot").write_text(
        'strict digraph DiskGraph {\nsubgraph cluster_graph {\n1 [label="x = 0",style = filled]\n}\n}\n',
        encoding="utf-8",
    )
    (case_c / "assume-Assume_Err-1.out").write_text(
        _tlc_stop_out("Attempted to evaluate an undefined operator."), encoding="utf-8"
    )
    (case_c / "assume-Assume_Err-1.exit").write_text("255", encoding="utf-8")

    out_c = tmp_path / "out_c"
    r_c = run(str(case_c / "Err.tla"), "--out", str(out_c), env=replay(case_c))
    assert r_c.returncode == 0
    report_c = read(out_c / "report.md")
    assert "- Without Assume_Err, TLC stopped with exit 255 before checking Safe." in report_c
    assert "Attempted to evaluate an undefined operator." in report_c


def test_assume_combined_skips_rules_unchecked_in_single_run(tmp_path: Path) -> None:
    cases = [
        (
            "bound",
            _tlc_hold_out(100_000),
            None,
            "- Without Assume_A, TLC reached the 100,000-state bound before checking Safe.",
        ),
        (
            "stop",
            _tlc_stop_out("Attempted to evaluate an undefined operator."),
            "255",
            "- Without Assume_A, TLC stopped with exit 255 before checking Safe.",
        ),
    ]
    for label, a_out, a_exit, expected_line in cases:
        case = tmp_path / label
        case.mkdir()
        (case / "Mix.tla").write_text("---- MODULE Mix ----\n====\n", encoding="utf-8")
        (case / "Mix.cfg").write_text(
            "INIT Init\nNEXT Next\nINVARIANT Safe\nCHECK_DEADLOCK FALSE\n",
            encoding="utf-8",
        )
        (case / "sany.out").write_text(
            _sany_xml("Mix", ["x"], [("Assume_A", 0, None), ("Assume_B", 0, None)]),
            encoding="utf-8",
        )
        (case / "verdict-1.out").write_text(_tlc_hold_out(1), encoding="utf-8")
        (case / "ChartRun.out").write_text(_tlc_hold_out(1), encoding="utf-8")
        (case / "graph.dot").write_text(
            'strict digraph DiskGraph {\nsubgraph cluster_graph {\n1 [label="x = 0",style = filled]\n}\n}\n',
            encoding="utf-8",
        )
        (case / "assume-Assume_A-1.out").write_text(a_out, encoding="utf-8")
        if a_exit is not None:
            (case / "assume-Assume_A-1.exit").write_text(a_exit, encoding="utf-8")
        (case / "assume-Assume_B-1.out").write_text(_tlc_hold_out(2), encoding="utf-8")
        # If the combined run were erroneously invoked, it would falsely report "together".
        (case / "assume-all-1.out").write_text(_tlc_break_out("Safe", "x", "1"), encoding="utf-8")
        (case / "assume-all-1.exit").write_text("12", encoding="utf-8")

        out = tmp_path / f"out_{label}"
        log = tmp_path / f"runs_{label}.log"
        r = run(str(case / "Mix.tla"), "--out", str(out), env=replay(case, log))
        assert r.returncode == 0
        report = read(out / "report.md")
        assert expected_line in report
        assert "- Every holding rule still holds without Assume_B." in report
        assert "together" not in report
        assert not any("Assume_A" in line and "Assume_B" in line for line in read(log).splitlines())


@pytest.mark.skipif(not os.environ.get("TLA2TOOLS"), reason="set TLA2TOOLS to run TLC")
def test_assume_sensitivity_with_real_tlc(tmp_path: Path) -> None:
    case = tmp_path / "sub"
    case.mkdir()
    (case / "Sub.tla").write_text(
        "\n".join(
            [
                "---- MODULE Sub ----",
                "VARIABLES plan, trial",
                "Assume_NoUpgradeDuringTrial == ~trial",
                "Assume_MigrateNoTrial == ~trial",
                'Assume_OnlyFree(p) == p = "free"',
                'Init == plan = "free" /\\ trial = FALSE',
                "StartTrial == plan = \"free\" /\\ ~trial /\\ trial' = TRUE /\\ plan' = plan",
                (
                    "Upgrade == Assume_NoUpgradeDuringTrial /\\ Assume_OnlyFree(plan) "
                    "/\\ plan' = \"paid\" /\\ trial' = trial"
                ),
                "Migrate == Assume_MigrateNoTrial /\\ plan' = plan /\\ trial' = trial",
                "Done == UNCHANGED <<plan, trial>>",
                "Next == StartTrial \\/ Upgrade \\/ Migrate \\/ Done",
                'NoPaidTrial == ~(plan = "paid" /\\ trial)',
                "====",
            ]
        ),
        encoding="utf-8",
    )
    (case / "Sub.cfg").write_text("INIT Init\nNEXT Next\nINVARIANT NoPaidTrial\n", encoding="utf-8")
    out = tmp_path / "out"
    r = run(str(case / "Sub.tla"), "--engine", "tlc", "--out", str(out))
    assert r.stderr == ""
    assert r.returncode == 0
    assert (out / "chart.mmd").is_file()
    report_text = read(out / "report.md")
    assert "## Rules that hold" in report_text
    assert "## Assumptions" in report_text
    assert "- NoPaidTrial holds only under Assume_NoUpgradeDuringTrial." in report_text
    assert "- Every holding rule still holds without Assume_MigrateNoTrial." in report_text
    assert "- Every holding rule still holds without Assume_OnlyFree." in report_text


@pytest.mark.skipif(not os.environ.get("TLA2TOOLS"), reason="set TLA2TOOLS to run TLC")
def test_assume_combined_interaction_with_real_tlc(tmp_path: Path) -> None:
    case = tmp_path / "pair"
    case.mkdir()
    (case / "Pair.tla").write_text(
        "\n".join(
            [
                "---- MODULE Pair ----",
                "VARIABLES a, b",
                "Assume_A == FALSE",
                "Assume_B == FALSE",
                "Init == a = FALSE /\\ b = FALSE",
                "StepA == Assume_A /\\ a' = TRUE /\\ b' = b",
                "StepB == Assume_B /\\ b' = TRUE /\\ a' = a",
                "Done == UNCHANGED <<a, b>>",
                "Next == StepA \\/ StepB \\/ Done",
                "NoBad == ~(a /\\ b)",
                "====",
            ]
        ),
        encoding="utf-8",
    )
    (case / "Pair.cfg").write_text("INIT Init\nNEXT Next\nINVARIANT NoBad\n", encoding="utf-8")
    out = tmp_path / "out"
    r = run(str(case / "Pair.tla"), "--engine", "tlc", "--out", str(out))
    assert r.stderr == ""
    assert r.returncode == 0
    report_text = read(out / "report.md")
    assert "- Every holding rule still holds without Assume_A." in report_text
    assert "- Every holding rule still holds without Assume_B." in report_text
    assert "- NoBad holds only under Assume_A and Assume_B together." in report_text


def test_report_is_read_before_dest_is_published(tmp_path: Path) -> None:
    case = CORPUS / "Counter"
    out = tmp_path / "out"
    code = (
        "import os, sys\n"
        "import statechart\n"
        "orig_rename = statechart._rename\n"
        "def rename_and_drop_report(src, dst):\n"
        "    orig_rename(src, dst)\n"
        "    os.unlink(os.path.join(dst, 'report.md'))\n"
        "statechart._rename = rename_and_drop_report\n"
        "sys.exit(statechart.main(sys.argv[1:]))\n"
    )
    r = subprocess.run(
        [sys.executable, "-c", code, str(case / "Counter.tla"), "--out", str(out)],
        cwd=COMMAND.parent,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, **replay(case)},
        check=False,
    )
    assert r.stderr == ""
    assert r.returncode == expected_exit(case)
    assert r.stdout == f"{read(case / 'report.md')}\nWrote {out}\n"
    assert not (out / "report.md").exists()


def _run_clean_env(
    *args: str, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    clean = {k: v for k, v in os.environ.items() if k not in ("TLA2TOOLS", "JAVA", "EVERYSTATE")}
    if env:
        clean.update(env)
    return subprocess.run(
        [sys.executable, str(COMMAND), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=clean,
        check=False,
    )


def _tlc_break_steps_out(
    inv: str,
    states: list[tuple[str, list[tuple[str, str]]]],
    distinct: int = 2,
) -> str:
    msgs = [
        _tlc_msg(2262, 0, "TLC2 Version 2.19 of 08 August 2024"),
        _tlc_msg(2185, 0, "Starting..."),
        _tlc_msg(2190, 0, "Finished computing initial states: 1 distinct state generated."),
        _tlc_msg(2110, 1, f"Invariant {inv} is violated."),
        _tlc_msg(2121, 1, "The behavior up to this point is:"),
    ]
    for idx, (action, vals) in enumerate(states, 1):
        header = f"{idx}: <Initial predicate>" if idx == 1 else f"{idx}: <{action} line 1, col 1>"
        body = "\n".join(f"/\\ {k} = {v}" for k, v in vals)
        msgs.append(_tlc_msg(2217, 4, f"{header}\n{body}"))
    msgs.extend(
        [
            _tlc_msg(
                2199,
                0,
                f"{distinct} states generated, {distinct} distinct states found, 0 states left on queue.",
            ),
            _tlc_msg(2186, 0, "Finished in 10ms"),
        ]
    )
    return "\n".join(msgs)


@pytest.mark.parametrize(
    ("bad_args", "expected_msg"),
    [
        (["--chart-budget", "0"], "--chart-budget"),
        (["--chart-budget", "abc"], "--chart-budget"),
        (["--max-chart-states", "0"], "--max-chart-states"),
        (["--engine", "bogus"], "--engine"),
        (["--witness", "123bad"], "--witness"),
        (["--witness", "WF_Step"], "--witness"),
    ],
)
def test_cli_option_validation(bad_args: list[str], expected_msg: str, tmp_path: Path) -> None:
    case = CORPUS / "Counter"
    out = tmp_path / "out"
    r = _run_clean_env(str(case / "Counter.tla"), "--out", str(out), *bad_args, env=replay(case))
    assert r.returncode == 2
    assert expected_msg in r.stderr
    assert not out.exists()


def _make_fake_everystate(script: Path, *, works: bool, marker: Path | None = None) -> None:
    marker_code = (
        f"    from pathlib import Path\n"
        f"    Path({str(marker)!r}).write_text('used\\n', encoding='utf-8')\n"
        if marker is not None
        else ""
    )
    code = (
        f"#!/usr/bin/env python3\n"
        f"import os, sys\n"
        f"if sys.argv[1:] == ['java', '-version']:\n"
        f"    sys.exit({0 if works else 1})\n"
        f"if len(sys.argv) >= 2 and sys.argv[1] == 'java':\n"
        f"{marker_code}"
        f"    os.execv({str(FIXTURES / 'java')!r}, [{str(FIXTURES / 'java')!r}, *sys.argv[2:]])\n"
        f"sys.exit(2)\n"
    )
    script.write_text(code, encoding="utf-8")
    script.chmod(0o755)


def test_engine_selection_with_fake_everystate(tmp_path: Path) -> None:
    case = CORPUS / "Counter"
    explicit_marker = tmp_path / "explicit.used"
    auto_marker = tmp_path / "auto.used"
    prefer_marker = tmp_path / "prefer.used"
    path_marker = tmp_path / "path.used"
    tlc_marker = tmp_path / "tlc.used"

    good_explicit = tmp_path / "good-explicit"
    good_auto = tmp_path / "good-auto"
    good_prefer = tmp_path / "good-prefer"
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    path_es = bin_dir / "everystate"
    good_tlc = tmp_path / "good-tlc"
    bad_es = tmp_path / "bad-everystate"

    _make_fake_everystate(good_explicit, works=True, marker=explicit_marker)
    _make_fake_everystate(good_auto, works=True, marker=auto_marker)
    _make_fake_everystate(good_prefer, works=True, marker=prefer_marker)
    _make_fake_everystate(path_es, works=True, marker=path_marker)
    _make_fake_everystate(good_tlc, works=True, marker=tlc_marker)
    _make_fake_everystate(bad_es, works=False)

    # 1. Explicit --engine everystate uses EVERYSTATE when TLA2TOOLS is absent.
    out_explicit = tmp_path / "out-explicit"
    r_explicit = _run_clean_env(
        str(case / "Counter.tla"),
        "--engine",
        "everystate",
        "--out",
        str(out_explicit),
        env={"EVERYSTATE": str(good_explicit), "STATECHART_REPLAY": str(case)},
    )
    assert r_explicit.stderr == ""
    assert r_explicit.returncode == 0
    assert explicit_marker.exists()
    assert read(out_explicit / "chart.mmd") == read(case / "chart.mmd")
    assert "everystate reached 4 states" in read(out_explicit / "report.md")

    # 2. --engine auto uses EVERYSTATE when TLA2TOOLS is unset.
    out_auto = tmp_path / "out-auto"
    r_auto = _run_clean_env(
        str(case / "Counter.tla"),
        "--engine",
        "auto",
        "--out",
        str(out_auto),
        env={"EVERYSTATE": str(good_auto), "STATECHART_REPLAY": str(case)},
    )
    assert r_auto.stderr == ""
    assert r_auto.returncode == 0
    assert auto_marker.exists()
    assert read(out_auto / "report.md") == as_everystate(read(case / "report.md"))

    # 3. --engine auto prefers working EVERYSTATE over TLA2TOOLS when both are set.
    out_prefer = tmp_path / "out-prefer"
    r_prefer = _run_clean_env(
        str(case / "Counter.tla"),
        "--engine",
        "auto",
        "--out",
        str(out_prefer),
        env={
            "JAVA": str(tmp_path / "no-java"),
            "TLA2TOOLS": "replay",
            "EVERYSTATE": str(good_prefer),
            "STATECHART_REPLAY": str(case),
        },
    )
    assert r_prefer.stderr == ""
    assert r_prefer.returncode == 0
    assert prefer_marker.exists()

    # 4. --engine auto prefers working everystate on PATH over TLA2TOOLS when EVERYSTATE is unset.
    out_path = tmp_path / "out-path"
    r_path = _run_clean_env(
        str(case / "Counter.tla"),
        "--engine",
        "auto",
        "--out",
        str(out_path),
        env={
            "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
            "JAVA": str(tmp_path / "no-java"),
            "TLA2TOOLS": "replay",
            "STATECHART_REPLAY": str(case),
        },
    )
    assert r_path.stderr == ""
    assert r_path.returncode == 0
    assert path_marker.exists()

    # 5. --engine auto falls back to TLA2TOOLS when EVERYSTATE fails `java -version`.
    out_fallback = tmp_path / "out-fallback"
    r_fallback = _run_clean_env(
        str(case / "Counter.tla"),
        "--engine",
        "auto",
        "--out",
        str(out_fallback),
        env={**replay(case), "EVERYSTATE": str(bad_es)},
    )
    assert r_fallback.stderr == ""
    assert r_fallback.returncode == 0

    # 6. --engine tlc uses TLA2TOOLS even when a working EVERYSTATE is set.
    out_tlc = tmp_path / "out-tlc"
    r_tlc = _run_clean_env(
        str(case / "Counter.tla"),
        "--engine",
        "tlc",
        "--out",
        str(out_tlc),
        env={**replay(case), "EVERYSTATE": str(good_tlc)},
    )
    assert r_tlc.stderr == ""
    assert r_tlc.returncode == 0
    assert not tlc_marker.exists()
    assert read(out_tlc / "report.md") == read(case / "report.md")

    # 7. --engine everystate fails cleanly when binary does not support `java -version`.
    out_fail = tmp_path / "out-fail"
    r_fail = _run_clean_env(
        str(case / "Counter.tla"),
        "--engine",
        "everystate",
        "--out",
        str(out_fail),
        env={"EVERYSTATE": str(bad_es), "STATECHART_REPLAY": str(case)},
    )
    assert r_fail.returncode == 2
    assert "Cannot find a native everystate binary" in r_fail.stderr


def test_report_names_everystate_when_it_checks(tmp_path: Path) -> None:
    case = CORPUS / "CounterLoop"
    everystate = tmp_path / "everystate"
    _make_fake_everystate(everystate, works=True)
    out = tmp_path / "out"
    r = _run_clean_env(
        str(case / "CounterLoop.tla"),
        "--engine",
        "everystate",
        "--out",
        str(out),
        env={"EVERYSTATE": str(everystate), "STATECHART_REPLAY": str(case)},
    )
    assert r.stderr == ""
    assert r.returncode == expected_exit(case)
    report = read(out / "report.md")
    assert "everystate's counterexample is in tlc-ReachesThree.out." in report
    assert report == as_everystate(read(case / "report.md"))


@pytest.mark.parametrize(
    ("name", "exact"),
    [
        ("Counter", True),
        ("CounterAction", True),
        ("CounterDeadlock", True),
        ("CounterInitPast", True),
        ("DieHard", True),
        ("LoginParallel", False),
        ("MediaPlayer", True),
        ("MediaPlayerProps", True),
        ("TwoPhase", False),
    ],
)
def test_stream_project_dot_parity_on_corpus_cases(name: str, exact: bool, tmp_path: Path) -> None:
    case = CORPUS / name
    out = tmp_path / "out"
    r = _run_clean_env(
        str(case / f"{name}.tla"),
        *view_args(case),
        "--max-chart-states",
        "500",
        "--out",
        str(out),
        env=replay(case),
    )
    assert r.stderr == ""
    assert r.returncode == expected_exit(case)
    got_report = read(out / "report.md")
    exp_report = read(case / "report.md")
    if exact:
        assert got_report == exp_report
        if (case / "chart.mmd").exists():
            assert read(out / "chart.mmd") == read(case / "chart.mmd")
    else:
        # Tied shortest paths may differ (TLC's counterexample vs raw-BFS alphabetical order),
        # while summary counts, region notes, shortest path length, and holding rules match.
        got_head, _, got_tail = got_report.partition("\n## ")
        exp_head, _, exp_tail = exp_report.partition("\n## ")
        assert got_head == exp_head
        assert got_tail.splitlines()[0:2] == exp_tail.splitlines()[0:2]
        assert got_tail.splitlines()[-2:] == exp_tail.splitlines()[-2:]
        assert (out / "chart.mmd").is_file()


def test_stream_project_dot_large_synthetic_graph_and_overflow(tmp_path: Path) -> None:
    case = tmp_path / "large"
    case.mkdir()
    (case / "Large.tla").write_text("---- MODULE Large ----\n====\n", encoding="utf-8")
    (case / "Large.cfg").write_text(
        "INIT Init\nNEXT Next\nINVARIANT Safe\nCHECK_DEADLOCK FALSE\n", encoding="utf-8"
    )
    (case / "view.py").write_text(
        "def state(v):\n    return f'Stage {v[\"phase\"]} is active'\n",
        encoding="utf-8",
    )
    (case / "sany.out").write_text(_sany_xml("Large", ["phase", "n"], []), encoding="utf-8")
    (case / "verdict-1.out").write_text(_tlc_hold_out(1200), encoding="utf-8")
    (case / "ChartRun.out").write_text(_tlc_hold_out(1200), encoding="utf-8")

    phases = ["alpha", "beta", "gamma", "delta"]
    per_phase = 300
    dot_lines = ["strict digraph DiskGraph {", "subgraph cluster_graph {"]
    for p_idx, phase in enumerate(phases):
        for n in range(per_phase):
            nid = p_idx * per_phase + n + 1
            start_attr = ",style = filled" if p_idx == 0 and n == 0 else ""
            dot_lines.append(
                f'{nid} [label="/\\\\ phase = \\"{phase}\\"\\n/\\\\ n = {n}"{start_attr}]'
            )
    for p_idx in range(len(phases)):
        base = p_idx * per_phase + 1
        for n in range(per_phase - 1):
            dot_lines.append(f'{base + n} -> {base + n + 1} [label="Tick"]')
        if p_idx + 1 < len(phases):
            next_base = (p_idx + 1) * per_phase + 1
            dot_lines.append(f'{base} -> {next_base} [label="Advance"]')
    dot_lines.extend(["}", "}"])
    (case / "graph.dot").write_text("\n".join(dot_lines) + "\n", encoding="utf-8")

    out_ok = tmp_path / "out-ok"
    r_ok = _run_clean_env(
        str(case / "Large.tla"),
        "--view",
        str(case / "view.py"),
        "--chart-budget",
        "2000",
        "--max-chart-states",
        "10",
        "--out",
        str(out_ok),
        env=replay(case),
    )
    assert r_ok.stderr == ""
    assert r_ok.returncode == 0
    assert (out_ok / "chart.mmd").is_file()
    report_ok = read(out_ok / "report.md")
    assert "TLC reached 1200 states" in report_ok
    assert "The chart draws 4 states and 3 arrows." in report_ok
    assert "The chart does not draw 1196 steps that stay in one chart state." in report_ok

    out_over = tmp_path / "out-over"
    r_over = _run_clean_env(
        str(case / "Large.tla"),
        "--view",
        str(case / "view.py"),
        "--chart-budget",
        "2000",
        "--max-chart-states",
        "2",
        "--out",
        str(out_over),
        env=replay(case),
    )
    assert r_over.stderr == ""
    assert r_over.returncode == 0
    assert not (out_over / "chart.mmd").exists()
    report_over = read(out_over / "report.md")
    assert "TLC reached 1,200 states" in report_over
    assert "the view produced more than the projected chart limit of 2 states" in report_over


def test_witness_over_budget_modes_offline(tmp_path: Path) -> None:
    def make_base(folder: Path) -> None:
        folder.mkdir()
        (folder / "Flow.tla").write_text("---- MODULE Flow ----\n====\n", encoding="utf-8")
        (folder / "Flow.cfg").write_text(
            "INIT Init\nNEXT Next\nINVARIANT Safe\nCHECK_DEADLOCK FALSE\n", encoding="utf-8"
        )
        (folder / "sany.out").write_text(
            _sany_xml("Flow", ["s"], [("Done", 0, None), ("BadOp", 1, 0)]), encoding="utf-8"
        )

    # 1. Over-budget clean spec with reachable witness + view returning None on step()
    clean_case = tmp_path / "clean"
    make_base(clean_case)
    (clean_case / "view.py").write_text(
        "def state(v):\n    return f'Flow is at {v[\"s\"]}'\ndef step(a, f, t):\n    return None\n",
        encoding="utf-8",
    )
    (clean_case / "verdict-1.out").write_text(_tlc_hold_out(600), encoding="utf-8")
    (clean_case / "ChartWitness.out").write_text(
        _tlc_break_steps_out(
            "ChartWitness", [("Init", [("s", '"init"')]), ("Finish", [("s", '"done"')])], 2
        ),
        encoding="utf-8",
    )
    (clean_case / "ChartWitness.exit").write_text("12", encoding="utf-8")
    out_clean = tmp_path / "out-clean"
    r_clean = _run_clean_env(
        str(clean_case / "Flow.tla"),
        "--view",
        str(clean_case / "view.py"),
        "--witness",
        "Done",
        "--out",
        str(out_clean),
        env=replay(clean_case),
    )
    assert r_clean.stderr == ""
    assert r_clean.returncode == 0
    assert (out_clean / "chart.mmd").is_file()
    report_clean = read(out_clean / "report.md")
    assert "the chart draws only the witness for Done:" in report_clean
    assert "## Witness: Done" in report_clean
    assert "The shortest witness has 1 step:" in report_clean
    # Every rule holds in every state, so a state with no mark holds them all.
    assert "no mark" not in report_clean
    assert "no mark" not in read(out_clean / "chart.mmd")

    # 2. Over-budget with broken invariant + reachable witness
    bug_case = tmp_path / "bug"
    make_base(bug_case)
    (bug_case / "verdict-1.out").write_text(
        _tlc_break_steps_out(
            "Safe", [("Init", [("s", '"init"')]), ("Fail", [("s", '"bad"')])], 600
        ),
        encoding="utf-8",
    )
    (bug_case / "verdict-1.exit").write_text("12", encoding="utf-8")
    (bug_case / "verdict-2.out").write_text(_tlc_hold_out(600), encoding="utf-8")
    (bug_case / "ChartWitness.out").write_text(
        _tlc_break_steps_out(
            "ChartWitness", [("Init", [("s", '"init"')]), ("Finish", [("s", '"done"')])], 2
        ),
        encoding="utf-8",
    )
    (bug_case / "ChartWitness.exit").write_text("12", encoding="utf-8")
    out_bug = tmp_path / "out-bug"
    r_bug = _run_clean_env(
        str(bug_case / "Flow.tla"),
        "--witness",
        "Done",
        "--out",
        str(out_bug),
        env=replay(bug_case),
    )
    assert r_bug.stderr == ""
    assert r_bug.returncode == 1
    assert (out_bug / "chart.mmd").is_file()
    report_bug = read(out_bug / "report.md")
    assert "the chart draws the bug paths and the witness for Done:" in report_bug
    assert "## Safe breaks" in report_bug
    assert "## Witness: Done" in report_bug
    assert UNSEEN_REPORT in report_bug

    # 3. Unreachable witness
    unreach_case = tmp_path / "unreach"
    make_base(unreach_case)
    (unreach_case / "verdict-1.out").write_text(_tlc_hold_out(600), encoding="utf-8")
    (unreach_case / "ChartWitness.out").write_text(_tlc_hold_out(600), encoding="utf-8")
    out_unreach = tmp_path / "out-unreach"
    r_unreach = _run_clean_env(
        str(unreach_case / "Flow.tla"),
        "--witness",
        "Done",
        "--out",
        str(out_unreach),
        env=replay(unreach_case),
    )
    assert r_unreach.returncode == 0
    assert not (out_unreach / "chart.mmd").exists()
    assert "No reachable state satisfies Done." in read(out_unreach / "report.md")

    # 4. Witness hits RERUN_STATES bound
    cut_case = tmp_path / "cut"
    make_base(cut_case)
    (cut_case / "verdict-1.out").write_text(_tlc_hold_out(600), encoding="utf-8")
    (cut_case / "ChartWitness.out").write_text(_tlc_hold_out(100_000), encoding="utf-8")
    out_cut = tmp_path / "out-cut"
    r_cut = _run_clean_env(
        str(cut_case / "Flow.tla"),
        "--witness",
        "Done",
        "--out",
        str(out_cut),
        env=replay(cut_case),
    )
    assert r_cut.returncode == 0
    assert "TLC reached the 100,000-state bound before reaching Done." in read(
        out_cut / "report.md"
    )

    # 5. Missing or non-zero-arity witness operator fails before running TLC
    for pred in ("MissingPred", "BadOp"):
        log_err = tmp_path / f"runs-{pred}.log"
        r_err = _run_clean_env(
            str(clean_case / "Flow.tla"),
            "--witness",
            pred,
            "--out",
            str(tmp_path / f"out-{pred}"),
            env=replay(clean_case, log_err),
        )
        assert r_err.returncode == 2
        assert "zero-arity operator" in r_err.stderr
        assert not log_err.exists()


UNSEEN_REPORT = (
    "The marks show only where the drawn states break a rule, so a state with no mark can "
    "still break Safe."
)
CAPPED_REPORT = (
    "A chart state can stand for states that the chart does not draw, so a mark says at most "
    "that a rule breaks in some cases."
)


def _paths_case(
    folder: Path, variables: list[str], trace: list[tuple[str, list[tuple[str, str]]]]
) -> None:
    """A model above the chart budget whose rule Safe breaks at the end of `trace`."""
    folder.mkdir()
    (folder / "Flow.tla").write_text("---- MODULE Flow ----\n====\n", encoding="utf-8")
    (folder / "Flow.cfg").write_text(
        "INIT Init\nNEXT Next\nINVARIANT Safe\nCHECK_DEADLOCK FALSE\n", encoding="utf-8"
    )
    (folder / "sany.out").write_text(_sany_xml("Flow", variables, []), encoding="utf-8")
    (folder / "verdict-1.out").write_text(_tlc_break_steps_out("Safe", trace, 600), "utf-8")
    (folder / "verdict-1.exit").write_text("12", encoding="utf-8")
    (folder / "verdict-2.out").write_text(_tlc_hold_out(600), encoding="utf-8")


def test_a_paths_chart_never_claims_that_every_state_behind_a_merged_state_breaks(
    tmp_path: Path,
) -> None:
    case = tmp_path / "flow"
    _paths_case(case, ["s"], [("Init", [("s", '"init"')]), ("Fail", [("s", '"bad"')])])
    (case / "view.py").write_text(
        "def state(v):\n"
        "    return 'The flow starts' if v['s'] == 'init' else 'The flow has ended'\n",
        encoding="utf-8",
    )
    out = tmp_path / "out"
    r = _run_clean_env(
        str(case / "Flow.tla"), "--view", str(case / "view.py"), "--out", str(out), env=replay(case)
    )
    assert r.stderr == ""
    assert r.returncode == 1
    # "The flow has ended" stands for every state that ends the flow, and the chart draws one.
    assert read(out / "chart.mmd") == "\n".join(
        [
            "stateDiagram-v2",
            "  s0: The flow starts",
            "  s1: The flow has ended",
            "  [*] --> s0",
            "  s0 --> s1: Fail",
            "  classDef mayBreak stroke:#e8730c,stroke-width:2.5px,color:#b85a06",
            "  classDef bugPath stroke:#1680f3,stroke-width:3px",
            "  class s0 bugPath",
            "  class s1 mayBreak",
            "  class s1 bugPath",
            "",
        ]
    )
    report = read(out / "report.md").splitlines()
    assert report[2:5] == [
        "TLC reached more states than the chart budget of 500, so the chart draws only the bug "
        "paths: 2 states and 1 arrows.",
        UNSEEN_REPORT,
        CAPPED_REPORT,
    ]
    assert report[5:9] == [
        "",
        "## Chart key",
        "- Orange text: Safe breaks in some of the states that \u201cThe flow has ended\u201d stands for.",
        "- Blue border: On the shortest path to a rule that breaks.",
    ]

    # Without state(), each chart state is one model state, so the end of the path breaks Safe.
    plain = tmp_path / "plain"
    r = _run_clean_env(str(case / "Flow.tla"), "--out", str(plain), env=replay(case))
    assert r.returncode == 1
    chart = read(plain / "chart.mmd")
    assert "  class s1 breaks\n" in chart
    report = read(plain / "report.md")
    assert '- Red text: "bad" breaks Safe.\n' in report
    assert UNSEEN_REPORT in report
    assert CAPPED_REPORT not in report


def test_a_paths_chart_shows_no_region_state_clean(tmp_path: Path) -> None:
    case = tmp_path / "regions"
    _paths_case(
        case,
        ["power", "job"],
        [
            ("Init", [("power", '"off"'), ("job", '"idle"')]),
            ("TurnOn", [("power", '"on"'), ("job", '"idle"')]),
        ],
    )
    (case / "view.py").write_text(
        "def state(v):\n"
        "    return {'Power': f\"The power is {v['power']}\", 'Job': f\"The job is {v['job']}\"}\n",
        encoding="utf-8",
    )
    out = tmp_path / "out"
    r = _run_clean_env(
        str(case / "Flow.tla"), "--view", str(case / "view.py"), "--out", str(out), env=replay(case)
    )
    assert r.stderr == ""
    assert r.returncode == 1
    chart = read(out / "chart.mmd")
    states = dict(line.strip().split(": ", 1) for line in chart.splitlines() if ": The " in line)
    marked = {
        states[sid]: cls
        for sid, cls in (line.split()[1:] for line in chart.splitlines() if " class s" in line)
        if cls in ("breaks", "mayBreak")
    }
    # A drawn state where the power is off and Safe holds does not show that every state where
    # the job is idle and the power is off holds Safe: the chart did not draw them all.
    assert marked == {"The power is on": "mayBreak", "The job is idle": "mayBreak"}
    assert UNSEEN_REPORT in read(out / "report.md")
    assert (
        "In each region, a state can have a mark even if no rule breaks in some of its combinations "
        "with the other regions."
    ) in read(out / "report.md")


@pytest.mark.parametrize("streamed", [[], ["--chart-budget", "501"]])
def test_a_stopped_drawing_run_never_claims_that_every_state_behind_a_merged_state_breaks(
    streamed: list[str], tmp_path: Path
) -> None:
    case = tmp_path / "TypeGuard"
    shutil.copytree(CORPUS / "TypeGuard", case)
    (case / "view.py").write_text(
        "def state(v):\n"
        "    return 'The count is past one' if v['x'] >= 2 else f\"The count is {v['x']}\"\n",
        encoding="utf-8",
    )
    out = tmp_path / "out"
    r = run(
        str(case / "TypeGuard.tla"),
        *view_args(case),
        *streamed,
        "--out",
        str(out),
        env=replay(case),
    )
    assert r.stderr == ""
    assert r.returncode == 1
    chart = read(out / "chart.mmd")
    assert "  class s2 mayBreak\n" in chart
    assert "breaks" not in chart
    report = read(out / "report.md")
    assert (
        "- Orange text: TypeOK breaks in some of the states that \u201cThe count is past one\u201d stands for.\n"
        in report
    )
    assert (
        "TLC stopped the drawing run with exit 76, so the chart draws only the states that it "
        "reached before it stopped.\nThe marks show only where the drawn states break a rule, so "
        f"a state with no mark can still break TypeOK.\n{CAPPED_REPORT}\n"
    ) in report


@pytest.mark.parametrize("streamed", [[], ["--chart-budget", "501"]])
def test_under_constraints_a_merging_view_names_the_rules_that_break_in_undrawn_states(
    streamed: list[str], tmp_path: Path
) -> None:
    case = tmp_path / "CounterView"
    shutil.copytree(CORPUS / "CounterView", case)
    # TLC also reports x = 7, a state past the constraints that breaks NotOdd and ends no path,
    # so the chart does not draw it, although "odd" stands for it.
    run_out = case / "ChartRun.out"
    recorded = run_out.read_text(encoding="utf-8")
    last = '<<"chart", <<5>>, {"NotFive", "NotOdd"}>>\n'
    run_out.write_text(recorded.replace(last, f'{last}<<"chart", <<7>>, {{"NotOdd"}}>>\n'), "utf-8")
    out = tmp_path / "out"
    r = run(
        str(case / "CounterView.tla"),
        *view_args(case),
        *streamed,
        "--out",
        str(out),
        env=replay(case),
    )
    assert r.stderr == ""
    assert r.returncode == 1
    report = read(out / "report.md")
    assert (
        "The marks show only where the drawn states break a rule, so a state with no mark can "
        "still break NotOdd.\n"
    ) in report
    assert CAPPED_REPORT in report

    # Without state(), x = 7 would be a chart state of its own, so the marks stay complete.
    plain = tmp_path / "plain"
    r = run(str(case / "CounterView.tla"), *streamed, "--out", str(plain), env=replay(case))
    assert r.returncode == 1
    assert "no mark" not in read(plain / "chart.mmd") + read(plain / "report.md")
    assert "in some cases" not in read(plain / "report.md")


def test_a_streamed_chart_under_constraints_with_a_merging_view_gets_the_same_marks(
    tmp_path: Path,
) -> None:
    # The streamed report orders tied bug paths differently, so compare its head only.
    case = CORPUS / "CounterView"
    out = tmp_path / "out"
    r = run(
        str(case / "CounterView.tla"),
        *view_args(case),
        "--chart-budget",
        "501",
        "--out",
        str(out),
        env=replay(case),
    )
    assert r.stderr == ""
    assert r.returncode == 1
    assert read(out / "chart.mmd") == read(case / "chart.mmd")
    head = read(case / "report.md").split("\n## ")[0]
    assert read(out / "report.md").split("\n## ")[0] == head


def test_a_colon_in_a_label_is_written_as_an_entity(tmp_path: Path) -> None:
    # Mermaid 10.9.3, which the code-walkthrough template loads, and Mermaid 11 both fail to
    # parse a colon in a state's text or an arrow's label (issue #8).
    case = tmp_path / "flow"
    _paths_case(case, ["s"], [("Init", [("s", '"init"')]), ("Fail", [("s", '"bad"')])])
    (case / "view.py").write_text(
        "def state(v):\n"
        "    return ['Phase: one', 'Before: old code'] if v['s'] == 'init' else 'After:new code'\n"
        "def step(action, from_, to):\n"
        "    return 'deploy: step'\n"
        "def group(v):\n"
        "    return 'Deploy: before' if v['s'] == 'init' else 'Deploy: after'\n"
        "colors = {'Deploy: before': 'blue', 'Deploy: after': 'orange'}\n",
        encoding="utf-8",
    )
    out = tmp_path / "out"
    r = _run_clean_env(
        str(case / "Flow.tla"), "--view", str(case / "view.py"), "--out", str(out), env=replay(case)
    )
    assert r.stderr == ""
    assert r.returncode == 1
    lines = read(out / "chart.mmd").splitlines()
    for line in [
        '  state "Phase#58; one" as s0 {',
        "    s1: Before#58; old code",
        "  s2: After#58;new code",
        "  s1 --> s2: deploy#58; step",
    ]:
        assert line in lines
    # Past the separator after the state's id or the arrow, no label keeps a raw colon.
    labels = [line.split(": ", 1)[1] for line in lines if ": " in line and "classDef" not in line]
    assert labels
    assert not [label for label in labels if ":" in label]
    # The report's key is Markdown, so a group's name keeps its colon there.
    assert "- Blue fill: Deploy: before\n" in read(out / "report.md")


@pytest.mark.skipif(
    not (os.environ.get("TLA2TOOLS") or os.environ.get("EVERYSTATE")),
    reason="set TLA2TOOLS or EVERYSTATE to run live check",
)
def test_over_budget_model_and_witness_live(tmp_path: Path) -> None:
    case = tmp_path / "grid"
    case.mkdir()
    (case / "Grid.tla").write_text(
        "\n".join(
            [
                "---- MODULE Grid ----",
                "EXTENDS Naturals",
                "VARIABLES x, y",
                "Init == x = 0 /\\ y = 0",
                "StepY == y < 249 /\\ y' = y + 1 /\\ x' = x",
                "StepX == y = 0 /\\ x < 3 /\\ x' = x + 1 /\\ y' = y",
                "Done == y = 249 /\\ UNCHANGED <<x, y>>",
                "Next == StepY \\/ StepX \\/ Done",
                "ValidRange == x \\in 0..3 /\\ y \\in 0..249",
                "Goal == x = 3 /\\ y = 1",
                "====",
            ]
        ),
        encoding="utf-8",
    )
    (case / "Grid.cfg").write_text("INIT Init\nNEXT Next\nINVARIANT ValidRange\n", encoding="utf-8")
    (case / "view.py").write_text(
        "def state(v):\n"
        "    return f'Row {v[\"x\"]} is active'\n"
        "def step(a, f, t):\n"
        "    return f'the marker moves to row {t[\"x\"]}'\n",
        encoding="utf-8",
    )

    out_witness = tmp_path / "out-witness"
    r_witness = run(
        str(case / "Grid.tla"),
        "--witness",
        "Goal",
        "--out",
        str(out_witness),
    )
    assert r_witness.stderr == ""
    assert r_witness.returncode == 0
    assert (out_witness / "chart.mmd").is_file()
    report_w = read(out_witness / "report.md")
    assert "the chart draws only the witness for Goal:" in report_w
    assert "## Witness: Goal" in report_w

    out_proj = tmp_path / "out-proj"
    r_proj = run(
        str(case / "Grid.tla"),
        "--view",
        str(case / "view.py"),
        "--chart-budget",
        "5000",
        "--max-chart-states",
        "20",
        "--out",
        str(out_proj),
    )
    assert r_proj.stderr == ""
    assert r_proj.returncode == 0
    assert (out_proj / "chart.mmd").is_file()
    report_p = read(out_proj / "report.md")
    assert "TLC reached 1000 states" in report_p or "everystate reached 1000 states" in report_p
    assert "The chart draws 4 states and 3 arrows." in report_p


@pytest.mark.skipif(
    not os.environ.get("EVERYSTATE"),
    reason="set EVERYSTATE to run live everystate check",
)
@pytest.mark.parametrize("name", ["Counter", "CounterDeadlock", "DieHard"])
def test_everystate_live_corpus_cases(name: str, tmp_path: Path) -> None:
    case = CORPUS / name
    out = tmp_path / "out"
    r = run(
        str(case / f"{name}.tla"),
        *view_args(case),
        "--engine",
        "everystate",
        "--out",
        str(out),
    )
    assert r.stderr == ""
    assert r.returncode == expected_exit(case)
    assert read(out / "report.md") == as_everystate(read(case / "report.md"))
    if (case / "chart.mmd").exists():
        assert read(out / "chart.mmd") == read(case / "chart.mmd")


@pytest.mark.skipif(
    not os.environ.get("EVERYSTATE"),
    reason="set EVERYSTATE to run live everystate check",
)
def test_everystate_live_assume(tmp_path: Path) -> None:
    case = tmp_path / "sub_es"
    case.mkdir()
    (case / "Sub.tla").write_text(
        "\n".join(
            [
                "---- MODULE Sub ----",
                "VARIABLES plan, trial",
                "Assume_NoUpgradeDuringTrial == ~trial",
                "Assume_MigrateNoTrial == ~trial",
                'Assume_OnlyFree(p) == p = "free"',
                'Init == plan = "free" /\\ trial = FALSE',
                "StartTrial == plan = \"free\" /\\ ~trial /\\ trial' = TRUE /\\ plan' = plan",
                (
                    "Upgrade == Assume_NoUpgradeDuringTrial /\\ Assume_OnlyFree(plan) "
                    "/\\ plan' = \"paid\" /\\ trial' = trial"
                ),
                "Migrate == Assume_MigrateNoTrial /\\ plan' = plan /\\ trial' = trial",
                "Done == UNCHANGED <<plan, trial>>",
                "Next == StartTrial \\/ Upgrade \\/ Migrate \\/ Done",
                'NoPaidTrial == ~(plan = "paid" /\\ trial)',
                "====",
            ]
        ),
        encoding="utf-8",
    )
    (case / "Sub.cfg").write_text("INIT Init\nNEXT Next\nINVARIANT NoPaidTrial\n", encoding="utf-8")
    out = tmp_path / "out"
    r = run(str(case / "Sub.tla"), "--engine", "everystate", "--out", str(out))
    assert r.stderr == ""
    assert r.returncode == 0
    report_text = read(out / "report.md")
    assert "## Assumptions" in report_text
    assert "- NoPaidTrial holds only under Assume_NoUpgradeDuringTrial." in report_text
    assert "- Every holding rule still holds without Assume_MigrateNoTrial." in report_text
    assert "- Every holding rule still holds without Assume_OnlyFree." in report_text
