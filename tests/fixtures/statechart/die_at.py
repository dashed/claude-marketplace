"""Run statechart.py and SIGKILL it at a chosen point, as the lifecycle model's paths do.

Usage: die_at.py MODE STATECHART.PY ARGS...

before-worker and after-worker SIGKILL the command just before or after it starts the
worker. janitor-fails makes starting the janitor fail. janitor-dies kills the janitor as
soon as it starts, before the command can tell it the worker's pid. worker-fails makes
starting the worker fail. temp-fails makes creating the temp folder fail, after the stage
folder exists. report-fails makes reading the finished report fail.
"""

import builtins
import errno
import os
import runpy
import signal
import subprocess
import sys

when, script, *args = sys.argv[1:]
real = subprocess.Popen
real_mkdir = os.mkdir
real_open = builtins.open


def failing(code: int) -> OSError:
    return OSError(code, os.strerror(code))


def mkdir(path, *a, **k) -> None:
    # The temp folder is TMPDIR/statechart-TOKEN; the stage folder is .OUT.statechart-TOKEN.
    if when == "temp-fails" and os.path.basename(path).startswith("statechart-"):
        raise failing(errno.EACCES)
    real_mkdir(path, *a, **k)


def open_(file, *a, **k):
    if when == "report-fails" and str(file).endswith(os.path.join("done", "report.md")):
        raise failing(errno.EIO)
    return real_open(file, *a, **k)


class Dying(real):
    def __init__(self, *a, **k) -> None:
        command = str(a[0] if a else k.get("args"))
        starts_worker = "worker.py" in command
        starts_janitor = "janitor.py" in command
        if when == "before-worker" and starts_worker:
            os.kill(os.getpid(), signal.SIGKILL)
        if when == "janitor-fails" and starts_janitor:
            raise failing(errno.EAGAIN)
        if when == "worker-fails" and starts_worker:
            raise failing(errno.EAGAIN)
        super().__init__(*a, **k)
        if when == "after-worker" and starts_worker:
            os.kill(os.getpid(), signal.SIGKILL)
        if when == "janitor-dies" and starts_janitor:
            self.kill()
            self.wait()


setattr(subprocess, "Popen", Dying)
setattr(os, "mkdir", mkdir)
setattr(builtins, "open", open_)
sys.path.insert(0, os.path.dirname(script))
sys.argv = [script, *args]
runpy.run_path(script, run_name="__main__")
