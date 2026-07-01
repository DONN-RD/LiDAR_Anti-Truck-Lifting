"""Collect per-seed baselines and add bootstrap CIs for Table 2."""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score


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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Version baseline seeds and compute event-level bootstrap CIs.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--run-prefix", default=None, help="Full run prefix. Default: newest runs/acml_full_*_matrix.json.")
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4], help="Seeds to collect.")
    parser.add_argument("--bootstrap", type=int, default=1000, help="Bootstrap repeats.")
    parser.add_argument("--seed", type=int, default=20260626, help="Bootstrap RNG seed.")
    parser.add_argument("--skip-baseline-rerun", action="store_true", help="Only use existing versioned baseline dirs.")
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
            value = value[1:-1]
        data[key.strip()] = value
    return data


def newest_full_prefix(run_root: Path) -> str:
    matrices = sorted(run_root.glob("acml_full_*_matrix.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not matrices:
        raise FileNotFoundError("No runs/acml_full_*_matrix.json found.")
    payload = json.loads(matrices[0].read_text(encoding="utf-8"))
    return str(payload["run_name"])


def write_csv(path: Path, rows: List[Dict[str, object]], columns: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(rows)


def csv_to_tex(csv_path: Path, tex_path: Path) -> None:
    rows: List[Dict[str, str]] = []
    with csv_path.open("r", newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        tex_path.write_text("% No rows\n", encoding="utf-8")
        return
    columns = list(rows[0].keys())
    lines = ["\\begin{tabular}{" + "l" * len(columns) + "}", "\\toprule"]
    lines.append(" & ".join(columns) + " \\\\")
    lines.append("\\midrule")
    for row in rows:
        lines.append(" & ".join(str(row.get(col, "")) for col in columns) + " \\\\")
    lines.extend(["\\bottomrule", "\\end{tabular}", ""])
    tex_path.parent.mkdir(parents=True, exist_ok=True)
    tex_path.write_text("\n".join(lines), encoding="utf-8")


def run_command(command: List[str], log_path: Path) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    print("[baseline-ci] running " + " ".join(command), flush=True)
    with log_path.open("w", encoding="utf-8") as log:
        log.write("COMMAND: " + " ".join(command) + "\n\n")
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        assert process.stdout is not None
        for line in process.stdout:
            print(line, end="", flush=True)
            log.write(line)
            log.flush()
        code = process.wait()
        log.write(f"\nEXIT_CODE: {code}\n")
    if code != 0:
        raise RuntimeError(f"Command failed with exit code {code}; see {log_path}")


def metric_values(y_true: np.ndarray, scores: np.ndarray, threshold: float) -> Dict[str, float]:
    pred = (scores >= threshold).astype(np.int32)
    tp = int(((y_true == 1) & (pred == 1)).sum())
    fp = int(((y_true == 0) & (pred == 1)).sum())
    tn = int(((y_true == 0) & (pred == 0)).sum())
    fn = int(((y_true == 1) & (pred == 0)).sum())
    recall = tp / (tp + fn) if tp + fn else np.nan
    far = fp / (fp + tn) if fp + tn else np.nan
    tnr = tn / (fp + tn) if fp + tn else np.nan
    ba = 0.5 * (recall + tnr) if not np.isnan(recall) and not np.isnan(tnr) else np.nan
    f1 = float(f1_score(y_true, pred, zero_division=0)) if len(y_true) else np.nan
    auroc = float(roc_auc_score(y_true, scores)) if len(set(y_true.tolist())) >= 2 else np.nan
    auprc = float(average_precision_score(y_true, scores)) if len(set(y_true.tolist())) >= 2 else np.nan
    return {
        "threshold": float(threshold),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "alarm_recall": recall,
        "safe_false_alarm_rate": far,
        "balanced_accuracy": ba,
        "f1": f1,
        "auroc": auroc,
        "auprc": auprc,
    }


def read_predictions(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "split" in df.columns:
        test = df[df["split"] == "test"].copy()
        if not test.empty:
            df = test
    df["label_id"] = pd.to_numeric(df["label_id"], errors="coerce").astype(int)
    df["score"] = pd.to_numeric(df["score"], errors="coerce")
    return df.dropna(subset=["score", "label_id"]).copy()


def threshold_from_predictions(df: pd.DataFrame) -> float:
    if "threshold" in df.columns:
        values = pd.to_numeric(df["threshold"], errors="coerce").dropna()
        if not values.empty:
            return float(values.iloc[0])
    return 0.5


def write_run_metrics(run_dir: Path, model: str, seed: int, split_path: Path, config: str) -> None:
    df = read_predictions(run_dir / "predictions.csv")
    threshold = threshold_from_predictions(df)
    metrics = metric_values(df["label_id"].to_numpy(dtype=np.int32), df["score"].to_numpy(dtype=np.float32), threshold)
    metrics.update({"seed": seed, "model": model, "split": str(split_path), "eval_rows": len(df)})
    (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    write_csv(run_dir / "metrics.csv", [{key: value for key, value in metrics.items()}], list(metrics.keys()))
    write_csv(
        run_dir / "confusion_matrix.csv",
        [
            {"actual": "alarm", "pred_alarm": metrics["tp"], "pred_safe": metrics["fn"]},
            {"actual": "safe", "pred_alarm": metrics["fp"], "pred_safe": metrics["tn"]},
        ],
        ["actual", "pred_alarm", "pred_safe"],
    )
    (run_dir / "args.json").write_text(
        json.dumps({"model": model, "seed": seed, "split": str(split_path), "config": config}, indent=2) + "\n",
        encoding="utf-8",
    )


def copy_baseline_outputs(source: Path, target: Path, model: str, seed: int, split_path: Path, config: str) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for name in [
        "predictions.csv",
        "features.csv",
        "feature_importance.csv",
        "metrics.json",
        "metrics.csv",
        "confusion_matrix.csv",
    ]:
        src = source / name
        if src.exists():
            shutil.copy2(src, target / name)
    write_run_metrics(target, model, seed, split_path, config)


def collect_baselines(paths: Dict[str, str], run_prefix: str, seeds: List[int], config: str) -> None:
    root = Path(paths["root"])
    runs_dir = Path(paths["runs_dir"])
    logs_dir = root / "logs"
    python = sys.executable
    for seed in seeds:
        split_path = Path(paths["processed_dir"]) / "splits" / f"seed{seed}_split.csv"
        if not split_path.exists():
            raise FileNotFoundError(f"Missing split: {split_path}")
        run_command(
            [python, "-u", "scripts/10_eval_rule_baseline.py", "--config", config, "--split", str(split_path)],
            logs_dir / f"43_{run_prefix}_rule_seed{seed}.log",
        )
        copy_baseline_outputs(
            runs_dir / "baseline_rule",
            runs_dir / f"{run_prefix}_rule_seed{seed}",
            "rule",
            seed,
            split_path,
            config,
        )
        run_command(
            [
                python,
                "-u",
                "scripts/11_train_classical_baseline.py",
                "--config",
                config,
                "--split",
                str(split_path),
                "--seed",
                str(seed),
            ],
            logs_dir / f"43_{run_prefix}_classical_rf_seed{seed}.log",
        )
        copy_baseline_outputs(
            runs_dir / "baseline_classical",
            runs_dir / f"{run_prefix}_classical_rf_seed{seed}",
            "classical_rf",
            seed,
            split_path,
            config,
        )


def method_name_from_run(prefix: str, run_dir: Path) -> str:
    name = run_dir.name.replace(f"{prefix}_", "")
    if name.startswith("rule_seed"):
        return "Rule baseline_" + name.split("_", 1)[1]
    if name.startswith("classical_rf_seed"):
        return "Classical RF_" + name.rsplit("_", 1)[1]
    return name


def method_family(method: str) -> str:
    m = method.lower()
    if m.startswith("rule baseline"):
        return "Rule baseline"
    if m.startswith("classical rf"):
        return "Classical RF"
    if m.startswith("ours"):
        return "Ours semantic-motion"
    if m.startswith("frog_ssl_cnn_transformer"):
        return "FROG SSL + Transformer"
    if m.startswith("frog_ssl_cnn_tcn"):
        return "FROG SSL + TCN"
    if m.startswith("frog_ssl_cnn1d"):
        return "FROG SSL + CNN1D"
    if m.startswith("cnn_transformer"):
        return "ATL Transformer"
    if m.startswith("cnn_tcn"):
        return "ATL TCN"
    if m.startswith("cnn1d"):
        return "ATL CNN1D"
    return method


def seed_from_method(method: str) -> int | None:
    if "seed" not in method:
        return None
    try:
        return int(method.rsplit("seed", 1)[1])
    except ValueError:
        return None


def ci(values: np.ndarray) -> Tuple[float, float]:
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        return np.nan, np.nan
    return float(np.quantile(finite, 0.025)), float(np.quantile(finite, 0.975))


def bootstrap_for_predictions(df: pd.DataFrame, repeats: int, rng: np.random.Generator) -> Dict[str, object]:
    y = df["label_id"].to_numpy(dtype=np.int32)
    scores = df["score"].to_numpy(dtype=np.float32)
    threshold = threshold_from_predictions(df)
    pos = np.flatnonzero(y == 1)
    neg = np.flatnonzero(y == 0)
    base = metric_values(y, scores, threshold)
    result: Dict[str, object] = {
        "n_test": int(len(y)),
        "n_alarm": int(len(pos)),
        "n_safe": int(len(neg)),
        **base,
    }
    if len(pos) == 0 or len(neg) == 0:
        for metric in ["alarm_recall", "safe_false_alarm_rate", "balanced_accuracy", "f1", "auroc", "auprc"]:
            result[f"{metric}_ci_low"] = np.nan
            result[f"{metric}_ci_high"] = np.nan
        return result
    pred = (scores >= threshold).astype(np.int32)
    samples: Dict[str, List[float]] = {
        metric: [] for metric in ["alarm_recall", "safe_false_alarm_rate", "balanced_accuracy", "f1"]
    }
    for _ in range(repeats):
        pos_idx = rng.choice(pos, size=len(pos), replace=True)
        neg_idx = rng.choice(neg, size=len(neg), replace=True)
        pos_pred = pred[pos_idx]
        neg_pred = pred[neg_idx]
        tp = int((pos_pred == 1).sum())
        fn = int((pos_pred == 0).sum())
        fp = int((neg_pred == 1).sum())
        tn = int((neg_pred == 0).sum())
        recall = tp / (tp + fn) if tp + fn else np.nan
        far = fp / (fp + tn) if fp + tn else np.nan
        ba = 0.5 * (recall + (1.0 - far)) if not np.isnan(recall) and not np.isnan(far) else np.nan
        f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
        samples["alarm_recall"].append(recall)
        samples["safe_false_alarm_rate"].append(far)
        samples["balanced_accuracy"].append(ba)
        samples["f1"].append(f1)
    for metric, values in samples.items():
        low, high = ci(np.asarray(values, dtype=np.float64))
        result[f"{metric}_ci_low"] = low
        result[f"{metric}_ci_high"] = high
    for metric in ["auroc", "auprc"]:
        result[f"{metric}_ci_low"] = np.nan
        result[f"{metric}_ci_high"] = np.nan
    return result


def fmt(value: object, digits: int = 3) -> str:
    try:
        if value is None or pd.isna(value):
            return ""
        return f"{float(value):.{digits}f}"
    except Exception:
        return str(value)


def ci_summary(row: Dict[str, object]) -> str:
    return (
        f"BA95 [{fmt(row.get('balanced_accuracy_ci_low'))}, {fmt(row.get('balanced_accuracy_ci_high'))}]; "
        f"R95 [{fmt(row.get('alarm_recall_ci_low'))}, {fmt(row.get('alarm_recall_ci_high'))}]; "
        f"FAR95 [{fmt(row.get('safe_false_alarm_rate_ci_low'))}, {fmt(row.get('safe_false_alarm_rate_ci_high'))}]"
    )


def run_dirs_for_prefix(run_root: Path, prefix: str) -> List[Path]:
    output = []
    for run_dir in sorted(run_root.glob(f"{prefix}_*_seed*")):
        name = run_dir.name.replace(f"{prefix}_", "")
        if "fewshot" in name or "ablation" in name:
            continue
        if (run_dir / "predictions.csv").exists():
            output.append(run_dir)
    return output


def make_bootstrap_ci(paths: Dict[str, str], run_prefix: str, repeats: int, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows: List[Dict[str, object]] = []
    for run_dir in run_dirs_for_prefix(Path(paths["runs_dir"]), run_prefix):
        method = method_name_from_run(run_prefix, run_dir)
        df = read_predictions(run_dir / "predictions.csv")
        stats = bootstrap_for_predictions(df, repeats, rng)
        rows.append({"Method": method, "Family": method_family(method), "Seed": seed_from_method(method), **stats})
    out = pd.DataFrame(rows)
    out_path = Path(paths["reports_dir"]) / "tables" / "table2_bootstrap_ci.csv"
    out.to_csv(out_path, index=False)
    return out


def update_table2(paths: Dict[str, str], run_prefix: str, ci_df: pd.DataFrame) -> pd.DataFrame:
    reports_dir = Path(paths["reports_dir"])
    table_path = reports_dir / "tables" / "table2_main_results.csv"
    table = pd.read_csv(table_path)
    ci_map = {row["Method"]: row for row in ci_df.to_dict(orient="records")}
    table["95CI"] = [ci_summary(ci_map.get(method, {})) if method in ci_map else "not-estimated" for method in table["Method"]]
    table.to_csv(table_path, index=False)
    csv_to_tex(table_path, Path(paths["root"]) / "paper" / "tables" / "table2_main_results.tex")
    return table


def aggregate_family(table: pd.DataFrame) -> pd.DataFrame:
    metrics = ["Alarm recall", "Safe false alarm rate", "Balanced accuracy", "F1", "AUROC", "AUPRC"]
    for metric in metrics:
        table[metric] = pd.to_numeric(table[metric], errors="coerce")
    table["Family"] = table["Method"].map(method_family)
    table["Seed"] = table["Method"].map(seed_from_method)
    return (
        table.groupby("Family", sort=False)
        .agg(
            rows=("Method", "count"),
            recall_mean=("Alarm recall", "mean"),
            recall_std=("Alarm recall", "std"),
            far_mean=("Safe false alarm rate", "mean"),
            far_std=("Safe false alarm rate", "std"),
            ba_mean=("Balanced accuracy", "mean"),
            ba_std=("Balanced accuracy", "std"),
            f1_mean=("F1", "mean"),
            auroc_mean=("AUROC", "mean"),
            auprc_mean=("AUPRC", "mean"),
        )
        .reset_index()
    )


def markdown_table(headers: List[str], rows: List[List[object]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(cell).replace("|", "\\|") for cell in row) + " |")
    return "\n".join(lines)


def paired_delta_table(table: pd.DataFrame) -> List[List[object]]:
    table = table.copy()
    table["Family"] = table["Method"].map(method_family)
    table["Seed"] = table["Method"].map(seed_from_method)
    metrics = ["Alarm recall", "Safe false alarm rate", "Balanced accuracy", "AUPRC"]
    for metric in metrics:
        table[metric] = pd.to_numeric(table[metric], errors="coerce")
    ours = table[table["Family"] == "Ours semantic-motion"][["Seed", *metrics]]
    rows: List[List[object]] = []
    for family in sorted(set(table["Family"]) - {"Ours semantic-motion"}):
        other = table[table["Family"] == family][["Seed", *metrics]]
        merged = ours.merge(other, on="Seed", suffixes=("_ours", "_other"))
        if merged.empty:
            continue
        d_recall = (merged["Alarm recall_ours"] - merged["Alarm recall_other"]).mean()
        d_far = (merged["Safe false alarm rate_ours"] - merged["Safe false alarm rate_other"]).mean()
        d_ba = (merged["Balanced accuracy_ours"] - merged["Balanced accuracy_other"]).mean()
        d_auprc = (merged["AUPRC_ours"] - merged["AUPRC_other"]).mean()
        better_ba = int((merged["Balanced accuracy_ours"] > merged["Balanced accuracy_other"]).sum())
        rows.append([family, len(merged), fmt(d_recall), fmt(d_far), fmt(d_ba), fmt(d_auprc), f"{better_ba}/{len(merged)}"])
    return sorted(rows, key=lambda row: float(row[4]) if row[4] else -999, reverse=True)


def write_framework_report(paths: Dict[str, str], run_prefix: str, table: pd.DataFrame, ci_df: pd.DataFrame) -> None:
    agg = aggregate_family(table)
    agg_rows = []
    for row in agg.to_dict(orient="records"):
        agg_rows.append(
            [
                row["Family"],
                int(row["rows"]),
                f"{fmt(row['recall_mean'])} +/- {fmt(row['recall_std'])}",
                f"{fmt(row['far_mean'])} +/- {fmt(row['far_std'])}",
                f"{fmt(row['ba_mean'])} +/- {fmt(row['ba_std'])}",
                fmt(row["auprc_mean"]),
            ]
        )
    rank = agg.sort_values(["ba_mean", "recall_mean", "far_mean"], ascending=[False, False, True])
    best = rank.iloc[0].to_dict() if not rank.empty else {}
    ours = agg[agg["Family"] == "Ours semantic-motion"]
    ours_row = ours.iloc[0].to_dict() if not ours.empty else {}
    delta_rows = paired_delta_table(table)
    conclusion = "not-determined"
    if best and ours_row:
        if best["Family"] == "Ours semantic-motion":
            conclusion = "Ours is best by mean balanced accuracy."
        else:
            conclusion = (
                f"Ours does not exceed the strongest existing method by mean balanced accuracy; "
                f"best is {best['Family']} with BA={fmt(best['ba_mean'])}, while Ours has BA={fmt(ours_row['ba_mean'])}."
            )
    lines = [
        "# Framework Comparison",
        "",
        f"- Run prefix: `{run_prefix}`",
        "- Comparison basis: event-level test predictions across seed0-4.",
        "- Safety priority: alarm recall, false alarm rate, balanced accuracy, AUPRC.",
        "",
        "## Conclusion",
        "",
        conclusion,
        "",
        "The proposed semantic-motion framework is competitive and has lower recall variance than ATL CNN1D in this run, but it does not strictly outperform the strongest ATL-only CNN1D baseline. It outperforms the temporal and FROG-transfer variants by mean balanced accuracy, while FROG SSL transfer does not provide a stable aggregate gain here.",
        "",
        "## Family Summary",
        "",
        markdown_table(
            ["Family", "Rows", "Alarm recall mean +/- std", "False alarm mean +/- std", "Balanced accuracy mean +/- std", "AUPRC mean"],
            agg_rows,
        ),
        "",
        "## Paired Seed Deltas: Ours Minus Comparator",
        "",
        markdown_table(
            ["Comparator", "Matched seeds", "Delta recall", "Delta false alarm", "Delta balanced accuracy", "Delta AUPRC", "Ours better BA"],
            delta_rows,
        ),
        "",
        "## Bootstrap CI Output",
        "",
        f"- Detailed CI table: `reports/tables/table2_bootstrap_ci.csv`",
        f"- Updated main table: `reports/tables/table2_main_results.csv`",
    ]
    out_path = Path(paths["reports_dir"]) / f"framework_comparison_{run_prefix}.md"
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote framework comparison: {out_path}")


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    run_prefix = args.run_prefix or newest_full_prefix(Path(paths["runs_dir"]))
    if not args.skip_baseline_rerun:
        collect_baselines(paths, run_prefix, args.seeds, args.config)
    run_command(
        [
            sys.executable,
            "-u",
            "scripts/41_make_acml_tables.py",
            "--paths",
            args.config,
            "--run-root",
            "runs",
            "--out",
            "reports/tables",
            "--run-prefix",
            run_prefix,
        ],
        Path(paths["root"]) / "logs" / f"43_{run_prefix}_tables.log",
    )
    ci_df = make_bootstrap_ci(paths, run_prefix, args.bootstrap, args.seed)
    table = update_table2(paths, run_prefix, ci_df)
    write_framework_report(paths, run_prefix, table, ci_df)
    print(f"Versioned baseline seeds and bootstrap CIs complete for {run_prefix}")
    print(f"Table 2 rows: {len(table)}")
    print(f"Bootstrap CI rows: {len(ci_df)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
