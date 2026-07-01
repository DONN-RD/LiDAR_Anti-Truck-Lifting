"""Probe Atl_Replay files and source strings for height encoding evidence."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, Iterable, List


TEXT_SUFFIXES = {
    ".cs",
    ".csproj",
    ".sln",
    ".json",
    ".config",
    ".xml",
    ".resx",
    ".txt",
    ".md",
    ".log",
}
INVENTORY_SUFFIXES = {
    ".exe",
    ".dll",
    ".config",
    ".json",
    ".log",
    ".txt",
    ".md",
    ".cs",
    ".csproj",
    ".sln",
    ".resx",
}
KEYWORDS = [
    "height",
    "hoist",
    "encoder",
    "rope",
    "lift",
    "spreader",
    "counter",
    "containerheight",
    "trolleycounter",
    "hoistcounter",
    "parsedata",
    "pcldata",
    "plcdata",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit Atl_Replay files and height strings.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument(
        "--limit-events",
        type=int,
        default=None,
        help="Accepted for phase compatibility; no event data is modified.",
    )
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


def rel(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


def classify_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".exe":
        return "exe"
    if suffix == ".dll":
        return "dll"
    if suffix in {".json", ".config", ".xml", ".csproj", ".sln", ".user"}:
        return "config"
    if suffix in {".log"}:
        return "log"
    if suffix in {".txt", ".csv"}:
        return "sample"
    if suffix in {".md", ".doc", ".docx", ".pdf"}:
        return "docs"
    if suffix in {".cs", ".resx"}:
        return "source"
    return "other"


def safe_read_text(path: Path, max_bytes: int = 512 * 1024) -> str:
    data = path.read_bytes()[:max_bytes]
    for encoding in ("utf-8-sig", "utf-8", "gbk", "cp936", "latin-1"):
        try:
            return data.decode(encoding, errors="replace")
        except Exception:
            continue
    return data.decode("utf-8", errors="replace")


def inventory_rows(replay_dir: Path, root: Path) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for path in sorted(replay_dir.rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        category = classify_file(path)
        if suffix not in INVENTORY_SUFFIXES and category == "other":
            continue
        stat = path.stat()
        rows.append(
            {
                "rel_path": rel(path, root),
                "category": category,
                "suffix": suffix,
                "size_bytes": stat.st_size,
                "mtime_iso": dt.datetime.fromtimestamp(stat.st_mtime).isoformat(
                    timespec="seconds"
                ),
            }
        )
    return rows


def scan_height_strings(replay_dir: Path, root: Path) -> List[Dict[str, object]]:
    matches: List[Dict[str, object]] = []
    for path in sorted(replay_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = safe_read_text(path)
        for line_no, line in enumerate(text.splitlines(), start=1):
            lower = line.lower().replace("_", "")
            if any(keyword in lower for keyword in KEYWORDS):
                matches.append(
                    {
                        "rel_path": rel(path, root),
                        "line_no": line_no,
                        "snippet": line.strip()[:240],
                    }
                )
    return matches


def find_exe(replay_dir: Path) -> Path | None:
    candidates = sorted(replay_dir.rglob("Atl_Replay.exe"))
    if candidates:
        return candidates[0]
    candidates = sorted(replay_dir.rglob("*.exe"))
    return candidates[0] if candidates else None


def run_help_probe(exe_path: Path | None) -> List[Dict[str, str]]:
    if exe_path is None:
        return [{"command": "<none>", "status": "not_found", "stdout": "", "stderr": ""}]
    rows: List[Dict[str, str]] = []
    creationflags = 0
    if os.name == "nt":
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    for arg in ["--help", "-h", "/?"]:
        command = [str(exe_path), arg]
        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=3,
                creationflags=creationflags,
            )
            rows.append(
                {
                    "command": " ".join(command),
                    "status": f"exit_{completed.returncode}",
                    "stdout": (completed.stdout or "")[:500].replace("\n", " "),
                    "stderr": (completed.stderr or "")[:500].replace("\n", " "),
                }
            )
        except subprocess.TimeoutExpired as exc:
            rows.append(
                {
                    "command": " ".join(command),
                    "status": "timeout",
                    "stdout": (exc.stdout or "")[:500] if isinstance(exc.stdout, str) else "",
                    "stderr": (exc.stderr or "")[:500] if isinstance(exc.stderr, str) else "",
                }
            )
        except Exception as exc:
            rows.append(
                {
                    "command": " ".join(command),
                    "status": f"{type(exc).__name__}: {exc}",
                    "stdout": "",
                    "stderr": "",
                }
            )
    return rows


def write_csv(path: Path, rows: List[Dict[str, object]], fields: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def table(headers: Iterable[str], rows: Iterable[Iterable[object]]) -> str:
    def clean(value: object) -> str:
        return str(value).replace("\n", " ").replace("|", "\\|")

    header_list = list(headers)
    lines = [
        "| " + " | ".join(header_list) + " |",
        "| " + " | ".join(["---"] * len(header_list)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(clean(cell) for cell in row) + " |")
    return "\n".join(lines)


def build_report(
    replay_dir: Path,
    inventory_path: Path,
    inventory: List[Dict[str, object]],
    matches: List[Dict[str, object]],
    help_rows: List[Dict[str, str]],
) -> str:
    category_counts: Dict[str, int] = {}
    for row in inventory:
        category = str(row["category"])
        category_counts[category] = category_counts.get(category, 0) + 1

    top_matches = matches[:40]
    return "\n".join(
        [
            "# Atl_Replay Height Encoding Audit",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Replay dir: `{replay_dir}`",
            f"- File inventory: `{inventory_path}`",
            "",
            "## Inventory Summary",
            "",
            table(["Category", "Files"], sorted(category_counts.items())),
            "",
            "## Height-Related Source Matches",
            "",
            table(
                ["File", "Line", "Snippet"],
                [(row["rel_path"], row["line_no"], row["snippet"]) for row in top_matches],
            ),
            "",
            "## Safe Help Probes",
            "",
            table(
                ["Command", "Status", "Stdout", "Stderr"],
                [
                    (row["command"], row["status"], row["stdout"], row["stderr"])
                    for row in help_rows
                ],
            ),
            "",
            "## Interpretation",
            "",
            "- The visible C# source labels bytes 0-1 as container height.",
            "- The same source labels bytes 4-5 as trolley counter and bytes 6-7 as hoist counter.",
            "- This audit does not modify Atl_Replay files or raw ATL data.",
            "- Dynamic counter candidates require manual or vendor validation before being treated as millimeter height.",
        ]
    ) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    root = Path(paths["root"]).resolve()
    replay_dir = Path(paths["replay_dir"])
    reports_dir = Path(paths["reports_dir"])
    processed_dir = Path(paths["processed_dir"])

    inventory = inventory_rows(replay_dir, root)
    matches = scan_height_strings(replay_dir, root)
    help_rows = run_help_probe(find_exe(replay_dir))

    inventory_path = processed_dir / "replay_file_inventory.csv"
    write_csv(
        inventory_path,
        inventory,
        ["rel_path", "category", "suffix", "size_bytes", "mtime_iso"],
    )
    report_path = reports_dir / "height_decoder_audit.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        build_report(replay_dir, inventory_path, inventory, matches, help_rows),
        encoding="utf-8",
    )

    print(f"Wrote {report_path}")
    print(f"Wrote {inventory_path}")
    print(f"Inventory files: {len(inventory)}")
    print(f"Height string matches: {len(matches)}")
    print("Help probe statuses: " + ", ".join(row["status"] for row in help_rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
