"""Run the supplied thumbnail utility with a PowerPoint COM PDF fallback.

The upstream skill utility invokes ``soffice``. This repository runs on a
Windows machine with Microsoft PowerPoint rather than LibreOffice, so this
wrapper redirects only that conversion subprocess to ``tools/soffice.ps1``
and otherwise executes the supplied utility unchanged.
"""

from __future__ import annotations

import runpy
import subprocess
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
UPSTREAM = ROOT / ".agents" / "skills" / "powerpoint" / "scripts" / "thumbnail.py"
POWERPOINT_CONVERTER = HERE / "tools" / "soffice.ps1"

_original_run = subprocess.run


def _run(args, *positional, **kwargs):
    if isinstance(args, (list, tuple)) and args and args[0] == "soffice":
        args = [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(POWERPOINT_CONVERTER),
            *args[1:],
        ]
    return _original_run(args, *positional, **kwargs)


subprocess.run = _run
sys.path.insert(0, str(UPSTREAM.parent))
runpy.run_path(str(UPSTREAM), run_name="__main__")
