"""Convert Label Studio semantic exports into completed gold-label JSONL."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Iterable, List, Optional


LABELS = {"container", "chassis", "wheel", "ground", "gap", "noise", "unknown"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import Label Studio semantic span annotations.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--export", required=True, help="Label Studio JSON export.")
    parser.add_argument("--out", default="labels/gold_label_tasks_completed.jsonl", help="Output JSONL.")
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        data[key.strip()] = value
    return data


def read_export(path: Path) -> List[Dict[str, object]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(value, list):
        return value
    if isinstance(value, dict) and isinstance(value.get("tasks"), list):
        return value["tasks"]
    raise ValueError("Unsupported Label Studio export format")


def parse_textarea_json(result: Dict[str, object]) -> List[Dict[str, object]]:
    value = result.get("value", {})
    if not isinstance(value, dict):
        return []
    texts = value.get("text", [])
    if not isinstance(texts, list):
        return []
    out: List[Dict[str, object]] = []
    for text in texts:
        if not isinstance(text, str) or not text.strip():
            continue
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            parsed = parsed.get("gold_labels", [])
        if isinstance(parsed, list):
            out.extend(item for item in parsed if isinstance(item, dict))
    return out


def parse_timeseries_result(result: Dict[str, object]) -> Optional[Dict[str, object]]:
    value = result.get("value", {})
    if not isinstance(value, dict):
        return None
    labels = value.get("timeserieslabels") or value.get("labels")
    if not isinstance(labels, list) or not labels:
        return None
    label = str(labels[0])
    if label not in LABELS:
        label = "unknown"
    start = value.get("start", value.get("startTime", value.get("start_beam_idx")))
    end = value.get("end", value.get("endTime", value.get("end_beam_idx")))
    if start is None or end is None:
        return None
    try:
        start_idx = int(round(float(start)))
        end_idx = int(round(float(end)))
    except (TypeError, ValueError):
        return None
    if end_idx < start_idx:
        start_idx, end_idx = end_idx, start_idx
    return {
        "start_beam_idx": max(0, start_idx),
        "end_beam_idx": min(719, end_idx),
        "label": label,
        "source": "label_studio_timeseries",
    }


def normalize_gold_labels(items: Iterable[Dict[str, object]]) -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    for item in items:
        try:
            start = int(item.get("start_beam_idx", item.get("start", -1)))
            end = int(item.get("end_beam_idx", item.get("end", -1)))
        except (TypeError, ValueError):
            continue
        if end < start:
            start, end = end, start
        label = str(item.get("label", "unknown"))
        if label not in LABELS:
            label = "unknown"
        if start < 0 or end < 0:
            continue
        out.append(
            {
                "start_beam_idx": max(0, start),
                "end_beam_idx": min(719, end),
                "label": label,
                "source": str(item.get("source", "label_studio_textarea")),
            }
        )
    return out


def extract_annotation(task: Dict[str, object]) -> Dict[str, object]:
    data = task.get("data", {})
    if not isinstance(data, dict):
        data = {}
    annotations = task.get("annotations") or task.get("completions") or []
    if not isinstance(annotations, list):
        annotations = []
    all_labels: List[Dict[str, object]] = []
    annotation_ids: List[object] = []
    annotation_meta: List[object] = []
    label_types: List[str] = []
    for annotation in annotations:
        if not isinstance(annotation, dict):
            continue
        annotation_ids.append(annotation.get("id"))
        meta = annotation.get("meta", {})
        if isinstance(meta, dict):
            annotation_meta.append(meta)
            label_type = meta.get("label_type")
            if label_type:
                label_types.append(str(label_type))
        results = annotation.get("result", [])
        if not isinstance(results, list):
            continue
        for result in results:
            if not isinstance(result, dict):
                continue
            from_name = str(result.get("from_name", ""))
            if from_name == "gold_labels_json":
                all_labels.extend(parse_textarea_json(result))
            elif from_name == "semantic_spans":
                parsed = parse_timeseries_result(result)
                if parsed:
                    all_labels.append(parsed)
    gold_labels = normalize_gold_labels(all_labels)
    return {
        "task_id": data.get("task_id"),
        "event_id": data.get("event_id"),
        "class_label": data.get("class_label"),
        "label_id": data.get("label_id"),
        "keyframe_idx": data.get("keyframe_idx"),
        "source_frame_idx": data.get("source_frame_idx"),
        "selection_mode": data.get("selection_mode"),
        "completed": bool(gold_labels),
        "labels_complete": bool(gold_labels),
        "label_type": label_types[0] if label_types else "human_semantic_gold",
        "label_studio_annotation_ids": annotation_ids,
        "label_studio_annotation_meta": annotation_meta,
        "gold_labels": gold_labels,
    }


def write_jsonl(path: Path, rows: Iterable[Dict[str, object]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            count += 1
    return count


def report_text(out_path: Path, rows: List[Dict[str, object]]) -> str:
    completed = sum(1 for row in rows if row.get("completed"))
    spans = sum(len(row.get("gold_labels", [])) for row in rows)
    label_types: Dict[str, int] = {}
    for row in rows:
        label_type = str(row.get("label_type", "unknown"))
        label_types[label_type] = label_types.get(label_type, 0) + 1
    return "\n".join(
        [
            "# Label Studio Semantic Export Import",
            "",
            f"- Output: `{out_path}`",
            f"- Tasks: {len(rows)}",
            f"- Completed tasks: {completed}",
            f"- Gold spans: {spans}",
            f"- Label types: {label_types}",
            "",
            "Next validation command:",
            "",
            f"`conda run -n atl_lidar --no-capture-output python -u scripts\\66_validate_pseudo_labels.py --config configs\\paths.yaml --pseudo labels\\pseudo_labels.jsonl --gold {out_path}`",
            "",
        ]
    )


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    rows = [extract_annotation(task) for task in read_export(Path(args.export))]
    out_path = Path(args.out)
    count = write_jsonl(out_path, rows)
    reports_dir = Path(paths["reports_dir"])
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / "label_studio_semantic_import.md"
    report_path.write_text(report_text(out_path, rows), encoding="utf-8")
    print(f"Wrote {out_path}")
    print(f"Wrote {report_path}")
    print(f"Rows: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
