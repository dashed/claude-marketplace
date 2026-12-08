"""Log statechart's lifecycle steps as `spock trace` lines, without changing its code.

Active only when LIFECYCLE_TRACE names a directory. Python imports this module at startup
when its directory is on PYTHONPATH, so it runs in the command, the worker and the janitor.
A profile hook waits for the call of the script's `main`, then wraps the names in the
script's globals that take the steps of notes/statechart/spock/lifecycle.spock. Each run of
the command writes one file, run-PID.jsonl, which its worker and janitor append to.

Each line is the step's action and only what the process can see after it: whether the
folders exist, the exit code, whether the janitor and the worker still run. The command's
phase (`cmd`) is written only at the start and the end, so the order of the steps is for
the model to judge, not the tracer. `spock trace` checks that a behavior matches.
"""

from __future__ import annotations

import builtins
import json
import os
import sys
from types import FrameType
from typing import Any

TRACE = os.environ.get("LIFECYCLE_TRACE")
SCRIPTS = os.sep + os.path.join("statechart", "scripts")
CODES = {0: "CodeVerdict", 1: "CodeVerdict", 2: "CodeExit2", 130: "CodeExit130", 143: "CodeExit130"}


def emit(path: str, action: str | None, state: dict[str, Any]) -> None:
    line: dict[str, Any] = (
        {"state": state} if action is None else {"action": action, "state": state}
    )
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, (json.dumps(line) + "\n").encode())
    finally:
        os.close(fd)


def run_file() -> str | None:
    run = os.environ.get("LIFECYCLE_RUN")
    return os.path.join(TRACE, f"run-{run}.jsonl") if TRACE and run else None


class Command:
    """The command's view of one run. `last` is the action of the last line written."""

    def __init__(self) -> None:
        self.path = os.path.join(str(TRACE), f"run-{os.getpid()}.jsonl")
        os.environ["LIFECYCLE_RUN"] = str(os.getpid())
        self.last: str | None = None
        self.stage = self.tmp = self.source = self.dest = ""
        self.janitor: Any = None
        self.worker: Any = None
        self.stopped: list[Any] = []

    def emit(self, action: str | None, state: dict[str, Any] | None = None) -> None:
        # Ctrl-C only sets a flag that the command reads later; logging the flag on every
        # line lets spock place the hidden press_ctrl_c step where it happened.
        self.last = action or "init"
        emit(self.path, action, {"stopped": bool(self.stopped), **(state or {})})

    def decided(self) -> None:
        """The command acts on TLC's exit code: log `decide` before what it does next."""
        if self.last in ("see_check_end", "see_stop"):
            self.emit("decide")

    def folders(self) -> bool:
        return any(d and os.path.exists(d) for d in (self.stage, self.tmp))

    def out(self) -> str:
        moved = bool(self.dest) and not os.path.exists(self.source) and os.path.isdir(self.dest)
        return "OutWritten" if moved else "OutNone"

    def janitor_state(self) -> str:
        if self.janitor is None:
            return "JanNone"
        return "JanWaiting" if self.janitor.returncode is None else "JanGone"

    def check_state(self) -> str:
        if self.worker is None:
            return "CheckNone"
        code = self.worker.returncode
        if code is None:
            return "CheckRunning"
        if code < 0:
            return "CheckKilled"
        return "CheckOk" if code in (0, 1) else "CheckError"

    def finish(self, code: int) -> None:
        if self.last is None:
            return  # the run stopped before the lifecycle began: not a run of the model
        self.decided()
        state = {
            "cmd": "Exited",
            "folders": self.folders(),
            "janitor": self.janitor_state(),
            "check": self.check_state(),
            "stopped": bool(self.stopped),
        }
        if code in CODES:
            state["code"] = CODES[code]
        self.emit("cleanup", state)


def patch_command(g: dict[str, Any]) -> None:
    t = Command()
    real_os, real_sub = g["os"], g["subprocess"]

    class Subprocess:
        def __getattr__(self, name: str) -> Any:
            return getattr(real_sub, name)

        def Popen(self, args: Any, *a: Any, **k: Any) -> Any:  # noqa: N802
            script = os.path.basename(str(args[1])) if len(args) > 1 else ""
            if script == "janitor.py":
                t.stage, t.tmp = str(args[2]), str(args[3])
                t.emit(None, {"cmd": "StartJanitor", "folders": t.folders()})
                try:
                    t.janitor = real_sub.Popen(args, *a, **k)
                except BaseException:
                    t.emit("start_janitor_fails")
                    raise
                t.emit("start_janitor")
                return t.janitor
            if script == "worker.py":
                try:
                    t.worker = real_sub.Popen(args, *a, **k)
                except BaseException:
                    t.emit("start_check_fails")
                    raise
                t.emit("start_check")
                return t.worker
            return real_sub.Popen(args, *a, **k)

    class Os:
        def __getattr__(self, name: str) -> Any:
            return getattr(real_os, name)

        def mkdir(self, path: Any, *a: Any, **k: Any) -> None:
            try:
                real_os.mkdir(path, *a, **k)
            except BaseException:
                t.emit("make_folders_fails", {"folders": t.folders()})
                raise
            if str(path) == t.tmp:
                t.emit("make_folders", {"folders": t.folders()})

    run, tell, kill, rename, out = (
        g["_run"],
        g["_tell"],
        g["kill_group"],
        g["_rename"],
        g["_print"],
    )

    def _run(flags: Any, options: Any, spec_file: str, stopped: list[Any]) -> int:
        t.stopped = stopped
        try:
            code = run(flags, options, spec_file, stopped)
        except BaseException:
            t.finish(2)  # main turns every exception into exit 2
            raise
        t.finish(code)
        return code

    def _tell(janitor: Any, line: str) -> bool:
        ok = tell(janitor, line)
        if line.startswith("pid "):
            t.emit("tell_janitor" if ok else "tell_janitor_fails")
        elif line == "exited" and t.last == "tell_janitor":
            t.emit("see_check_end", {"stopped": bool(t.stopped)})
        return ok

    def kill_group(pid: int) -> None:
        if t.last == "tell_janitor":
            t.emit("see_stop", {"stopped": bool(t.stopped)})
        kill(pid)

    class Reading:
        def __init__(self, f: Any) -> None:
            self.f = f

        def __enter__(self) -> Reading:
            return self

        def __exit__(self, *exc: Any) -> Any:
            return self.f.__exit__(*exc)

        def read(self, *a: Any) -> Any:
            try:
                data = self.f.read(*a)
            except BaseException:
                t.emit("read_report_fails")
                raise
            t.emit("read_report")
            return data

    def open_(file: Any, *a: Any, **k: Any) -> Any:
        if t.last is None or os.path.basename(str(file)) != "report.md":
            return builtins.open(file, *a, **k)
        t.decided()
        try:
            return Reading(builtins.open(file, *a, **k))
        except BaseException:
            t.emit("read_report_fails")
            raise

    def _rename(source: str, dest: str) -> None:
        t.source, t.dest = source, dest
        t.decided()
        try:
            rename(source, dest)
        except BaseException:
            t.emit("rename_fails", {"out": t.out()})
            raise
        t.emit("rename", {"out": t.out()})

    def _print(data: bytes) -> None:
        out(data)
        t.emit("print_report")

    g.update(
        subprocess=Subprocess(),
        os=Os(),
        _run=_run,
        _tell=_tell,
        kill_group=kill_group,
        open=open_,
        _rename=_rename,
        _print=_print,
    )


def patch_worker(g: dict[str, Any]) -> None:
    kill = g["kill_group"]

    def kill_group(pid: int) -> None:
        path = run_file()
        if path:  # only _watch_command calls it: the command's pipe closed
            emit(path, "worker_sees_command_gone", {"check": "CheckKilled"})
        kill(pid)

    g["kill_group"] = kill_group


JANITOR_MAIN: list[Any] = []


def hook(frame: FrameType, event: str, arg: Any) -> None:
    code = frame.f_code
    if event == "return" and JANITOR_MAIN and code is JANITOR_MAIN[0]:
        path = run_file()
        if path:  # stdin closed: the janitor killed the check and removed the folders
            folders = any(os.path.exists(d) for d in sys.argv[1:])
            emit(path, "janitor_cleans_up", {"janitor": "JanGone", "folders": folders})
        return
    if event != "call" or code.co_name != "main":
        return
    where = os.path.dirname(os.path.abspath(code.co_filename))
    if not where.endswith(SCRIPTS):
        return
    name = os.path.basename(code.co_filename)
    if name == "statechart.py":
        patch_command(frame.f_globals)
        sys.setprofile(None)
    elif name == "worker.py":
        patch_worker(frame.f_globals)
        sys.setprofile(None)
    elif name == "janitor.py":
        JANITOR_MAIN.append(code)


if TRACE:
    sys.setprofile(hook)

if os.environ.get("COVERAGE_PROCESS_START"):  # per-process coverage, for the second oracle
    import coverage

    coverage.process_startup()
