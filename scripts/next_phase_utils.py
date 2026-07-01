"""Small shared helpers for ATL next-phase analysis scripts."""

from __future__ import annotations

import csv
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


LABELS = ["container", "chassis", "wheel", "ground", "gap", "noise", "unknown"]


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    if not path.exists():
        return data
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
            value = value[1:-1]
        data[key.strip()] = value
    return data


def read_jsonl(path: Path) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def read_csv(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: Sequence[Dict[str, object]], fields: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fields))
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fields})


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def fnum(value: object, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def inum(value: object, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def mean(values: Iterable[float]) -> float:
    vals = list(values)
    return sum(vals) / len(vals) if vals else 0.0


def std(values: Iterable[float]) -> float:
    vals = list(values)
    if len(vals) < 2:
        return 0.0
    mu = mean(vals)
    return math.sqrt(sum((x - mu) ** 2 for x in vals) / (len(vals) - 1))


def markdown_table(headers: Sequence[str], rows: Iterable[Sequence[object]]) -> str:
    def clean(value: object) -> str:
        return str(value).replace("\n", " ").replace("|", "\\|")

    out = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        out.append("| " + " | ".join(clean(item) for item in row) + " |")
    return "\n".join(out)


def method_from_run_name(name: str, run_prefix: str) -> Tuple[str, int]:
    base = name
    if base.startswith(run_prefix + "_"):
        base = base[len(run_prefix) + 1 :]
    match = re.search(r"_seed(\d+)$", base)
    seed = -1
    if match:
        seed = int(match.group(1))
        base = base[: match.start()]
    return base, seed


def family_name(method: str) -> str:
    mapping = {
        "cnn1d": "ATL CNN1D",
        "cnn_tcn": "ATL TCN",
        "cnn_transformer": "ATL Transformer",
        "ours_sem_motion": "Ours semantic-motion",
        "classical_rf": "Classical RF",
        "rule": "Rule baseline",
        "frog_ssl_cnn1d": "FROG SSL CNN1D",
        "frog_ssl_cnn_tcn": "FROG SSL TCN",
        "frog_ssl_cnn_transformer": "FROG SSL Transformer",
    }
    return mapping.get(method, method)


def prediction_files(runs_dir: Path, run_prefix: str) -> List[Path]:
    if not runs_dir.exists():
        return []
    return sorted(path / "predictions.csv" for path in runs_dir.iterdir() if path.is_dir() and path.name.startswith(run_prefix) and (path / "predictions.csv").exists())


def load_prediction_rows(runs_dir: Path, run_prefix: str) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for path in prediction_files(runs_dir, run_prefix):
        method, seed = method_from_run_name(path.parent.name, run_prefix)
        for row in read_csv(path):
            item: Dict[str, object] = dict(row)
            item["run_dir"] = str(path.parent)
            item["run_name"] = path.parent.name
            item["method"] = method
            item["family"] = family_name(method)
            item["seed"] = seed
            rows.append(item)
    return rows


def binary_metrics(rows: Sequence[Dict[str, object]], threshold: Optional[float] = None) -> Dict[str, float]:
    tp = fp = tn = fn = 0
    for row in rows:
        label = inum(row.get("label_id"))
        if threshold is None:
            pred = inum(row.get("prediction"))
        else:
            pred = 1 if fnum(row.get("score")) >= threshold else 0
        if label == 1 and pred == 1:
            tp += 1
        elif label == 1 and pred == 0:
            fn += 1
        elif label == 0 and pred == 1:
            fp += 1
        else:
            tn += 1
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    far = fp / (fp + tn) if (fp + tn) else 0.0
    specificity = tn / (fp + tn) if (fp + tn) else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    ba = 0.5 * (recall + specificity)
    return {
        "n": len(rows),
        "n_alarm": tp + fn,
        "n_safe": fp + tn,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "alarm_recall": recall,
        "safe_false_alarm_rate": far,
        "balanced_accuracy": ba,
        "precision": precision,
    }


def group_by(rows: Iterable[Dict[str, object]], key: str) -> Dict[str, List[Dict[str, object]]]:
    out: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for row in rows:
        out[str(row.get(key, ""))].append(row)
    return dict(out)


def task_span_counts(rows: Sequence[Dict[str, object]]) -> Tuple[Counter, Counter, List[int]]:
    label_counts: Counter = Counter()
    source_counts: Counter = Counter()
    coverage: List[int] = []
    for row in rows:
        total = 0
        for span in row.get("gold_labels", []) or []:
            if not isinstance(span, dict):
                continue
            start = inum(span.get("start_beam_idx", span.get("start", 0)))
            end = inum(span.get("end_beam_idx", span.get("end", start)))
            if end < start:
                start, end = end, start
            count = max(0, min(719, end) - max(0, start) + 1)
            label_counts[str(span.get("label", "unknown"))] += count
            source_counts[str(span.get("source", ""))] += count
            total += count
        coverage.append(total)
    return label_counts, source_counts, coverage
