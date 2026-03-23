import subprocess
from pathlib import Path
from typing import List, Optional


def run(cmd: List[str], cwd: Optional[str] = None) -> str:
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(cmd)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc.stdout.strip()


def read_file(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")