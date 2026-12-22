#!/usr/bin/env python3
"""Start the Nukta Cheen MCP server from a plugin install."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent
SRC = PLUGIN_ROOT / "src"
RUNTIME_DEPS = ("xberg>=1.5.5", "mcp>=2,<3")


def data_dir() -> Path:
    override = os.environ.get("NUKTA_DATA_DIR")
    path = Path(override).expanduser() if override else Path.home() / ".local" / "share" / "nukta-cheen"
    path.mkdir(parents=True, exist_ok=True)
    return path


def log(message: str) -> None:
    print(message, file=sys.stderr)


def venv_python(venv: Path) -> Path:
    if os.name == "nt":
        return venv / "Scripts" / "python.exe"
    return venv / "bin" / "python"


def stamp_text() -> str:
    digest = hashlib.sha256()
    digest.update(PLUGIN_ROOT.joinpath("pyproject.toml").read_bytes())
    digest.update("\n".join(RUNTIME_DEPS).encode())
    for path in sorted(SRC.rglob("*.py")):
        digest.update(path.relative_to(SRC).as_posix().encode())
        digest.update(path.read_bytes())
    prompt = SRC / "nukta_cheen" / "tutor_prompt.md"
    if prompt.is_file():
        digest.update(prompt.read_bytes())
    return digest.hexdigest()


def can_import_runtime() -> bool:
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    try:
        import mcp  # noqa: F401
        import nukta_cheen.mcp_server  # noqa: F401
        import xberg  # noqa: F401
    except Exception:
        return False
    return True


def recorded_python() -> Path | None:
    override = os.environ.get("NUKTA_PYTHON")
    candidates: list[Path] = []
    if override:
        candidates.append(Path(override).expanduser())
    recorded = data_dir() / "python-path"
    if recorded.is_file():
        text = recorded.read_text(encoding="utf-8").strip()
        if text:
            candidates.append(Path(text).expanduser())
    candidates.append(PLUGIN_ROOT.parent / ".venv" / "bin" / "python")
    if os.name == "nt":
        candidates.append(PLUGIN_ROOT.parent / ".venv" / "Scripts" / "python.exe")
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    return None


def same_python(python: Path) -> bool:
    return Path(sys.prefix).resolve() == python.parent.parent.resolve()


def reexec(python: Path) -> None:
    if same_python(python):
        return
    os.execv(str(python), [str(python), str(Path(__file__).resolve()), *sys.argv[1:]])


def prepare_runtime() -> Path:
    python = venv_python(data_dir() / "venv")
    stamp = data_dir() / "venv" / "nukta-stamp"
    wanted = stamp_text()
    if python.is_file() and stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == wanted:
        return python

    log("Nukta Cheen is preparing its local Python environment. The first start can take a few minutes.")
    venv = data_dir() / "venv"
    log_path = data_dir() / "install.log"
    with log_path.open("w", encoding="utf-8") as log_file:
        if not python.is_file():
            created = subprocess.run(
                [sys.executable, "-m", "venv", str(venv)],
                stdout=log_file,
                stderr=subprocess.STDOUT,
                check=False,
            )
            if created.returncode != 0 or not python.is_file():
                raise SystemExit(f"Could not create the Nukta Cheen environment. See {log_path}")
        installed = subprocess.run(
            [str(python), "-m", "pip", "install", "--upgrade", "pip", *RUNTIME_DEPS],
            stdout=log_file,
            stderr=subprocess.STDOUT,
            check=False,
        )
        if installed.returncode != 0:
            raise SystemExit(f"Could not install Nukta Cheen dependencies. See {log_path}")
    stamp.write_text(wanted + "\n", encoding="utf-8")
    return python


def start_server() -> None:
    os.environ.setdefault("NUKTA_DATA_DIR", str(data_dir()))
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    from nukta_cheen.mcp_server import main

    main()


def main() -> None:
    if sys.version_info < (3, 11):
        raise SystemExit("Nukta Cheen needs Python 3.11 or newer.")

    if os.environ.get("NUKTA_TRIED_RECORDED") != "1":
        chosen = recorded_python()
        if chosen is not None and not same_python(chosen):
            os.environ["NUKTA_TRIED_RECORDED"] = "1"
            reexec(chosen)

    if not can_import_runtime():
        prepared = prepare_runtime()
        reexec(prepared)
        if not can_import_runtime():
            raise SystemExit("Nukta Cheen could not load its paper tools after setup.")

    if "--prepare" in sys.argv[1:]:
        log("Nukta Cheen is ready.")
        return
    start_server()


if __name__ == "__main__":
    main()
