"""Probe Atl_Replay without modifying its files."""

from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import sys
from pathlib import Path
from typing import Dict, Iterable, List


EXECUTABLE_SUFFIXES = {".exe", ".bat", ".cmd", ".ps1", ".com"}
IMPORTANT_SUFFIXES = {".sln", ".csproj", ".cs", ".resx", ".json", ".exe", ".dll", ".pdb", ".txt", ".7z"}
HELP_ARGS = ["--help", "-h", "/?"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Safely inspect the Atl_Replay decoder directory.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--timeout-sec", type=float, default=3.0, help="Timeout per help probe.")
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for line_no, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"Invalid config line {line_no}: {raw_line}")
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        data[key.strip()] = value
    return data


def safe_rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def find_files(root: Path, suffixes: Iterable[str]) -> List[Path]:
    suffix_set = {suffix.lower() for suffix in suffixes}
    if not root.exists():
        return []
    return sorted(
        [item for item in root.rglob("*") if item.is_file() and item.suffix.lower() in suffix_set],
        key=lambda p: str(p).lower(),
    )


def table(headers: Iterable[str], rows: Iterable[Iterable[object]]) -> str:
    def clean(cell: object) -> str:
        return str(cell).replace("\n", " ").replace("|", "\\|")

    header_list = list(headers)
    lines = [
        "| " + " | ".join(header_list) + " |",
        "| " + " | ".join(["---"] * len(header_list)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(clean(cell) for cell in row) + " |")
    return "\n".join(lines)


def try_help(executable: Path, arg: str, timeout_sec: float) -> Dict[str, object]:
    try:
        completed = subprocess.run(
            [str(executable), arg],
            cwd=str(executable.parent),
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        stdout = (completed.stdout or "").strip()
        stderr = (completed.stderr or "").strip()
        return {
            "arg": arg,
            "status": "completed",
            "returncode": completed.returncode,
            "stdout": stdout[:500],
            "stderr": stderr[:500],
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "arg": arg,
            "status": "timeout",
            "returncode": "",
            "stdout": (exc.stdout or "")[:500] if isinstance(exc.stdout, str) else "",
            "stderr": (exc.stderr or "")[:500] if isinstance(exc.stderr, str) else "",
        }
    except Exception as exc:
        return {
            "arg": arg,
            "status": f"error: {type(exc).__name__}",
            "returncode": "",
            "stdout": "",
            "stderr": str(exc)[:500],
        }


def inspect_source(replay_dir: Path) -> List[str]:
    notes: List[str] = []
    program = replay_dir / "Program.cs"
    frm_main = replay_dir / "frmMain.cs"
    if program.exists():
        text = program.read_text(encoding="utf-8", errors="replace")
        if "static void Main()" in text and "Application.Run(new frmMain())" in text:
            notes.append("Program.cs defines a GUI entry point with no command-line args.")
    if frm_main.exists():
        text = frm_main.read_text(encoding="utf-8", errors="replace")
        if "ReadReplayFile" in text and "ParseLine" in text:
            notes.append("frmMain.cs contains ParseLine and ReadReplayFile logic for replay text logs.")
        if "containerHeight = data[1] + (data[0] << 8)" in text:
            notes.append("PLC height formula found: containerHeight = data[1] + (data[0] << 8).")
    return notes


def build_report(
    replay_dir: Path,
    executables: List[Path],
    important_files: List[Path],
    help_results: Dict[str, List[Dict[str, object]]],
    notes: List[str],
) -> str:
    lines = [
        "# Atl_Replay Probe",
        "",
        f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
        f"- Replay dir: `{replay_dir}`",
        "",
        "## Executable-Like Files",
        "",
    ]
    if executables:
        lines.extend(f"- `{safe_rel(path, replay_dir)}`" for path in executables)
    else:
        lines.append("- None found.")

    lines.extend(["", "## Important Files", ""])
    if important_files:
        lines.extend(
            f"- `{safe_rel(path, replay_dir)}` ({path.stat().st_size} bytes)"
            for path in important_files[:200]
        )
    else:
        lines.append("- None found.")

    lines.extend(["", "## Safe Help Probes", ""])
    for exe, results in help_results.items():
        lines.append(f"### `{exe}`")
        lines.append("")
        lines.append(
            table(
                ["Arg", "Status", "Return code", "Stdout", "Stderr"],
                [
                    (
                        result["arg"],
                        result["status"],
                        result["returncode"],
                        result["stdout"],
                        result["stderr"],
                    )
                    for result in results
                ],
            )
        )
        lines.append("")

    lines.extend(["## Source Findings", ""])
    if notes:
        lines.extend(f"- {note}" for note in notes)
    else:
        lines.append("- No source findings.")

    lines.extend(
        [
            "",
            "## Manual Fallback Procedure",
            "",
            "- Open Atl_Replay.exe from Atl_Replay\\bin\\Debug\\net8.0-windows.",
            "- Use the GUI file-open button to select one raw replay text/log file.",
            "- Inspect the PLC panel for container height in mm.",
            "- If a manual CSV export is produced later, save it with columns including event_id, frame_idx or timestamp, and hoist_height_mm.",
            "- scripts\\03_decode_heights.py can load such a CSV through --exported-height-csv.",
            "",
            "## Decision",
            "",
            "- The bundled executable appears GUI-oriented; automatic decoding for experiments uses the Python adapter implemented from the visible C# parsing logic.",
            "- Atl_Replay files were inspected but not modified.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    replay_dir = Path(paths["replay_dir"])
    reports_dir = Path(paths["reports_dir"])
    reports_dir.mkdir(parents=True, exist_ok=True)

    executables = find_files(replay_dir, EXECUTABLE_SUFFIXES)
    important_files = find_files(replay_dir, IMPORTANT_SUFFIXES)
    help_results: Dict[str, List[Dict[str, object]]] = {}
    for executable in executables:
        help_results[safe_rel(executable, replay_dir)] = [
            try_help(executable, arg, args.timeout_sec) for arg in HELP_ARGS
        ]

    report_path = reports_dir / "02_replay_probe.md"
    report_path.write_text(
        build_report(replay_dir, executables, important_files, help_results, inspect_source(replay_dir)),
        encoding="utf-8",
    )

    print(f"Wrote report: {report_path}")
    print(f"Executables found: {len(executables)}")
    print(f"Important files found: {len(important_files)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

