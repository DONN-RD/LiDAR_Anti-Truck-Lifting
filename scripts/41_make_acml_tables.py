"""Aggregate ACML tables from smoke/full run outputs."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Dict, Iterable, List

import yaml


TABLE2_COLUMNS = [
    "Method",
    "Pretrain",
    "Temporal",
    "Semantic evidence",
    "Alarm recall",
    "Safe false alarm rate",
    "Balanced accuracy",
    "F1",
    "AUROC",
    "AUPRC",
    "Detection height latency mm",
    "95CI",
]

FEWSHOT_SHOTS = [5, 10, 20, 50, 100, 200]

ABLATION_VARIANTS = [
    "Full model",
    "No FROG pretrain",
    "No temporal module",
    "No hoist height",
    "No motion consistency rule",
    "No weighted sampler",
    "No augmentation",
    "CNN temporal only",
    "Semantic only",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make ACML result tables.")
    parser.add_argument("--paths", default="configs/paths.yaml", help="Path config YAML.")
    parser.add_argument("--run-root", default="runs", help="Run root.")
    parser.add_argument("--out", default="reports/tables", help="Output table dir.")
    parser.add_argument("--run-prefix", default=None, help="Aggregate deep model runs with this prefix.")
    return parser.parse_args()


def read_csv(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: List[Dict[str, object]], columns: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(rows)


def csv_to_tex(csv_path: Path, tex_path: Path) -> None:
    rows = read_csv(csv_path)
    if not rows:
        tex_path.write_text("% No rows\n", encoding="utf-8")
        return
    columns = list(rows[0].keys())
    lines = ["\\begin{tabular}{" + "l" * len(columns) + "}", "\\toprule"]
    lines.append(" & ".join(columns) + " \\\\")
    lines.append("\\midrule")
    for row in rows:
        lines.append(" & ".join(str(row[col]) for col in columns) + " \\\\")
    lines.extend(["\\bottomrule", "\\end{tabular}", ""])
    tex_path.parent.mkdir(parents=True, exist_ok=True)
    tex_path.write_text("\n".join(lines), encoding="utf-8")


def metric_value(metrics: Dict[str, object], key: str) -> str:
    value = metrics.get(key)
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.6f}"
    return str(value)


def seed_suffix(run_name: str) -> str:
    marker = "_seed"
    if marker not in run_name:
        return ""
    return "seed" + run_name.rsplit(marker, 1)[1]


def method_row_from_metrics(
    method: str,
    run_dir: Path,
    pretrain: str,
    temporal: str,
    semantic: str,
    ci_label: str,
) -> Dict[str, str]:
    metrics_path = run_dir / "metrics.json"
    if not metrics_path.exists():
        return {}
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    return {
        "Method": method,
        "Pretrain": pretrain,
        "Temporal": temporal,
        "Semantic evidence": semantic,
        "Alarm recall": metric_value(metrics, "alarm_recall"),
        "Safe false alarm rate": metric_value(metrics, "safe_false_alarm_rate"),
        "Balanced accuracy": metric_value(metrics, "balanced_accuracy"),
        "F1": metric_value(metrics, "f1"),
        "AUROC": metric_value(metrics, "auroc"),
        "AUPRC": metric_value(metrics, "auprc"),
        "Detection height latency mm": "",
        "95CI": ci_label,
    }


def choose_prefix(run_root: Path) -> str:
    if list(run_root.glob("acml_full_*_seed*")):
        return "acml_full"
    return "acml_smoke"


def split_counts_by_class(split_rows: List[Dict[str, str]]) -> Dict[str, Dict[str, int]]:
    counts: Dict[str, Dict[str, int]] = {}
    for row in split_rows:
        cls = row.get("class_label", "")
        split = row.get("split", "")
        counts.setdefault(cls, {"train": 0, "val": 0, "test": 0})
        if split in counts[cls]:
            counts[cls][split] += 1
    return counts


def completed_gold_label_frames(label_path: Path) -> int:
    if not label_path.exists():
        return 0
    completed = 0
    for line in label_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        labels = row.get("labels")
        if isinstance(labels, list) and labels:
            completed += 1
    return completed


def empty_metric_row(label: str, columns: List[str]) -> Dict[str, str]:
    row = {column: "" for column in columns}
    row[columns[0]] = label
    return row


def main() -> int:
    args = parse_args()
    paths = yaml.safe_load(Path(args.paths).read_text(encoding="utf-8"))
    out_dir = Path(args.out)
    run_root = Path(args.run_root)
    paper_tables = Path(paths["root"]) / "paper" / "tables"
    paper_tables.mkdir(parents=True, exist_ok=True)
    prefix = args.run_prefix or choose_prefix(run_root)
    is_full = prefix.startswith("acml_full")
    ci_label = "not-estimated" if is_full else "smoke-not-estimated"

    atl_index = read_csv(Path(paths["processed_dir"]) / "atl_index.csv")
    frog_index = read_csv(Path(paths["processed_dir"]) / "frog_index.csv")
    split_rows = read_csv(Path(paths["processed_dir"]) / "splits" / "seed0_split.csv")
    split_counts = split_counts_by_class(split_rows)
    gold_frames = completed_gold_label_frames(Path(paths["labels_dir"]) / "label_tasks.jsonl")
    atl_label = "ATL full" if is_full else "ATL smoke"
    frog_label = "FROG full" if is_full else "FROG smoke"
    table1_rows = [
        {
            "Dataset": atl_label,
            "Class": cls,
            "Events": sum(1 for row in atl_index if row["class_label"] == cls),
            "Frames": sum(int(row["frames"]) for row in atl_index if row["class_label"] == cls),
            "Mean frames per event": f"{sum(int(row['frames']) for row in atl_index if row['class_label'] == cls) / max(1, sum(1 for row in atl_index if row['class_label'] == cls)):.3f}",
            "Mean hoist height range": "",
            "Train events": split_counts.get(cls, {}).get("train", ""),
            "Val events": split_counts.get(cls, {}).get("val", ""),
            "Test events": split_counts.get(cls, {}).get("test", ""),
            "Gold point-labeled frames": gold_frames,
            "Pseudo-labeled frames": 0,
        }
        for cls in ["alarm", "safe"]
    ]
    table1_rows.append(
        {
            "Dataset": frog_label,
            "Class": "unlabeled",
            "Events": "",
            "Frames": len(frog_index),
            "Mean frames per event": "",
            "Mean hoist height range": "",
            "Train events": "",
            "Val events": "",
            "Test events": "",
            "Gold point-labeled frames": 0,
            "Pseudo-labeled frames": 0,
        }
    )
    table1_path = out_dir / "table1_dataset.csv"
    write_csv(table1_path, table1_rows, list(table1_rows[0].keys()))

    table2_rows: List[Dict[str, str]] = []
    rule_dirs = sorted(run_root.glob(f"{prefix}_rule_seed*"))
    classical_dirs = sorted(run_root.glob(f"{prefix}_classical_rf_seed*"))

    if rule_dirs:
        for run_dir in rule_dirs:
            suffix = seed_suffix(run_dir.name)
            row = method_row_from_metrics(
                f"Rule baseline_{suffix}",
                run_dir,
                "none",
                "rule",
                "weak geometric",
                ci_label,
            )
            if row:
                table2_rows.append(row)
    else:
        rule = read_csv(out_dir / "table_rule_baseline.csv")
        if rule:
            row = rule[0]
            table2_rows.append(
                {
                    "Method": "Rule baseline",
                    "Pretrain": "none",
                    "Temporal": "rule",
                    "Semantic evidence": "weak geometric",
                    "Alarm recall": row.get("alarm_recall", ""),
                    "Safe false alarm rate": row.get("safe_false_alarm_rate", ""),
                    "Balanced accuracy": row.get("balanced_accuracy", ""),
                    "F1": row.get("f1", ""),
                    "AUROC": row.get("auroc", ""),
                    "AUPRC": row.get("auprc", ""),
                    "Detection height latency mm": row.get("detection_height_latency_mm", ""),
                    "95CI": ci_label,
                }
            )

    if classical_dirs:
        for run_dir in classical_dirs:
            suffix = seed_suffix(run_dir.name)
            row = method_row_from_metrics(
                f"Classical RF_{suffix}",
                run_dir,
                "none",
                "event features",
                "weak geometric",
                ci_label,
            )
            if row:
                table2_rows.append(row)
    else:
        classical = read_csv(out_dir / "table_classical_baseline.csv")
        if classical:
            row = classical[0]
            table2_rows.append(
                {
                    "Method": "Classical RF",
                    "Pretrain": "none",
                    "Temporal": "event features",
                    "Semantic evidence": "weak geometric",
                    "Alarm recall": row.get("alarm_recall", ""),
                    "Safe false alarm rate": row.get("safe_false_alarm_rate", ""),
                    "Balanced accuracy": row.get("balanced_accuracy", ""),
                    "F1": row.get("f1", ""),
                    "AUROC": row.get("auroc", ""),
                    "AUPRC": row.get("auprc", ""),
                    "Detection height latency mm": "",
                    "95CI": ci_label,
                }
            )

    for run_dir in sorted(run_root.glob(f"{prefix}_*_seed*")):
        name = run_dir.name.replace(f"{prefix}_", "")
        if "fewshot" in name or "ablation" in name:
            continue
        if name.startswith("rule_seed") or name.startswith("classical_rf_seed"):
            continue
        pretrain = "FROG SSL" if "frog_ssl" in name else "none"
        if "ours_sem_motion" in name:
            temporal = "semantic-motion"
        elif "tcn" in name:
            temporal = "TCN"
        elif "transformer" in name:
            temporal = "Transformer"
        else:
            temporal = "mean"
        semantic = "weak" if "ours" in name else "none"
        row = method_row_from_metrics(name, run_dir, pretrain, temporal, semantic, ci_label)
        if row:
            table2_rows.append(row)
    table2_path = out_dir / "table2_main_results.csv"
    write_csv(table2_path, table2_rows, TABLE2_COLUMNS)

    fewshot_columns = [
        "Alarm shots",
        "ATL only balanced accuracy",
        "FROG pretrained balanced accuracy",
        "ATL only alarm recall",
        "FROG pretrained alarm recall",
        "ATL only false alarm rate",
        "FROG pretrained false alarm rate",
        "Delta",
        "Status",
    ]
    fewshot_rows = []
    for shot in FEWSHOT_SHOTS:
        row = empty_metric_row(str(shot), fewshot_columns)
        row["Status"] = "smoke-not-run"
        fewshot_rows.append(row)
    write_csv(out_dir / "table3_fewshot.csv", fewshot_rows, fewshot_columns)

    ablation_columns = [
        "Variant",
        "Alarm recall",
        "False alarm rate",
        "AUPRC",
        "Detection height latency",
        "Delta vs full",
        "Status",
    ]
    ablation_rows = []
    for variant in ABLATION_VARIANTS:
        row = empty_metric_row(variant, ablation_columns)
        row["Status"] = "smoke-not-run"
        ablation_rows.append(row)
    write_csv(out_dir / "table4_ablation.csv", ablation_rows, ablation_columns)

    empty_tables = {
        "table5_deployment.csv": ["Model", "Precision", "Params", "Model size MB", "Latency p50 ms", "Latency p95 ms", "Throughput FPS", "Memory MB", "Metric drop vs FP32", "Status"],
        "table6_robustness.csv": ["Condition", "Alarm recall", "False alarm rate", "Balanced accuracy", "AUPRC", "Notes", "Status"],
    }
    for filename, columns in empty_tables.items():
        table_path = out_dir / filename
        existing_rows = read_csv(table_path)
        if filename == "table5_deployment.csv" and existing_rows and existing_rows[0].get("Model") != "smoke-not-run":
            continue
        row = empty_metric_row("smoke-not-run", columns)
        row["Status"] = "pending-phase-i-or-full"
        write_csv(table_path, [row], columns)

    for csv_path in out_dir.glob("table*.csv"):
        csv_to_tex(csv_path, paper_tables / (csv_path.stem + ".tex"))

    deployment_rows = read_csv(out_dir / "table5_deployment.csv")
    has_deployment = bool(deployment_rows and deployment_rows[0].get("Model") != "smoke-not-run")
    title = "# ACML Full Summary" if is_full else "# ACML Smoke Summary"
    scope_line = (
        f"- This summary is generated from full run prefix `{prefix}`."
        if is_full
        else "- This summary is generated from smoke runs only."
    )
    deployment_line = (
        "- Deployment table is available; confirm benchmark repeats before reporting final edge latency."
        if is_full and has_deployment
        else "- Deployment smoke table is available; full edge hardware evaluation remains pending."
        if has_deployment
        else "- Full matrix, bootstrap confidence intervals, few-shot curves, deployment, and robustness remain pending full execution."
    )

    summary_path = Path(paths["reports_dir"]) / "acml_summary.md"
    summary_path.write_text(
        "\n".join(
            [
                title,
                "",
                scope_line,
                deployment_line,
                f"- Main result rows: {len(table2_rows)}",
                f"- Aggregated run prefix: {prefix}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Wrote tables to: {out_dir}")
    print(f"Wrote paper TeX tables to: {paper_tables}")
    print(f"Wrote summary: {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
