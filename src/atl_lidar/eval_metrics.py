"""Metric helpers for ATL event detection."""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional

import numpy as np
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score


def safe_float(value: Optional[float]) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and (np.isnan(value) or np.isinf(value)):
        return ""
    return f"{float(value):.6f}"


def compute_binary_metrics(y_true: Iterable[int], y_score: Iterable[float], threshold: float) -> Dict[str, object]:
    y = np.asarray(list(y_true), dtype=np.int32)
    scores = np.asarray(list(y_score), dtype=np.float32)
    pred = (scores >= threshold).astype(np.int32)
    tp = int(((y == 1) & (pred == 1)).sum())
    fp = int(((y == 0) & (pred == 1)).sum())
    tn = int(((y == 0) & (pred == 0)).sum())
    fn = int(((y == 1) & (pred == 0)).sum())

    alarm_recall = tp / (tp + fn) if (tp + fn) else None
    safe_false_alarm_rate = fp / (fp + tn) if (fp + tn) else None
    tnr = tn / (fp + tn) if (fp + tn) else None
    balanced_accuracy = (
        0.5 * (alarm_recall + tnr) if alarm_recall is not None and tnr is not None else None
    )
    f1 = f1_score(y, pred, zero_division=0) if len(y) else None
    if len(set(y.tolist())) >= 2:
        auroc = roc_auc_score(y, scores)
        auprc = average_precision_score(y, scores)
    else:
        auroc = None
        auprc = None

    return {
        "threshold": threshold,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "alarm_recall": alarm_recall,
        "safe_false_alarm_rate": safe_false_alarm_rate,
        "balanced_accuracy": balanced_accuracy,
        "f1": f1,
        "auroc": auroc,
        "auprc": auprc,
    }


def metrics_table_row(method: str, metrics: Dict[str, object], latency_values: List[float]) -> Dict[str, str]:
    latency = float(np.mean(latency_values)) if latency_values else None
    return {
        "method": method,
        "threshold": safe_float(metrics.get("threshold")),
        "alarm_recall": safe_float(metrics.get("alarm_recall")),
        "safe_false_alarm_rate": safe_float(metrics.get("safe_false_alarm_rate")),
        "balanced_accuracy": safe_float(metrics.get("balanced_accuracy")),
        "f1": safe_float(metrics.get("f1")),
        "auroc": safe_float(metrics.get("auroc")),
        "auprc": safe_float(metrics.get("auprc")),
        "detection_height_latency_mm": safe_float(latency),
        "tp": str(metrics.get("tp", "")),
        "fp": str(metrics.get("fp", "")),
        "tn": str(metrics.get("tn", "")),
        "fn": str(metrics.get("fn", "")),
    }

