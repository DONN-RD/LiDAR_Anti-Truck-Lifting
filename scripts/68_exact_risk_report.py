"""Exact binomial risk bounds for ATL operating points."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import math
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compute exact binomial risk bounds.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--risk-config", default="configs/risk_policy.yaml", help="Risk policy YAML.")
    parser.add_argument("--run-prefix", required=True, help="Run prefix to analyze.")
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for line_no, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        data[key.strip()] = value
    return data


def load_risk_policy(path: Path) -> Dict[str, float]:
    policy: Dict[str, float] = {
        "risk_target_miss": 0.001,
        "risk_target_false_alarm": 0.001,
        "confidence_level": 0.95,
    }
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        try:
            policy[key] = float(value)
        except ValueError:
            continue
    return policy


def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: List[Dict[str, object]], fields: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def family_from_name(name: str, run_prefix: str) -> Tuple[str, str, str]:
    suffix = name
    if suffix.startswith(run_prefix + "_"):
        suffix = suffix[len(run_prefix) + 1 :]
    seed = ""
    if "_seed" in suffix:
        base, seed_part = suffix.rsplit("_seed", 1)
        seed = seed_part
    else:
        base = suffix
    mapping = [
        ("classical_rf", "Classical RF"),
        ("rule", "Rule baseline"),
        ("frog_ssl_cnn_transformer", "FROG SSL + Transformer"),
        ("frog_ssl_cnn_tcn", "FROG SSL + TCN"),
        ("frog_ssl_cnn1d", "FROG SSL + CNN1D"),
        ("cnn_transformer", "ATL Transformer"),
        ("cnn_tcn", "ATL TCN"),
        ("cnn1d", "ATL CNN1D"),
        ("ours_sem_motion", "Ours semantic-motion"),
    ]
    for prefix, family in mapping:
        if base.startswith(prefix):
            return base, family, seed
    return base, base, seed


def read_predictions(path: Path) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if row.get("split", "test") != "test":
                continue
            rows.append(
                {
                    "label": int(float(row.get("label_id", "0"))),
                    "score": float(row.get("score", "0")),
                    "prediction": int(float(row.get("prediction", "0"))),
                }
            )
    return rows


def confusion_from_predictions(rows: List[Dict[str, object]], threshold: float | None) -> Dict[str, int]:
    tp = fp = tn = fn = 0
    for row in rows:
        label = int(row["label"])
        if threshold is None:
            pred = int(row["prediction"])
        else:
            pred = 1 if float(row["score"]) >= threshold else 0
        if label == 1 and pred == 1:
            tp += 1
        elif label == 1 and pred == 0:
            fn += 1
        elif label == 0 and pred == 1:
            fp += 1
        else:
            tn += 1
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn}


def binomial_cdf_le(k: int, n: int, p: float) -> float:
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 1.0 if k >= n else 0.0
    total = 0.0
    for i in range(k + 1):
        total += math.comb(n, i) * (p**i) * ((1.0 - p) ** (n - i))
    return total


def exact_upper_bound(k: int, n: int, confidence: float) -> float:
    if n <= 0:
        return 1.0
    if k >= n:
        return 1.0
    alpha = 1.0 - confidence
    if k == 0:
        return 1.0 - (alpha ** (1.0 / n))
    low = 0.0
    high = 1.0
    for _ in range(80):
        mid = (low + high) / 2.0
        if binomial_cdf_le(k, n, mid) > alpha:
            low = mid
        else:
            high = mid
    return high


def zero_failure_required_n(target_rate: float, confidence: float) -> int:
    alpha = 1.0 - confidence
    if target_rate <= 0 or target_rate >= 1:
        return 0
    return math.ceil(math.log(alpha) / math.log(1.0 - target_rate))


def make_bound_row(
    run_name: str,
    family: str,
    seed: str,
    point: str,
    threshold: str,
    conf: Dict[str, int],
    confidence: float,
    target_miss: float,
    target_false_alarm: float,
) -> Dict[str, object]:
    n_alarm = conf["tp"] + conf["fn"]
    n_safe = conf["tn"] + conf["fp"]
    miss_rate = conf["fn"] / n_alarm if n_alarm else 0.0
    false_alarm_rate = conf["fp"] / n_safe if n_safe else 0.0
    miss_upper = exact_upper_bound(conf["fn"], n_alarm, confidence)
    false_alarm_upper = exact_upper_bound(conf["fp"], n_safe, confidence)
    return {
        "method": run_name,
        "family": family,
        "seed": seed,
        "operating_point": point,
        "threshold": threshold,
        "n_alarm": n_alarm,
        "misses": conf["fn"],
        "observed_miss_rate": miss_rate,
        "miss_rate_upper": miss_upper,
        "miss_target": target_miss,
        "miss_target_certified": "yes" if miss_upper <= target_miss else "no",
        "n_safe": n_safe,
        "false_alarms": conf["fp"],
        "observed_false_alarm_rate": false_alarm_rate,
        "false_alarm_rate_upper": false_alarm_upper,
        "false_alarm_target": target_false_alarm,
        "false_alarm_target_certified": "yes"
        if false_alarm_upper <= target_false_alarm
        else "no",
        "confidence_level": confidence,
        "claim_scope": "development_only_not_field_certification",
    }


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


def aggregate_family(rows: List[Dict[str, object]]) -> List[Tuple[object, ...]]:
    groups: Dict[Tuple[str, str], List[Dict[str, object]]] = {}
    for row in rows:
        groups.setdefault((str(row["family"]), str(row["operating_point"])), []).append(row)
    out: List[Tuple[object, ...]] = []
    for (family, point), group in sorted(groups.items()):
        out.append(
            (
                family,
                point,
                len(group),
                f"{sum(float(row['observed_miss_rate']) for row in group) / len(group):.3f}",
                f"{sum(float(row['miss_rate_upper']) for row in group) / len(group):.3f}",
                f"{sum(float(row['observed_false_alarm_rate']) for row in group) / len(group):.3f}",
                f"{sum(float(row['false_alarm_rate_upper']) for row in group) / len(group):.3f}",
                sum(1 for row in group if row["miss_target_certified"] == "yes"),
                sum(1 for row in group if row["false_alarm_target_certified"] == "yes"),
            )
        )
    return out


def build_report(
    run_prefix: str,
    rows: List[Dict[str, object]],
    confidence: float,
    target_miss: float,
    target_false_alarm: float,
    required_miss_n: int,
    required_false_alarm_n: int,
) -> str:
    certified_miss = sum(1 for row in rows if row["miss_target_certified"] == "yes")
    certified_false = sum(1 for row in rows if row["false_alarm_target_certified"] == "yes")
    lines = [
        "# Exact Risk Bound Report",
        "",
        f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
        f"- Run prefix: `{run_prefix}`",
        f"- Confidence level: {confidence:.3f}",
        f"- Miss target: {target_miss}",
        f"- False alarm target: {target_false_alarm}",
        "",
        "## Field Certification Boundary",
        "",
        table(
            ["Target", "Zero-failure samples required", "Current per-seed test samples"],
            [
                ("miss <= target", required_miss_n, "3 alarm events per seed"),
                ("false alarm <= target", required_false_alarm_n, "40 safe events per seed"),
            ],
        ),
        "",
        "The current development splits are useful for model comparison, but they cannot certify a field-level risk target of 0.001. With zero observed failures, a 95% one-sided upper bound below 0.001 requires roughly 2995 independent zero-failure samples.",
        "",
        "## Certification Status",
        "",
        table(
            ["Metric", "Rows meeting target", "Total rows"],
            [
                ("miss upper bound <= target", certified_miss, len(rows)),
                ("false alarm upper bound <= target", certified_false, len(rows)),
            ],
        ),
        "",
        "## Family Summary",
        "",
        table(
            [
                "Family",
                "Operating point",
                "Rows",
                "Mean miss",
                "Mean miss upper",
                "Mean FAR",
                "Mean FAR upper",
                "Miss target certified rows",
                "FAR target certified rows",
            ],
            aggregate_family(rows),
        ),
        "",
        "## Interpretation",
        "",
        "- Observed development metrics and field certification claims are separated.",
        "- Small test sets make exact upper bounds wide even when observed misses or false alarms are zero.",
        "- A recall=1 operating point is still valuable operationally, but it is not a statistical guarantee at 0.001 risk.",
        "- Additional field evidence or much larger independent test sets are required for certification-level claims.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    policy = load_risk_policy(Path(args.risk_config))
    confidence = float(policy.get("confidence_level", 0.95))
    target_miss = float(policy.get("risk_target_miss", 0.001))
    target_false_alarm = float(policy.get("risk_target_false_alarm", 0.001))
    runs_dir = Path(paths["runs_dir"])
    reports_dir = Path(paths["reports_dir"])
    op_path = reports_dir / "tables" / "table_recall1_operating_points.csv"
    op_rows = {row["method"]: row for row in read_csv(op_path)} if op_path.exists() else {}

    bound_rows: List[Dict[str, object]] = []
    for run_dir in sorted(path for path in runs_dir.glob(f"{args.run_prefix}*") if path.is_dir()):
        pred_path = run_dir / "predictions.csv"
        if not pred_path.exists():
            continue
        predictions = read_predictions(pred_path)
        if not predictions:
            continue
        _, family, seed = family_from_name(run_dir.name, args.run_prefix)
        default_conf = confusion_from_predictions(predictions, threshold=None)
        bound_rows.append(
            make_bound_row(
                run_dir.name,
                family,
                seed,
                "default_prediction",
                "stored_prediction",
                default_conf,
                confidence,
                target_miss,
                target_false_alarm,
            )
        )
        op_row = op_rows.get(run_dir.name)
        if op_row:
            recall_threshold = float(op_row["recall1_threshold"])
            bound_rows.append(
                make_bound_row(
                    run_dir.name,
                    family,
                    seed,
                    "recall1_min_false_alarm",
                    f"{recall_threshold:.6f}",
                    confusion_from_predictions(predictions, threshold=recall_threshold),
                    confidence,
                    target_miss,
                    target_false_alarm,
                )
            )
            far_threshold = float(op_row["far_target_threshold"])
            bound_rows.append(
                make_bound_row(
                    run_dir.name,
                    family,
                    seed,
                    "false_alarm_target_max_recall",
                    f"{far_threshold:.6f}",
                    confusion_from_predictions(predictions, threshold=far_threshold),
                    confidence,
                    target_miss,
                    target_false_alarm,
                )
            )

    if not bound_rows:
        raise RuntimeError(f"No prediction rows found for run prefix {args.run_prefix}")

    table_path = reports_dir / "tables" / "table_exact_risk_bounds.csv"
    fields = [
        "method",
        "family",
        "seed",
        "operating_point",
        "threshold",
        "n_alarm",
        "misses",
        "observed_miss_rate",
        "miss_rate_upper",
        "miss_target",
        "miss_target_certified",
        "n_safe",
        "false_alarms",
        "observed_false_alarm_rate",
        "false_alarm_rate_upper",
        "false_alarm_target",
        "false_alarm_target_certified",
        "confidence_level",
        "claim_scope",
    ]
    write_csv(table_path, bound_rows, fields)
    required_miss_n = zero_failure_required_n(target_miss, confidence)
    required_false_alarm_n = zero_failure_required_n(target_false_alarm, confidence)
    report_path = reports_dir / "exact_risk_report.md"
    report_path.write_text(
        build_report(
            args.run_prefix,
            bound_rows,
            confidence,
            target_miss,
            target_false_alarm,
            required_miss_n,
            required_false_alarm_n,
        ),
        encoding="utf-8",
    )

    print(f"Wrote {table_path}")
    print(f"Wrote {report_path}")
    print(f"Risk bound rows: {len(bound_rows)}")
    print(f"Required zero-miss samples for target {target_miss}: {required_miss_n}")
    print(
        f"Required zero-false-alarm samples for target {target_false_alarm}: {required_false_alarm_n}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
