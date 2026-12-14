"""Run every check of this example and compare each result with the expected one.

    python3 check.py

Needs spock 0.18 and everystate on PATH. Writes the traces of the hand-written runs to
traces/, and the generated suite to a temporary directory. Exits 1 if any result differs
from the expected one, and 2 if a tool is missing.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import harness

HERE = Path(__file__).resolve().parent
TRACES = HERE / "traces"
SEEDS = 20

failures: list[str] = []


def tool(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=HERE, capture_output=True, text=True, check=False)


def expect(label: str, got: object, want: object) -> None:
    mark = "ok  " if got == want else "FAIL"
    print(f"{mark} {label}: {got}" + ("" if got == want else f" (expected {want})"))
    if got != want:
        failures.append(label)


def spock_trace(spec: str, model: str, path: Path) -> subprocess.CompletedProcess[str]:
    return tool("spock", "trace", "check", spec, "--model", model, str(path), "--json")


def models() -> None:
    print("## Models")
    result = tool("spock", "check", "ticket.spock", "seats.spock", "--no-cache", "--json")
    rows = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
    passed = sum(1 for row in rows if row.get("passed"))
    expect(
        "spock check ticket.spock seats.spock: models graded as expected",
        f"{passed}/{len(rows)}",
        "9/9",
    )
    for cfg, want in [
        ("Ticket", 0),
        ("TicketProgress", 0),
        ("TicketDropMidRebase", 12),
        ("TicketEndOnAnyChange", 12),
    ]:
        expect(
            f"everystate -config {cfg}.cfg Ticket.tla: exit",
            tool("everystate", "-config", f"{cfg}.cfg", "Ticket.tla").returncode,
            want,
        )


def sequences() -> None:
    print("## The two sequences from the issue, on each adapter")
    want = {"old": (14, 20), "fixed": (0, 0)}
    for name, steps in harness.sequences().items():
        for variant in ("old", "fixed"):
            lines = harness.run(steps, variant)
            spock_path = TRACES / f"{name}-{variant}.spock.jsonl"
            tla_path = TRACES / f"{name}-{variant}.tla.jsonl"
            harness.write(spock_path, lines)
            harness.write(tla_path, harness.tla_lines(lines))
            got = (
                spock_trace("ticket.spock", "fixed", spock_path).returncode,
                tool("everystate", "conform", "-trace", str(tla_path), "Ticket.tla").returncode,
            )
            expect(
                f"{name}, {variant} adapter: (spock trace, everystate conform) exits",
                got,
                want[variant],
            )


def generated_suite() -> None:
    print(f"## The old generator, {SEEDS} seeds, on the old adapter")
    covered: set[str] = set()
    leaves: set[str] = set()
    spock_ok = everystate_ok = 0
    with tempfile.TemporaryDirectory() as tmp:
        for seed in range(SEEDS):
            lines = harness.run(harness.atomic_schedule(seed), "old")
            spock_path, tla_path = Path(tmp, f"{seed}.spock.jsonl"), Path(tmp, f"{seed}.tla.jsonl")
            harness.write(spock_path, lines)
            harness.write(tla_path, harness.tla_lines(lines))
            report = json.loads(spock_trace("ticket.spock", "fixed", spock_path).stdout)
            spock_ok += report["outcome"]["kind"] == "matches"
            covered |= set(report["coverage"]["actions"])
            leaves = set(report["coverage"]["leaf_actions"])
            everystate_ok += (
                tool("everystate", "conform", "-trace", str(tla_path), "Ticket.tla").returncode == 0
            )
    expect("traces that spock trace matches", spock_ok, SEEDS)
    expect("traces that everystate conform accepts", everystate_ok, SEEDS)
    expect(
        "actions no trace covers",
        sorted(leaves - covered),
        ["State::poll_base_stale", "State::poll_mid_rebase"],
    )


def witnesses() -> None:
    print("## statechart's witnesses, replayed at the adapter boundary (spock trace exits)")
    data = json.loads((HERE / "witnesses.json").read_text())
    want = {"mid_rebase": (14, 14), "base_stale": (0, 14)}
    with tempfile.TemporaryDirectory() as tmp:
        for name, steps in data.items():
            if name.startswith("_"):
                continue
            at_end = [*steps, harness.POLL]
            every_step = [harness.POLL] + [x for step in steps for x in (step, harness.POLL)]
            got = []
            for schedule in (at_end, every_step):
                path = Path(tmp, f"{name}-{len(got)}.jsonl")
                harness.write(path, harness.run(schedule, "old"))
                got.append(spock_trace("ticket.spock", "fixed", path).returncode)
            expect(
                f"{name}, old adapter: (a poll at the end, a poll after every step)",
                tuple(got),
                want[name],
            )


def drive() -> None:
    print("## spock test: the model picks every step")
    result = tool("spock", "test", "ticket.spock")
    for line in result.stdout.splitlines() + result.stderr.splitlines():
        if line.startswith(("PASS", "FAIL")):
            print(f"     {line}")
    expect("spock test ticket.spock: exit", result.returncode, 0)


def seats() -> None:
    print("## Schedulers on the hand-written scenarios (spock trace exits)")
    want = {
        "compatible_work": {"fixed": 0, "file_level": 14, "refuse_all": 14, "ignore_review": 0},
        "cancelled_and_expired": {"fixed": 0, "file_level": 0, "refuse_all": 0, "ignore_review": 0},
        "fresh_review": {"fixed": 0, "file_level": 14, "refuse_all": 14, "ignore_review": 14},
    }
    for name, variants in want.items():
        got = {}
        for variant in variants:
            path = TRACES / f"seats-{name}-{variant}.jsonl"
            harness.write(path, harness.run_seats(name, variant))
            got[variant] = spock_trace("seats.spock", "scheduler", path).returncode
        expect(name, got, variants)


def main() -> int:
    missing = [name for name in ("spock", "everystate") if shutil.which(name) is None]
    if missing:
        print(f"needs {' and '.join(missing)} on PATH", file=sys.stderr)
        return 2
    print(
        tool("spock", "--version").stdout.strip(),
        "·",
        tool("everystate", "--version").stdout.strip(),
    )
    models()
    sequences()
    generated_suite()
    witnesses()
    drive()
    seats()
    print(f"\n{len(failures)} unexpected result(s)" if failures else "\nevery result as expected")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
