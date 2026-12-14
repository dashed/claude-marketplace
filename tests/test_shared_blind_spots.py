"""The worked example for issue #9 (notes/shared-blind-spots) gives the results its README states.

`check.py` runs every check of the example and exits 1 when a result differs from the one
the README states, so this test needs spock 0.18 and everystate on PATH and skips without
them. It rewrites the example's `traces/` with the same content.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

EXAMPLE = Path(__file__).resolve().parent.parent / "notes" / "shared-blind-spots"


def _has_tools() -> bool:
    if shutil.which("spock") is None or shutil.which("everystate") is None:
        return False
    version = subprocess.run(
        ["spock", "--version"], capture_output=True, text=True, check=False
    ).stdout
    return version.startswith("spock 0.18.")


@pytest.mark.skipif(not _has_tools(), reason="needs spock 0.18 and everystate on PATH")
def test_every_check_of_the_example_gives_its_expected_result() -> None:
    result = subprocess.run(
        [sys.executable, "check.py"], cwd=EXAMPLE, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
