"""Build the K11-K18 ACML evidence package from completed artifacts."""

from __future__ import annotations

import argparse
import csv
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import append_status, ensure_dir, fnum, inum, markdown_table, read_csv, read_yaml, write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate K11-K18 ACML evidence package.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--smoke", action="store_true", help="Generate package from current artifacts with a smoke suffix.")
    return parser.parse_args()


def mean(values: Sequence[float]) -> float:
    values = [float(value) for value in values if value is not None and not math.isnan(float(value))]
    return float(sum(values) / len(values)) if values else 0.0


def stdev(values: Sequence[float]) -> float:
    values = [float(value) for value in values if value is not None and not math.isnan(float(value))]
    return float(statistics.stdev(values)) if len(values) >= 2 else 0.0


def fmt(value: object, digits: int = 6) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, str):
        return value
    return f"{float(value):.{digits}f}"


def add_source(rows: List[Dict[str, object]], source: str) -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    for row in rows:
        item = dict(row)
        item["source_table"] = source
        out.append(item)
    return out


def read_required(path: Path) -> List[Dict[str, str]]:
    rows = read_csv(path)
    return rows


def unique_events(index_rows: List[Dict[str, str]]) -> List[Dict[str, str]]:
    seen = set()
    out: List[Dict[str, str]] = []
    for row in index_rows:
        event_id = str(row.get("event_id", ""))
        if not event_id or event_id in seen:
            continue
        seen.add(event_id)
        out.append(row)
    return out


def table1_dataset(index_rows: List[Dict[str, str]], previous_table: List[Dict[str, str]]) -> List[Dict[str, object]]:
    events = unique_events(index_rows)
    rows: List[Dict[str, object]] = []
    for label_id, class_name in [(1, "alarm"), (0, "safe")]:
        class_events = [row for row in events if inum(row.get("label_id")) == label_id]
        frames = [fnum(row.get("source_frames")) for row in class_events]
        rows.append(
            {
                "dataset": "ATL saliency_k8 event index",
                "class": class_name,
                "events": len(class_events),
                "total_source_frames": int(sum(frames)),
                "mean_source_frames": fmt(mean(frames), 3),
                "keyframes_per_event": 8,
                "num_bins": 720,
                "source_table": "processed/ablation_indices/atl_keyframe_index_saliency_k8.csv",
            }
        )
    frog = [row for row in previous_table if str(row.get("Dataset", "")).lower().startswith("frog")]
    for row in frog:
        rows.append(
            {
                "dataset": row.get("Dataset", "FROG full"),
                "class": row.get("Class", "unlabeled"),
                "events": row.get("Events", ""),
                "total_source_frames": row.get("Frames", ""),
                "mean_source_frames": row.get("Mean frames per event", ""),
                "keyframes_per_event": "",
                "num_bins": "",
                "source_table": "reports/tables/table1_dataset.csv",
            }
        )
    return rows


def family_name(method: str) -> str:
    if "_seed" in method:
        return method.rsplit("_seed", 1)[0]
    return method


def table2_context(main_rows: List[Dict[str, str]]) -> List[Dict[str, object]]:
    grouped: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for row in main_rows:
        grouped[family_name(str(row.get("Method", "")))].append(row)
    out: List[Dict[str, object]] = []
    for family, rows in sorted(grouped.items()):
        recalls = [fnum(row.get("Alarm recall")) for row in rows]
        fars = [fnum(row.get("Safe false alarm rate")) for row in rows]
        bas = [fnum(row.get("Balanced accuracy")) for row in rows]
        f1s = [fnum(row.get("F1")) for row in rows]
        auprcs = [fnum(row.get("AUPRC")) for row in rows]
        out.append(
            {
                "method_family": family,
                "seeds_or_rows": len(rows),
                "mean_alarm_recall": fmt(mean(recalls)),
                "mean_safe_false_alarm_rate": fmt(mean(fars)),
                "mean_balanced_accuracy": fmt(mean(bas)),
                "std_balanced_accuracy": fmt(stdev(bas)),
                "mean_f1": fmt(mean(f1s)),
                "mean_auprc": fmt(mean(auprcs)),
                "source_table": "reports/tables/table2_main_results.csv",
            }
        )
    return out


def select_fields(rows: List[Dict[str, str]], fields: Sequence[str], source: str, predicate=None) -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    for row in rows:
        if predicate is not None and not predicate(row):
            continue
        item = {field: row.get(field, "") for field in fields}
        item["source_table"] = source
        out.append(item)
    return out


def write_table(path: Path, rows: List[Dict[str, object]]) -> None:
    if rows:
        fields = list(rows[0].keys())
    else:
        fields = ["status"]
        rows = [{"status": "missing"}]
    write_csv(path, rows, fields)


def tex_escape(value: object) -> str:
    text = str(value)
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def csv_to_tex(csv_path: Path, tex_path: Path, caption: str, label: str, max_rows: int = 30) -> None:
    rows = read_csv(csv_path)
    ensure_dir(tex_path.parent)
    if not rows:
        tex_path.write_text("% Missing table\n", encoding="utf-8")
        return
    fields = list(rows[0].keys())
    display = rows[:max_rows]
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\scriptsize",
        r"\begin{tabular}{" + "l" * len(fields) + "}",
        r"\toprule",
        " & ".join(tex_escape(field) for field in fields) + r" \\",
        r"\midrule",
    ]
    for row in display:
        lines.append(" & ".join(tex_escape(row.get(field, "")) for field in fields) + r" \\")
    lines.extend(
        [
            r"\bottomrule",
            r"\end{tabular}",
            rf"\caption{{{tex_escape(caption)}}}",
            rf"\label{{{tex_escape(label)}}}",
            r"\end{table}",
            "",
        ]
    )
    tex_path.write_text("\n".join(lines), encoding="utf-8")


def import_matplotlib():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def save_flow_figure(path: Path) -> None:
    plt = import_matplotlib()
    ensure_dir(path.parent)
    fig, ax = plt.subplots(figsize=(8.0, 3.2))
    ax.axis("off")
    labels = [
        "ATL raw events\nalarm/safe",
        "saliency_k8\nkeyframes",
        "TCN event\nclassifier",
        "K14 layered\npolicy",
        "K17 ONNX\nartifacts",
    ]
    xs = [0.08, 0.29, 0.50, 0.70, 0.90]
    for idx, (x, label) in enumerate(zip(xs, labels)):
        ax.text(x, 0.55, label, ha="center", va="center", bbox=dict(boxstyle="round,pad=0.35", fc="#eef4fb", ec="#3b6ea8"))
        if idx < len(xs) - 1:
            ax.annotate("", xy=(xs[idx + 1] - 0.08, 0.55), xytext=(x + 0.08, 0.55), arrowprops=dict(arrowstyle="->", lw=1.5))
    ax.text(0.5, 0.12, "Evidence boundary: offline LOAO and CPU artifact benchmark; no field 0.001 or replay/live equivalence claim.", ha="center", va="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def save_bar(path: Path, labels: List[str], values: List[float], title: str, ylabel: str) -> None:
    plt = import_matplotlib()
    ensure_dir(path.parent)
    fig, ax = plt.subplots(figsize=(max(5.2, len(labels) * 0.9), 3.6))
    ax.bar(labels, values, color="#3b6ea8")
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.25)
    for tick in ax.get_xticklabels():
        tick.set_rotation(25)
        tick.set_ha("right")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def save_dual_bar(path: Path, labels: List[str], left: List[float], right: List[float], title: str, left_label: str, right_label: str) -> None:
    plt = import_matplotlib()
    ensure_dir(path.parent)
    x = np.arange(len(labels))
    width = 0.38
    fig, ax = plt.subplots(figsize=(max(6.0, len(labels) * 0.95), 3.8))
    ax.bar(x - width / 2, left, width, label=left_label, color="#3b6ea8")
    ax.bar(x + width / 2, right, width, label=right_label, color="#d45c4f")
    ax.set_title(title)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=25, ha="right")
    ax.set_ylim(0, max(1.0, max(left + right + [0.0]) * 1.15))
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def save_figures(figures_dir: Path, tables_dir: Path) -> List[Dict[str, object]]:
    import numpy as np

    outputs: List[Dict[str, object]] = []
    def record(name: str) -> None:
        path = figures_dir / name
        outputs.append({"figure": name, "path": str(path), "exists": "yes" if path.exists() else "no"})

    save_flow_figure(figures_dir / "fig1_system_overview.pdf")
    record("fig1_system_overview.pdf")

    dataset = read_csv(tables_dir / "table1_dataset_updated.csv")
    labels = [row.get("class", "") for row in dataset if row.get("events") not in {"", None}]
    values = [fnum(row.get("events")) for row in dataset if row.get("events") not in {"", None}]
    save_bar(figures_dir / "fig2_data_protocol.pdf", labels, values, "Dataset event counts", "events")
    record("fig2_data_protocol.pdf")

    k11 = read_csv(tables_dir / "table3_k11_saliency_loao_main.csv")
    save_bar(
        figures_dir / "fig3_k11_alarm_score_heatmap.pdf",
        [row.get("model", "") + "_s" + row.get("seed", "") for row in k11],
        [fnum(row.get("p0_score")) for row in k11],
        "K11 P0 scores by model/seed",
        "P0 score",
    )
    record("fig3_k11_alarm_score_heatmap.pdf")

    k14_recall = read_csv(tables_dir / "table_k14_recall1_thresholds.csv")
    save_dual_bar(
        figures_dir / "fig4_k11_recall_far_curve.pdf",
        [row.get("variant", "") for row in k14_recall],
        [fnum(row.get("alarm_recall")) for row in k14_recall],
        [fnum(row.get("safe_false_alarm_rate")) for row in k14_recall],
        "Recall-1 operating points",
        "alarm recall",
        "safe FAR",
    )
    record("fig4_k11_recall_far_curve.pdf")

    k12 = read_csv(tables_dir / "table4_k12_keyframe_ablation.csv")
    save_dual_bar(
        figures_dir / "fig5_k12_keyframe_ablation.pdf",
        [row.get("variant", "") for row in k12],
        [fnum(row.get("alarm_recall")) for row in k12],
        [fnum(row.get("safe_false_alarm_rate")) for row in k12],
        "K12 keyframe ablation",
        "alarm recall",
        "safe FAR",
    )
    record("fig5_k12_keyframe_ablation.pdf")

    k13 = read_csv(tables_dir / "table5_k13_semantic_aux_ablation.csv")
    save_dual_bar(
        figures_dir / "fig6_k13_semantic_aux_ablation.pdf",
        [row.get("semantic_variant", "") for row in k13],
        [fnum(row.get("alarm_recall")) for row in k13],
        [fnum(row.get("safe_false_alarm_rate")) for row in k13],
        "K13 semantic auxiliary ablation",
        "alarm recall",
        "safe FAR",
    )
    record("fig6_k13_semantic_aux_ablation.pdf")

    k14 = read_csv(tables_dir / "table6_k14_risk_operating_policy.csv")
    save_dual_bar(
        figures_dir / "fig7_k14_layered_policy.pdf",
        [row.get("policy", "") for row in k14],
        [fnum(row.get("notification_recall")) for row in k14],
        [fnum(row.get("false_notification_rate")) for row in k14],
        "K14 saliency_k8 policies",
        "notify recall",
        "false notification rate",
    )
    record("fig7_k14_layered_policy.pdf")

    k15 = [row for row in read_csv(tables_dir / "table7_k15_robustness.csv") if row.get("policy") == "recall1"]
    labels8 = [f"r{row.get('range_noise_std')}/b{row.get('beam_dropout_rate')}/f{row.get('frame_dropout_rate')}" for row in k15[:14]]
    save_dual_bar(
        figures_dir / "fig8_k15_robustness.pdf",
        labels8,
        [fnum(row.get("alarm_recall_mean")) for row in k15[:14]],
        [fnum(row.get("safe_false_alarm_rate_mean")) for row in k15[:14]],
        "K15 recall1 perturbation stress",
        "alarm recall",
        "safe FAR",
    )
    record("fig8_k15_robustness.pdf")

    k17 = [row for row in read_csv(tables_dir / "table9_k17_deployment.csv") if row.get("status") == "measured"]
    save_bar(
        figures_dir / "fig9_k17_deployment_latency.pdf",
        [row.get("artifact", "") for row in k17],
        [fnum(row.get("latency_p50_ms")) for row in k17],
        "K17 measured CPU p50 latency",
        "p50 ms",
    )
    record("fig9_k17_deployment_latency.pdf")
    return outputs


def claim_rows() -> List[Dict[str, object]]:
    return [
        {"claim": "saliency_k8 recovers P0 under full LOAO K12", "status": "supported", "evidence": "table4_k12_keyframe_ablation.csv"},
        {"claim": "K14 layered policy preserves notification recall with lower false-stop operating point", "status": "supported_development", "evidence": "table6_k14_risk_operating_policy.csv"},
        {"claim": "current semantic auxiliary labels cause saliency_k8 gain", "status": "not_supported", "evidence": "table5_k13_semantic_aux_ablation.csv"},
        {"claim": "model is robust to perturbations", "status": "not_supported", "evidence": "table7_k15_robustness.csv"},
        {"claim": "few-shot training is stable enough to replace full LOAO evidence", "status": "not_supported", "evidence": "table8_k16_fewshot.csv"},
        {"claim": "ONNX FP32 CPU latency and size are reportable", "status": "supported", "evidence": "table9_k17_deployment.csv"},
        {"claim": "ONNX INT8 QLinear CPU latency is reportable for this run", "status": "supported", "evidence": "table9_k17_deployment.csv"},
        {"claim": "FP16 speedup is reportable", "status": "not_supported", "evidence": "table9_k17_deployment.csv"},
        {"claim": "field-certified 0.001 false-alarm risk", "status": "not_supported", "evidence": "no field trial; exact risk bounds only"},
        {"claim": "replay/live equivalence", "status": "not_supported", "evidence": "domain-gap protocol only"},
    ]


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    reports_dir = Path(str(paths.get("reports_dir", "reports")))
    tables_dir = Path(str(paths.get("tables_dir", "reports/tables")))
    figures_dir = Path(str(paths.get("figures_dir", "paper/figures")))
    paper_tables = ensure_dir(ROOT / "paper" / "tables")
    ensure_dir(tables_dir)

    index_rows = read_csv("processed/ablation_indices/atl_keyframe_index_saliency_k8.csv")
    table_specs: List[tuple[str, List[Dict[str, object]], str, str]] = []
    table_specs.append(("table1_dataset_updated.csv", table1_dataset(index_rows, read_csv(tables_dir / "table1_dataset.csv")), "Dataset and keyframe protocol", "tab:dataset"))
    table_specs.append(("table2_original_full_run_context.csv", table2_context(read_csv(tables_dir / "table2_main_results.csv")), "Original full-run context", "tab:context"))
    table_specs.append(("table3_k11_saliency_loao_main.csv", add_source(read_csv(tables_dir / "table_k11_saliency_loao_summary.csv"), "reports/tables/table_k11_saliency_loao_summary.csv"), "K11 saliency LOAO main", "tab:k11"))
    table_specs.append(("table4_k12_keyframe_ablation.csv", add_source(read_csv(tables_dir / "table_k12_keyframe_ablation_summary.csv"), "reports/tables/table_k12_keyframe_ablation_summary.csv"), "K12 keyframe ablation", "tab:k12"))
    table_specs.append(("table5_k13_semantic_aux_ablation.csv", add_source(read_csv(tables_dir / "table_k13_semantic_aux_ablation_summary.csv"), "reports/tables/table_k13_semantic_aux_ablation_summary.csv"), "K13 semantic auxiliary ablation", "tab:k13"))
    table_specs.append(
        (
            "table6_k14_risk_operating_policy.csv",
            add_source([row for row in read_csv(tables_dir / "table_k14_layered_policy.csv") if row.get("variant") == "saliency_k8"], "reports/tables/table_k14_layered_policy.csv"),
            "K14 risk-controlled operating policy",
            "tab:k14",
        )
    )
    table_specs.append(("table7_k15_robustness.csv", add_source(read_csv(tables_dir / "table_k15_robustness.csv"), "reports/tables/table_k15_robustness.csv"), "K15 robustness stress", "tab:k15"))
    table_specs.append(("table8_k16_fewshot.csv", add_source(read_csv(tables_dir / "table_k16_fewshot_summary.csv"), "reports/tables/table_k16_fewshot_summary.csv"), "K16 few-shot supplementary validation", "tab:k16"))
    table_specs.append(("table9_k17_deployment.csv", add_source(read_csv(tables_dir / "table_k17_deployment_saliency_tcn.csv"), "reports/tables/table_k17_deployment_saliency_tcn.csv"), "K17 deployment artifacts", "tab:k17"))

    manifest_rows: List[Dict[str, object]] = []
    for csv_name, rows, caption, label in table_specs:
        csv_path = tables_dir / csv_name
        write_table(csv_path, rows)
        tex_name = csv_path.with_suffix(".tex").name
        csv_to_tex(csv_path, paper_tables / tex_name, caption, label)
        manifest_rows.append(
            {
                "artifact": csv_name,
                "rows": len(rows),
                "tex": str(paper_tables / tex_name),
                "caption": caption,
                "status": "ok" if rows else "missing",
            }
        )

    claims = claim_rows()
    write_csv(tables_dir / "table_k18_claim_checklist.csv", claims, ["claim", "status", "evidence"])
    csv_to_tex(tables_dir / "table_k18_claim_checklist.csv", paper_tables / "table10_claim_checklist.tex", "Claim boundary checklist", "tab:claims", max_rows=50)
    figures = save_figures(figures_dir, tables_dir)
    write_csv(tables_dir / "table_k18_evidence_manifest.csv", manifest_rows, ["artifact", "rows", "tex", "caption", "status"])
    write_csv(tables_dir / "table_k18_figure_manifest.csv", figures, ["figure", "path", "exists"])

    package_lines = [
        "# K11-K18 ACML Evidence Package",
        "",
        "## Executive Summary",
        "",
        "- Primary supported result: saliency-guided k=8 keyframes with TCN recover the hard P0 alarm in K12 full LOAO and support a K14 risk-controlled operating policy.",
        "- Semantic auxiliary labels remain audit/interpretability evidence; current controls do not support a causal semantic-supervision claim.",
        "- K15 exposes perturbation fragility, so robustness and field-certification claims are not supported.",
        "- K16 few-shot results are supplementary and unstable at the default threshold.",
        "- K17 supports measured ONNX FP32 and ONNX INT8 QLinear CPU artifact latency for the selected saliency_k8 TCN source run; FP16 remains unsupported in this environment.",
        "",
        "## Canonical Tables",
        "",
        markdown_table(["artifact", "rows", "status", "caption"], [[row["artifact"], row["rows"], row["status"], row["caption"]] for row in manifest_rows]),
        "",
        "## Canonical Figures",
        "",
        markdown_table(["figure", "exists"], [[row["figure"], row["exists"]] for row in figures]),
        "",
        "## Claim Boundary Checklist",
        "",
        markdown_table(["claim", "status", "evidence"], [[row["claim"], row["status"], row["evidence"]] for row in claims]),
        "",
        "## Next Writing Use",
        "",
        "- Use `reports/tables/table3_k11_saliency_loao_main.csv` through `table9_k17_deployment.csv` as the main result tables.",
        "- Use `paper/tables/*.tex` for manuscript table drafts.",
        "- Use `paper/figures/fig1_system_overview.pdf` through `fig9_k17_deployment_latency.pdf` as draft figure placeholders/source figures.",
        "- Keep the unsupported claims out of the abstract and conclusion.",
        "",
    ]
    package_path = reports_dir / "k11_k18_acml_evidence_package.md"
    write_text(package_path, "\n".join(package_lines))
    append_status(f"K18 ACML evidence package generated: {package_path}")
    print(f"Wrote {package_path}")
    print(f"Wrote {tables_dir / 'table_k18_evidence_manifest.csv'}")
    print(f"Wrote {tables_dir / 'table_k18_claim_checklist.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
