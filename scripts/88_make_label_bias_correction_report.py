"""Write a label-scope and bias-correction audit report for the ATL study."""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create label-scope and bias-correction audit reports.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--run-prefix", default="acml_full_20260626_102640", help="Full run prefix.")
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


def read_csv(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def read_jsonl(path: Path) -> List[Dict[str, object]]:
    if not path.exists():
        return []
    rows: List[Dict[str, object]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def mean(values: Iterable[float]) -> float:
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def strip_seed(method: str) -> str:
    return re.sub(r"_seed\d+$", "", method)


def md_table(headers: Iterable[str], rows: Iterable[Iterable[object]]) -> str:
    def clean(value: object) -> str:
        return str(value).replace("\n", " ").replace("|", "\\|")

    headers = list(headers)
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(clean(value) for value in row) + " |")
    return "\n".join(lines)


def format_counter(counter: Counter) -> List[tuple]:
    return [(key, counter[key]) for key in sorted(counter)]


def summarize_table2(rows: List[Dict[str, str]]) -> List[tuple]:
    grouped: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
    for row in rows:
        method = strip_seed(row.get("Method", ""))
        if not method:
            continue
        for metric in ["Alarm recall", "Safe false alarm rate", "Balanced accuracy", "AUPRC"]:
            try:
                grouped[method][metric].append(float(row.get(metric, "")))
            except ValueError:
                pass
    order = [
        "cnn1d",
        "ours_sem_motion",
        "cnn_tcn",
        "cnn_transformer",
        "frog_ssl_cnn1d",
        "Classical RF",
        "Rule baseline",
    ]
    rows_out: List[tuple] = []
    for method in order:
        metrics = grouped.get(method)
        if not metrics:
            continue
        rows_out.append(
            (
                method,
                f"{mean(metrics['Alarm recall']):.3f}",
                f"{mean(metrics['Safe false alarm rate']):.3f}",
                f"{mean(metrics['Balanced accuracy']):.3f}",
                f"{mean(metrics['AUPRC']):.3f}",
            )
        )
    return rows_out


def summarize_leakage(rows: List[Dict[str, str]]) -> List[tuple]:
    grouped: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
    for row in rows:
        model = row.get("model", "")
        if not model:
            continue
        for metric in ["alarm_recall", "safe_false_alarm_rate", "balanced_accuracy", "auprc"]:
            try:
                grouped[model][metric].append(float(row.get(metric, "")))
            except ValueError:
                pass
    return [
        (
            model,
            f"{mean(metrics['alarm_recall']):.3f}",
            f"{mean(metrics['safe_false_alarm_rate']):.3f}",
            f"{mean(metrics['balanced_accuracy']):.3f}",
            f"{mean(metrics['auprc']):.3f}",
        )
        for model, metrics in sorted(grouped.items())
    ]


def count_completed_gold(tasks: List[Dict[str, object]]) -> int:
    completed = 0
    for task in tasks:
        if bool(task.get("completed")) or bool(task.get("labels_complete")) or bool(task.get("gold_labels")):
            completed += 1
    return completed


def duplicate_keyframe_rows(index_rows: List[Dict[str, str]]) -> List[tuple]:
    out: List[tuple] = []
    for row in index_rows:
        indices = [int(value) for value in row.get("source_frame_indices", "").split(";") if value]
        if len(set(indices)) < len(indices):
            out.append(
                (
                    row.get("event_id", ""),
                    row.get("class_label", ""),
                    row.get("source_frames", ""),
                    ";".join(str(value) for value in indices),
                    len(set(indices)),
                )
            )
    return out


def build_report(paths: Dict[str, str], run_prefix: str) -> str:
    root = Path(paths.get("root", "."))
    processed_dir = Path(paths["processed_dir"])
    reports_dir = Path(paths["reports_dir"])
    labels_dir = Path(paths["labels_dir"])
    atl_index = read_csv(processed_dir / "atl_index.csv")
    keyframe_index = read_csv(processed_dir / "atl_keyframe_index.csv")
    pseudo_quality = read_csv(reports_dir / "tables" / "table_pseudo_label_quality.csv")
    gold_tasks = read_jsonl(labels_dir / "gold_label_tasks.jsonl")
    table2 = read_csv(reports_dir / "tables" / "table2_main_results.csv")
    leakage = read_csv(reports_dir / "tables" / "table_event_length_leakage.csv")

    atl_counts = Counter(row.get("class_label", "") for row in atl_index)
    key_counts = Counter(row.get("class_label", "") for row in keyframe_index)
    mode_counts = Counter(row.get("selection_mode", "") for row in keyframe_index)
    gold_task_counts = Counter(str(row.get("class_label", "")) for row in gold_tasks)
    gold_event_classes: Dict[str, str] = {}
    for row in gold_tasks:
        event_id = str(row.get("event_id", ""))
        if event_id:
            gold_event_classes[event_id] = str(row.get("class_label", ""))
    gold_event_counts = Counter(gold_event_classes.values())
    duplicates = duplicate_keyframe_rows(keyframe_index)
    unique_source_frames = 0
    for row in keyframe_index:
        indices = [int(value) for value in row.get("source_frame_indices", "").split(";") if value]
        unique_source_frames += len(set(indices))

    pseudo_rows_total = sum(int(float(row.get("count", 0) or 0)) for row in pseudo_quality)
    high_conf_total = sum(int(float(row.get("high_confidence_count", 0) or 0)) for row in pseudo_quality)
    completed_gold = count_completed_gold(gold_tasks)

    label_rows = []
    for row in pseudo_quality:
        label_rows.append(
            (
                row.get("label", ""),
                row.get("count", ""),
                f"{float(row.get('coverage_fraction', 0.0)):.3f}",
                f"{float(row.get('mean_confidence', 0.0)):.3f}",
                row.get("high_confidence_count", ""),
                row.get("gold_matched_count", ""),
            )
        )

    full_report = "\n".join(
        [
            "# 标注层级纠偏与实验偏差审计",
            "",
            "## 结论摘要",
            "",
            "用户判断是正确的：本项目的事件级 `alarm/safe` 类别已经由人工按文件夹完成标注，并且既有全量训练、划分和主表评估使用的正是这套事件级标签。之前报告里 `gold labels=0` 的含义不是缺少 `alarm/safe` 分类标签，而是缺少 `container/chassis/wheel/ground/gap/noise/unknown` 这些 beam/span 级语义人工金标准。",
            "",
            "因此，既有主实验不存在“分类标签缺失导致训练目标错误”的偏差；需要纠正的是报告术语和语义证据边界。真正需要严肃处理的实验偏差是事件长度泄漏、物理高度未解析、语义伪标签尚未人工验证，以及每个 seed 测试集中 alarm 事件数只有 3 个带来的高方差。",
            "",
            "## 标注层级",
            "",
            md_table(
                ["层级", "当前状态", "用途", "是否已人工确定"],
                [
                    ("事件级类别", "`alarm` / `safe`", "监督训练、划分、主指标评估", "是，来自 `data/port_atl/anonymized_events/alarm` 与 `safe` 文件夹"),
                    ("语义 beam/span", "`container/chassis/wheel/ground/gap/noise/unknown`", "解释性、弱语义分支、gold 子集验证", "否，当前为伪标签与待标注任务"),
                ],
            ),
            "",
            "## 数据与 keyframe 覆盖",
            "",
            md_table(["项目", "结果"], [
                ("processed/atl_index.csv 事件数", len(atl_index)),
                ("事件级类别计数", dict(atl_counts)),
                ("processed/atl_keyframe_index.csv 事件数", len(keyframe_index)),
                ("keyframe 类别计数", dict(key_counts)),
                ("selection_mode", dict(mode_counts)),
                ("理论 keyframes", len(keyframe_index) * 5),
                ("unique source frames", unique_source_frames),
                ("重复 keyframe 事件数", len(duplicates)),
            ]),
            "",
            "重复 keyframe 来自 6 个只有 1 帧的 safe 事件，5 个 normalized progress 采样点会映射到同一帧。这不是事件缺失，但在后续 fixed-keyframe 训练中应记录为低信息量样本。",
            "",
            "## 全量 J3 语义伪标签结果",
            "",
            md_table(["项目", "结果"], [
                ("pseudo label rows", pseudo_rows_total),
                ("事件覆盖", len(keyframe_index)),
                ("每事件 keyframes", 5),
                ("高置信伪标签总数", high_conf_total),
                ("gold-label 任务数", len(gold_tasks)),
                ("gold-label 事件构成", dict(gold_event_counts)),
                ("gold-label 任务构成", dict(gold_task_counts)),
                ("已完成语义 gold 任务", completed_gold),
            ]),
            "",
            md_table(["Label", "Count", "Coverage", "Mean confidence", "High confidence", "Gold matched"], label_rows),
            "",
            "当前可较放心使用的是 `gap/noise` 这类基于无效距离和局部突变的弱标签；`container/chassis/ground/wheel` 仍主要依赖 beam 位置和平滑性启发式，必须写成弱语义证据，不能写成人工语义分割结果。",
            "",
            "## 既有主实验是否被本次纠偏推翻",
            "",
            "没有被推翻。主表的二分类训练目标是事件级 `alarm/safe`，这套标签已经存在且统计一致。纠偏后的解释是：主表能支持事件级 ATL 检测比较，但不能单独支持“语义分割已经人工验证”或“semantic-motion 的提升来自可靠语义标签”的强结论。",
            "",
            md_table(["方法", "Alarm recall", "Safe FAR", "BA", "AUPRC"], summarize_table2(table2)),
            "",
            "当前 full 结果仍显示 `cnn1d` 是最强均值 BA/AUPRC 基线，`ours_sem_motion` 与其非常接近但没有超过它。因此不能声称新框架在全量主表上优于所有现有方法；更稳妥的主张是新框架在事件级检测上有竞争力，并提供了后续安全融合、可解释性和固定 keyframe 控制实验的研究路径。",
            "",
            "## 真正需要纠正的偏差",
            "",
            md_table(["偏差来源", "证据", "处理方式"], [
                ("事件长度泄漏", "metadata-only/frames-only 分类器接近强模型表现", "用 fixed-keyframe 数据重新训练和评估"),
                ("高度字段未恢复", "当前高度仍用 normalized progress fallback", "等待人工或厂商校准，检测高度延迟暂不声明"),
                ("语义 gold 缺失", "315 个 beam/span 任务已导出但 0 个完成", "人工完成子集后重跑 pseudo-vs-gold 质量评估"),
                ("小样本 alarm 测试", "每 seed test 只有 3 个 alarm", "报告 bootstrap/exact bounds，并增加 leave-one-alarm-out 审计"),
            ]),
            "",
            md_table(["长度泄漏模型", "Alarm recall", "Safe FAR", "BA", "AUPRC"], summarize_leakage(leakage)),
            "",
            "## 后续研究步骤",
            "",
            "1. 在 `labels/gold_label_tasks.jsonl` 中完成最小语义 gold 子集，优先所有 alarm keyframes 与 hard-safe keyframes 的 gap/container/chassis/unknown 边界。",
            "2. 重跑 `scripts/66_validate_pseudo_labels.py`，得到 pseudo-vs-gold 语义准确率；若准确率不足，只保留 gap/noise 或高置信标签用于解释。",
            "3. 基于 `processed/atl_keyframe_tensors` 做 fixed-keyframe 训练/评估，检验 CNN1D 与 semantic-motion 在控制事件长度后是否仍优于长度泄漏基线。",
            "4. 继续 J5 full 5-seed 安全融合，但报告为开发集/测试集上的 operating point，不把当前数据写成千分之一现场风险认证。",
            "5. 更新 data card 与 paper claim checklist，把 `alarm/safe 标签已人工确定` 和 `语义 gold 标签未完成` 分开列出。",
            "",
            "## 相关产物",
            "",
            f"- 项目根目录: `{root}`",
            "- `processed/atl_keyframe_index.csv`",
            "- `labels/pseudo_labels.jsonl`",
            "- `labels/gold_label_tasks.jsonl`",
            "- `reports/pseudo_label_quality.md`",
            "- `reports/gold_label_task_summary.md`",
            "- `reports/event_length_leakage_audit.md`",
            f"- full run: `{run_prefix}`",
            "",
        ]
    )
    return full_report


def build_semantic_report(paths: Dict[str, str], run_prefix: str) -> str:
    processed_dir = Path(paths["processed_dir"])
    reports_dir = Path(paths["reports_dir"])
    labels_dir = Path(paths["labels_dir"])
    keyframe_index = read_csv(processed_dir / "atl_keyframe_index.csv")
    pseudo_quality = read_csv(reports_dir / "tables" / "table_pseudo_label_quality.csv")
    gold_tasks = read_jsonl(labels_dir / "gold_label_tasks.jsonl")
    key_counts = Counter(row.get("class_label", "") for row in keyframe_index)
    mode_counts = Counter(row.get("selection_mode", "") for row in keyframe_index)
    gold_task_counts = Counter(str(row.get("class_label", "")) for row in gold_tasks)
    gold_event_classes: Dict[str, str] = {}
    for row in gold_tasks:
        event_id = str(row.get("event_id", ""))
        if event_id:
            gold_event_classes[event_id] = str(row.get("class_label", ""))
    gold_event_counts = Counter(gold_event_classes.values())
    completed_gold = count_completed_gold(gold_tasks)
    pseudo_rows_total = sum(int(float(row.get("count", 0) or 0)) for row in pseudo_quality)

    label_rows = [
        (
            row.get("label", ""),
            row.get("count", ""),
            f"{float(row.get('coverage_fraction', 0.0)):.3f}",
            f"{float(row.get('mean_confidence', 0.0)):.3f}",
            row.get("high_confidence_count", ""),
        )
        for row in pseudo_quality
    ]
    return "\n".join(
        [
            "# 弱语义标签与 Gold Set 后续研究分析",
            "",
            "## 当前完成情况",
            "",
            "这里的 `gold set` 特指 beam/span 级语义 gold set，不是 `alarm/safe` 事件级标签。事件级 `alarm/safe` 标签已经由文件夹人工分类确定，并已用于既有监督训练和评估。",
            "",
            md_table(["项目", "结果"], [
                ("keyframe events", len(keyframe_index)),
                ("keyframe event classes", dict(key_counts)),
                ("selection modes", dict(mode_counts)),
                ("keyframes", len(keyframe_index) * 5),
                ("beams per keyframe", 720),
                ("pseudo label rows", pseudo_rows_total),
                ("gold-label events", dict(gold_event_counts)),
                ("gold-label tasks", len(gold_tasks)),
                ("gold-label task classes", dict(gold_task_counts)),
                ("completed semantic gold tasks", completed_gold),
                ("validation status", "coverage/confidence only"),
            ]),
            "",
            "由于 `atl_heights_v2.csv` 仍未恢复有效物理高度，当前 keyframe 全部来自 normalized progress 0/25/50/75/100% fallback，而不是 0/300/500/650/800 mm 高度点。",
            "",
            "## 弱语义标签分布",
            "",
            md_table(["Label", "Count", "Coverage", "Mean confidence", "High-confidence count"], label_rows),
            "",
            "## 研究含义",
            "",
            "弱语义标签可以用于解释性可视化、gold 任务优先级排序、failure case 分析，以及带明确 provenance 的弱语义实验。当前最可靠的弱标签是 `gap/noise`；`container/chassis/ground/wheel` 仍需人工 gold 验证。",
            "",
            "暂时不能支持的强结论包括：人工语义分割已完成、container/chassis/wheel/ground 标签已准确验证、semantic-motion 的效果已经由 gold 语义证据证明。",
            "",
            "## 后续顺序",
            "",
            "1. 完成 `labels/gold_label_tasks.jsonl` 中的最小语义 gold 子集。",
            "2. 重跑 `scripts/66_validate_pseudo_labels.py` 获得 pseudo-vs-gold 准确率。",
            "3. 在 fixed-keyframe 数据上做 CNN/semantic-motion 控制实验，检验是否仍能超过长度泄漏基线。",
            "4. 若语义 gold 准确率不足，只保留 gap/noise 或高置信伪标签作为解释证据。",
            "",
            f"当前 full run anchor: `{run_prefix}`",
            "",
        ]
    )


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    reports_dir = Path(paths["reports_dir"])
    reports_dir.mkdir(parents=True, exist_ok=True)
    audit_path = reports_dir / "label_annotation_bias_correction_audit.md"
    semantic_path = reports_dir / "semantic_label_research_analysis.md"
    audit_path.write_text(build_report(paths, args.run_prefix), encoding="utf-8")
    semantic_path.write_text(build_semantic_report(paths, args.run_prefix), encoding="utf-8")
    print(f"Wrote {audit_path}")
    print(f"Wrote {semantic_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
