"""Layered safety-fusion policies for ATL predictions."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


POLICIES = [
    "cnn1d_only",
    "semantic_motion_only",
    "rule_only",
    "cnn1d_or_rule",
    "cnn1d_or_semantic_motion",
    "cnn1d_or_semantic_motion_or_rule",
    "low_cnn1d_semantic_motion_confirmation",
    "low_cnn1d_rule_confirmation",
]


@dataclass
class EventScores:
    event_id: str
    split: str
    class_label: str
    label_id: int
    cnn1d_score: float
    semantic_motion_score: float
    rule_score: float
    height_quality: str
    pointcloud_quality: str
    pseudo_semantic_confidence: float


def read_prediction_csv(path: Path) -> Dict[str, Dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return {row["event_id"]: row for row in csv.DictReader(handle)}


def load_seed_scores(runs_dir: Path, run_prefix: str, seed: int) -> List[EventScores]:
    paths = {
        "cnn1d": runs_dir / f"{run_prefix}_cnn1d_seed{seed}" / "predictions.csv",
        "semantic": runs_dir / f"{run_prefix}_ours_sem_motion_seed{seed}" / "predictions.csv",
        "rule": runs_dir / f"{run_prefix}_rule_seed{seed}" / "predictions.csv",
    }
    missing = [str(path) for path in paths.values() if not path.exists()]
    if missing:
        raise FileNotFoundError("Missing fusion prediction inputs: " + "; ".join(missing))

    cnn = read_prediction_csv(paths["cnn1d"])
    semantic = read_prediction_csv(paths["semantic"])
    rule = read_prediction_csv(paths["rule"])
    event_ids = sorted(set(cnn) & set(semantic) & set(rule))
    rows: List[EventScores] = []
    for event_id in event_ids:
        base = cnn[event_id]
        rows.append(
            EventScores(
                event_id=event_id,
                split=base.get("split", ""),
                class_label=base.get("class_label", ""),
                label_id=int(float(base.get("label_id", 0))),
                cnn1d_score=float(cnn[event_id].get("score", 0.0)),
                semantic_motion_score=float(semantic[event_id].get("score", 0.0)),
                rule_score=float(rule[event_id].get("score", 0.0)),
                height_quality="unresolved",
                pointcloud_quality="ok",
                pseudo_semantic_confidence=-1.0,
            )
        )
    return rows


def confusion(labels: Iterable[int], positives: Iterable[bool]) -> Dict[str, int]:
    tp = fp = tn = fn = 0
    for label, positive in zip(labels, positives):
        if label == 1 and positive:
            tp += 1
        elif label == 1 and not positive:
            fn += 1
        elif label == 0 and positive:
            fp += 1
        else:
            tn += 1
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn}


def binary_metrics(labels: Iterable[int], positives: Iterable[bool]) -> Dict[str, float | int]:
    label_list = list(labels)
    positive_list = list(positives)
    conf = confusion(label_list, positive_list)
    tp = conf["tp"]
    fp = conf["fp"]
    tn = conf["tn"]
    fn = conf["fn"]
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    far = fp / (fp + tn) if (fp + tn) else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    tnr = tn / (tn + fp) if (tn + fp) else 0.0
    ba = 0.5 * (recall + tnr)
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        **conf,
        "recall": recall,
        "false_alarm_rate": far,
        "precision": precision,
        "balanced_accuracy": ba,
        "f1": f1,
    }


def choose_recall_threshold(rows: List[EventScores], score_name: str) -> float:
    labels = [row.label_id for row in rows]
    scores = [float(getattr(row, score_name)) for row in rows]
    candidates = sorted(set(scores + [0.0, 0.5, 1.0]))
    best = None
    for threshold in candidates:
        metrics = binary_metrics(labels, [score >= threshold for score in scores])
        key = (
            1 if metrics["recall"] >= 1.0 else 0,
            metrics["recall"],
            -metrics["false_alarm_rate"],
            threshold,
        )
        if best is None or key > best[0]:
            best = (key, threshold)
    return float(best[1]) if best else 0.5


def choose_zero_fp_threshold(rows: List[EventScores], score_name: str) -> float:
    labels = [row.label_id for row in rows]
    scores = [float(getattr(row, score_name)) for row in rows]
    candidates = sorted(set(scores + [0.0, 0.5, 1.0]))
    best = None
    for threshold in candidates:
        metrics = binary_metrics(labels, [score >= threshold for score in scores])
        key = (
            1 if metrics["false_alarm_rate"] <= 0.0 else 0,
            metrics["recall"],
            threshold,
            -metrics["false_alarm_rate"],
        )
        if best is None or key > best[0]:
            best = (key, threshold)
    return float(best[1]) if best else 0.5


def calibrate_thresholds(rows: List[EventScores]) -> Dict[str, float]:
    val_rows = [row for row in rows if row.split == "val"] or rows
    return {
        "cnn_notify": choose_recall_threshold(val_rows, "cnn1d_score"),
        "semantic_notify": choose_recall_threshold(val_rows, "semantic_motion_score"),
        "rule_notify": choose_recall_threshold(val_rows, "rule_score"),
        "cnn_stop": choose_zero_fp_threshold(val_rows, "cnn1d_score"),
        "semantic_stop": choose_zero_fp_threshold(val_rows, "semantic_motion_score"),
        "rule_stop": choose_zero_fp_threshold(val_rows, "rule_score"),
        "cnn_low": choose_recall_threshold(val_rows, "cnn1d_score"),
    }


def _single_decision(score: float, notify_threshold: float, stop_threshold: float) -> str:
    if score >= stop_threshold:
        return "alarm_stop"
    if score >= notify_threshold:
        return "notify"
    return "safe"


def apply_policy(row: EventScores, policy: str, thresholds: Dict[str, float]) -> str:
    if row.pointcloud_quality != "ok":
        return "unknown"

    cnn_notify = row.cnn1d_score >= thresholds["cnn_notify"]
    sem_notify = row.semantic_motion_score >= thresholds["semantic_notify"]
    rule_notify = row.rule_score >= thresholds["rule_notify"]
    cnn_stop = row.cnn1d_score >= thresholds["cnn_stop"]
    sem_stop = row.semantic_motion_score >= thresholds["semantic_stop"]
    rule_stop = row.rule_score >= thresholds["rule_stop"]
    cnn_low = row.cnn1d_score >= thresholds["cnn_low"]

    if policy == "cnn1d_only":
        return _single_decision(row.cnn1d_score, thresholds["cnn_notify"], thresholds["cnn_stop"])
    if policy == "semantic_motion_only":
        return _single_decision(
            row.semantic_motion_score, thresholds["semantic_notify"], thresholds["semantic_stop"]
        )
    if policy == "rule_only":
        return _single_decision(row.rule_score, thresholds["rule_notify"], thresholds["rule_stop"])
    if policy == "cnn1d_or_rule":
        if cnn_stop or rule_stop:
            return "alarm_stop"
        if cnn_notify or rule_notify:
            return "notify"
        return "safe"
    if policy == "cnn1d_or_semantic_motion":
        if cnn_stop or sem_stop:
            return "alarm_stop"
        if cnn_notify or sem_notify:
            return "notify"
        return "safe"
    if policy == "cnn1d_or_semantic_motion_or_rule":
        if cnn_stop or sem_stop or rule_stop:
            return "alarm_stop"
        if cnn_notify or sem_notify or rule_notify:
            return "notify"
        return "safe"
    if policy == "low_cnn1d_semantic_motion_confirmation":
        if cnn_low and sem_stop:
            return "alarm_stop"
        if cnn_low:
            return "notify"
        return "safe"
    if policy == "low_cnn1d_rule_confirmation":
        if cnn_low and rule_stop:
            return "alarm_stop"
        if cnn_low:
            return "notify"
        return "safe"
    raise ValueError(f"Unknown policy: {policy}")


def decision_metrics(rows: List[EventScores], decisions: List[str]) -> Dict[str, float | int]:
    n = len(rows)
    n_alarm = sum(1 for row in rows if row.label_id == 1)
    n_safe = sum(1 for row in rows if row.label_id == 0)
    alarm_caught = sum(
        1
        for row, decision in zip(rows, decisions)
        if row.label_id == 1 and decision in {"notify", "alarm_stop", "unknown"}
    )
    alarm_missed = sum(
        1 for row, decision in zip(rows, decisions) if row.label_id == 1 and decision == "safe"
    )
    false_notify = sum(
        1
        for row, decision in zip(rows, decisions)
        if row.label_id == 0 and decision in {"notify", "alarm_stop"}
    )
    false_stop = sum(
        1 for row, decision in zip(rows, decisions) if row.label_id == 0 and decision == "alarm_stop"
    )
    unknown = sum(1 for decision in decisions if decision == "unknown")
    stop_tp = sum(
        1 for row, decision in zip(rows, decisions) if row.label_id == 1 and decision == "alarm_stop"
    )
    stop_all = sum(1 for decision in decisions if decision == "alarm_stop")
    return {
        "n": n,
        "n_alarm": n_alarm,
        "n_safe": n_safe,
        "notification_recall": alarm_caught / n_alarm if n_alarm else 0.0,
        "miss_rate_at_notification_layer": alarm_missed / n_alarm if n_alarm else 0.0,
        "false_notification_rate": false_notify / n_safe if n_safe else 0.0,
        "false_stop_rate": false_stop / n_safe if n_safe else 0.0,
        "unknown_rate": unknown / n if n else 0.0,
        "alarm_stop_precision": stop_tp / stop_all if stop_all else 0.0,
        "alarm_stop_count": stop_all,
    }
