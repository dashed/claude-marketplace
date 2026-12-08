"""Give each test its own LIFECYCLE_TRACE directory, so its runs of the command log there.

Load with `-p lifecycle_trace_plugin` and LIFECYCLE_TRACES set to the parent directory.
The tests pass os.environ to the command, so the command and its children inherit it.
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _lifecycle_trace(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> Iterator[None]:
    root = os.environ.get("LIFECYCLE_TRACES")
    if root:
        name = re.sub(r"[^A-Za-z0-9_.-]+", "_", request.node.nodeid.split("::", 1)[-1])
        folder = Path(root) / name
        folder.mkdir(parents=True, exist_ok=True)
        monkeypatch.setenv("LIFECYCLE_TRACE", str(folder))
        monkeypatch.delenv("LIFECYCLE_RUN", raising=False)
    yield
