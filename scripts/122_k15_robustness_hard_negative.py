"""K15 robustness and hard-negative audit for LOAO keyframe models."""

from __future__ import annotations

import argparse
import importlib.util
import math
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np
import torch
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import append_status, exact_upper_bound, fnum, inum, markdown_table, read_csv, read_json, read_yaml, write_csv, write_text


def load_train_module():
    path = ROOT / "scripts" / "100_train_semantic_multitask_atl.py"
    spec = importlib.util.spec_from_file_location("semantic_multitask_train", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


train_mod = load_train_module()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run K15 robustness and hard-negative audit.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--run-prefix", default="k12_keyframe_ablation_saliency_k8")
    parser.add_argument("--policy-table", default="reports/tables/table_k14_layered_policy.csv")
    parser.add_argument("--keyframe-index", default="processed/ablation_indices/atl_keyframe_index_saliency_k8.csv")
    parser.add_argument("--variant", default="saliency_k8")
    parser.add_argument("--model", default="tcn")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--fold-limit", type=int, default=None)
    parser.add_argument("--range-noise-std", default="0.0,0.01,0.03,0.05")
    parser.add_argument("--beam-dropout-rate", default="0.0,0.05,0.10,0.20")
    parser.add_argument("--frame-dropout-rate", default="0.0,0.10,0.20")
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    parser.add_argument("--tag", default="", help="Optional output suffix, e.g. _smoke.")
    parser.add_argument("--out", default=None)
    return parser.parse_args()


def parse_float_list(value: str) -> List[float]:
    return [float(item.strip()) for item in str(value).split(",") if item.strip()]


def device_from_arg(value: str) -> torch.device:
    if value == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(value)


def run_identity(path: Path, prefix: str) -> Tuple[str, int, str]:
    pattern = rf"^{re.escape(prefix)}_(?P<model>cnn|tcn|transformer)_seed(?P<seed>\d+)_fold(?P<fold>\d+)$"
    match = re.match(pattern, path.name)
    if match:
        return match.group("model"), int(match.group("seed")), match.group("fold")
    config = read_json(path / "config.json")
    return str(config.get("model", "")), int(config.get("seed", 0)), ""


def load_policy_thresholds(policy_table: str, variant: str, model: str, seed: int) -> Dict[str, float]:
    rows = [
        row
        for row in read_csv(policy_table)
        if row.get("variant") == variant and row.get("model") == model and inum(row.get("seed")) == seed
    ]
    thresholds = {"default05": 0.5}
    for row in rows:
        policy = str(row.get("policy", ""))
        if policy == "single_recall1":
            thresholds["recall1"] = fnum(row.get("notify_threshold"))
        elif policy == "single_k5_false_stop":
            thresholds["k5_false_stop"] = fnum(row.get("stop_threshold"))
        elif policy == "single_best_ba":
            thresholds["best_ba"] = fnum(row.get("stop_threshold"))
    thresholds.setdefault("recall1", 0.5)
    thresholds.setdefault("k5_false_stop", thresholds["recall1"])
    thresholds.setdefault("best_ba", thresholds["recall1"])
    return thresholds


def perturb_batch(
    x: torch.Tensor,
    noise_std: float,
    beam_dropout: float,
    frame_dropout: float,
    generator: torch.Generator,
) -> torch.Tensor:
    out = x.clone()
    if noise_std > 0:
        out = out + torch.randn(out.shape, generator=generator, device=out.device, dtype=out.dtype) * float(noise_std)
    if beam_dropout > 0:
        mask = torch.rand((out.shape[0], 1, out.shape[2]), generator=generator, device=out.device) >= float(beam_dropout)
        out = out * mask.to(out.dtype)
    if frame_dropout > 0:
        mask = torch.rand((out.shape[0], out.shape[1], 1), generator=generator, device=out.device) >= float(frame_dropout)
        out = out * mask.to(out.dtype)
    return torch.clamp(out, 0.0, 1.0)


def confusion(rows: Iterable[Dict[str, object]], threshold: float, score_key: str = "score") -> Dict[str, object]:
    tp = fp = tn = fn = 0
    for row in rows:
        label = inum(row.get("label_id"))
        pred = 1 if fnum(row.get(score_key)) >= threshold else 0
        if label == 1 and pred == 1:
            tp += 1
        elif label == 1:
            fn += 1
        elif pred == 1:
            fp += 1
        else:
            tn += 1
    n_alarm = tp + fn
    n_safe = fp + tn
    recall = tp / n_alarm if n_alarm else 0.0
    far = fp / n_safe if n_safe else 0.0
    specificity = tn / n_safe if n_safe else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "n_alarm": n_alarm,
        "n_safe": n_safe,
        "alarm_detected": f"{tp}/{n_alarm}",
        "false_alarms": f"{fp}/{n_safe}",
        "alarm_recall": recall,
        "safe_false_alarm_rate": far,
        "balanced_accuracy": 0.5 * (recall + specificity),
    }


def fmt(value: object) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, str):
        return value
    return f"{float(value):.9f}"


def evaluate_run_dir(
    run_dir: Path,
    device: torch.device,
    batch_size: int,
    noise_std: float,
    beam_dropout: float,
    frame_dropout: float,
    trial_seed: int,
) -> List[Dict[str, object]]:
    checkpoint = torch.load(run_dir / "best.pt", map_location="cpu", weights_only=False)
    ckpt_args = dict(checkpoint.get("args", {}))
    split_file = Path(str(ckpt_args.get("split", "processed/splits/seed0_split.csv")))
    index_path = Path(str(ckpt_args.get("index", "processed/atl_keyframe_index.csv")))
    gold_path = Path(str(ckpt_args.get("gold", "labels/gold_label_tasks_human_confirmed.jsonl")))
    expected_keyframes = int(ckpt_args.get("expected_keyframes", 5))
    rows = train_mod.load_split_rows(split_file, index_path)
    test_rows = [row for row in rows if row.get("split") == "test"]
    semantic_gold = train_mod.load_semantic_gold(gold_path)
    dataset = train_mod.KeyframeMultiTaskDataset(test_rows, semantic_gold, expected_keyframes)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False, num_workers=0, collate_fn=train_mod.collate)
    model = train_mod.SemanticAwareATLModel(
        ckpt_args.get("mode", "semantic_aux"),
        ckpt_args.get("model", "tcn"),
        int(ckpt_args.get("hidden", 64)),
        int(ckpt_args.get("latent", 128)),
    ).to(device)
    model.load_state_dict(checkpoint["model"])
    model.eval()
    generator = torch.Generator(device=device.type)
    generator.manual_seed(int(trial_seed))
    out_rows: List[Dict[str, object]] = []
    with torch.no_grad():
        for batch in loader:
            x = batch["x"].to(device)
            perturbed = perturb_batch(x, noise_std, beam_dropout, frame_dropout, generator)
            logits, _ = model(perturbed)
            scores = torch.sigmoid(logits).cpu().numpy()
            labels = batch["y"].cpu().numpy()
            for idx, score in enumerate(scores):
                out_rows.append(
                    {
                        "event_id": batch["event_id"][idx],
                        "class_label": batch["class_label"][idx],
                        "label_id": int(labels[idx]),
                        "score": float(score),
                        "fold": "",
                        "run_dir": str(run_dir),
                        "keyframe_tensor_path": batch["keyframe_tensor_path"][idx],
                    }
                )
    return out_rows


def flatten_keyframe(path: str) -> np.ndarray:
    with np.load(path, allow_pickle=True) as data:
        x = np.asarray(data["x"], dtype=np.float32)
    flat = x.reshape(-1)
    norm = np.linalg.norm(flat)
    if norm > 0:
        flat = flat / norm
    return flat


def p0_nearest_neighbors(index_path: str, hard_alarm: str, top_n: int = 30) -> List[Dict[str, object]]:
    rows = read_csv(index_path)
    p0 = next((row for row in rows if row.get("event_id") == hard_alarm), None)
    if p0 is None:
        return []
    p0_vec = flatten_keyframe(str(p0["keyframe_tensor_path"]))
    out: List[Dict[str, object]] = []
    for row in rows:
        if inum(row.get("label_id")) != 0:
            continue
        vec = flatten_keyframe(str(row["keyframe_tensor_path"]))
        cosine = float(np.dot(p0_vec, vec))
        distance = float(np.linalg.norm(p0_vec - vec))
        out.append(
            {
                "event_id": row.get("event_id", ""),
                "class_label": row.get("class_label", ""),
                "cosine_similarity": cosine,
                "l2_distance": distance,
                "source_frames": row.get("source_frames", ""),
                "source_frame_indices": row.get("source_frame_indices", ""),
                "keyframe_tensor_path": row.get("keyframe_tensor_path", ""),
            }
        )
    return sorted(out, key=lambda row: (-float(row["cosine_similarity"]), float(row["l2_distance"])))[:top_n]


def make_figures(robust_rows: Sequence[Dict[str, object]], hard_rows: Sequence[Dict[str, object]], tag: str) -> List[str]:
    written: List[str] = []
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return written
    figures_dir = Path("paper/figures")
    figures_dir.mkdir(parents=True, exist_ok=True)
    suffix = tag or ""

    subset = [row for row in robust_rows if row["policy"] == "recall1" and float(row["frame_dropout_rate"]) == 0.0]
    if subset:
        fig, ax = plt.subplots(figsize=(7, 4.5))
        for beam in sorted(set(row["beam_dropout_rate"] for row in subset), key=float):
            rows = [row for row in subset if row["beam_dropout_rate"] == beam]
            rows = sorted(rows, key=lambda row: float(row["range_noise_std"]))
            ax.plot(
                [float(row["range_noise_std"]) for row in rows],
                [float(row["alarm_recall_mean"]) for row in rows],
                marker="o",
                label=f"beam dropout {beam}",
            )
        ax.set_xlabel("Range noise std")
        ax.set_ylabel("Alarm recall mean")
        ax.set_title("K15 robustness under perturbation")
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=8)
        out = figures_dir / f"fig_k15_robustness_curve{suffix}.png"
        fig.tight_layout()
        fig.savefig(out, dpi=180)
        plt.close(fig)
        written.append(str(out))

    if hard_rows:
        labels = [str(row["event_id"]).split(":")[-1][-10:] for row in hard_rows[:15]]
        scores = [float(row["max_score"]) for row in hard_rows[:15]]
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.bar(range(len(labels)), scores)
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
        ax.set_ylim(0.0, 1.0)
        ax.set_ylabel("Max safe risk score")
        ax.set_title("K15 top hard-negative safe events")
        ax.grid(True, axis="y", alpha=0.25)
        out = figures_dir / f"fig_k15_hard_negative_examples{suffix}.png"
        fig.tight_layout()
        fig.savefig(out, dpi=180)
        plt.close(fig)
        written.append(str(out))
    return written


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    runs_dir = Path(str(paths.get("runs_dir", "runs")))
    tables_dir = Path(str(paths.get("tables_dir", "reports/tables")))
    hard_alarm = str(paths.get("hard_alarm_event_id", "alarm:portatl_alarm_0001"))
    device = device_from_arg(args.device)
    thresholds = load_policy_thresholds(args.policy_table, args.variant, args.model, args.seed)

    run_dirs = []
    for path in sorted(runs_dir.glob(f"{args.run_prefix}_{args.model}_seed{args.seed}_fold*")):
        if (path / "best.pt").exists():
            run_dirs.append(path)
    if args.fold_limit is not None:
        run_dirs = run_dirs[: args.fold_limit]
    if not run_dirs:
        raise RuntimeError(f"No run dirs found for prefix {args.run_prefix}")

    noise_values = parse_float_list(args.range_noise_std)
    beam_values = parse_float_list(args.beam_dropout_rate)
    frame_values = parse_float_list(args.frame_dropout_rate)
    robustness_rows: List[Dict[str, object]] = []
    all_baseline_rows: List[Dict[str, object]] = []

    for noise in noise_values:
        for beam in beam_values:
            for frame in frame_values:
                trial_metric_rows: Dict[str, List[Dict[str, object]]] = defaultdict(list)
                for trial in range(max(1, int(args.trials))):
                    trial_rows: List[Dict[str, object]] = []
                    for fold_idx, run_dir in enumerate(run_dirs):
                        model_name, seed, fold = run_identity(run_dir, args.run_prefix)
                        rows = evaluate_run_dir(
                            run_dir,
                            device,
                            args.batch_size,
                            noise,
                            beam,
                            frame,
                            trial_seed=20260629 + trial * 1000 + fold_idx,
                        )
                        for row in rows:
                            row["fold"] = fold
                            row["model"] = model_name
                            row["seed"] = seed
                        trial_rows.extend(rows)
                    if noise == 0.0 and beam == 0.0 and frame == 0.0 and trial == 0:
                        all_baseline_rows = list(trial_rows)
                    for policy, threshold in thresholds.items():
                        metrics = confusion(trial_rows, threshold)
                        p0 = next((row for row in trial_rows if row.get("event_id") == hard_alarm), None)
                        trial_metric_rows[policy].append(
                            {
                                **metrics,
                                "p0_score": "" if p0 is None else fnum(p0.get("score")),
                                "p0_detected": "" if p0 is None else ("yes" if fnum(p0.get("score")) >= threshold else "no"),
                            }
                        )
                for policy, metric_rows in sorted(trial_metric_rows.items()):
                    robustness_rows.append(
                        {
                            "variant": args.variant,
                            "model": args.model,
                            "seed": args.seed,
                            "policy": policy,
                            "threshold": fmt(thresholds[policy]),
                            "range_noise_std": fmt(noise),
                            "beam_dropout_rate": fmt(beam),
                            "frame_dropout_rate": fmt(frame),
                            "trials": len(metric_rows),
                            "alarm_recall_mean": fmt(np.mean([float(row["alarm_recall"]) for row in metric_rows])),
                            "alarm_recall_min": fmt(np.min([float(row["alarm_recall"]) for row in metric_rows])),
                            "safe_false_alarm_rate_mean": fmt(np.mean([float(row["safe_false_alarm_rate"]) for row in metric_rows])),
                            "safe_false_alarm_rate_max": fmt(np.max([float(row["safe_false_alarm_rate"]) for row in metric_rows])),
                            "balanced_accuracy_mean": fmt(np.mean([float(row["balanced_accuracy"]) for row in metric_rows])),
                            "p0_detected_trials": f"{sum(1 for row in metric_rows if row['p0_detected'] == 'yes')}/{len(metric_rows)}",
                            "p0_score_mean": fmt(np.mean([float(row["p0_score"]) for row in metric_rows if row["p0_score"] != ""])) if any(row["p0_score"] != "" for row in metric_rows) else "",
                        }
                    )

    safe_scores: Dict[str, Dict[str, object]] = {}
    for row in all_baseline_rows:
        if inum(row.get("label_id")) != 0:
            continue
        event_id = str(row.get("event_id", ""))
        score = fnum(row.get("score"))
        current = safe_scores.get(event_id)
        if current is None or score > float(current["max_score"]):
            safe_scores[event_id] = {
                "event_id": event_id,
                "class_label": row.get("class_label", "safe"),
                "max_score": score,
                "fold": row.get("fold", ""),
                "run_dir": row.get("run_dir", ""),
                "keyframe_tensor_path": row.get("keyframe_tensor_path", ""),
                "pred_default05": "yes" if score >= thresholds["default05"] else "no",
                "pred_recall1": "yes" if score >= thresholds["recall1"] else "no",
                "pred_k5_false_stop": "yes" if score >= thresholds["k5_false_stop"] else "no",
            }
    hard_negative_rows = sorted(safe_scores.values(), key=lambda row: float(row["max_score"]), reverse=True)[:50]
    for row in hard_negative_rows:
        row["max_score"] = fmt(row["max_score"])

    neighbor_rows = p0_nearest_neighbors(args.keyframe_index, hard_alarm, top_n=30)
    score_by_event = {row["event_id"]: row for row in hard_negative_rows}
    for row in neighbor_rows:
        score = score_by_event.get(row["event_id"], {})
        row["max_baseline_score"] = score.get("max_score", "")
        row["pred_recall1"] = score.get("pred_recall1", "")

    tag = args.tag
    write_csv(
        tables_dir / f"table_k15_robustness{tag}.csv",
        robustness_rows,
        [
            "variant",
            "model",
            "seed",
            "policy",
            "threshold",
            "range_noise_std",
            "beam_dropout_rate",
            "frame_dropout_rate",
            "trials",
            "alarm_recall_mean",
            "alarm_recall_min",
            "safe_false_alarm_rate_mean",
            "safe_false_alarm_rate_max",
            "balanced_accuracy_mean",
            "p0_detected_trials",
            "p0_score_mean",
        ],
    )
    write_csv(
        tables_dir / f"table_k15_hard_negative_top_safe{tag}.csv",
        hard_negative_rows,
        ["event_id", "class_label", "max_score", "fold", "pred_default05", "pred_recall1", "pred_k5_false_stop", "run_dir", "keyframe_tensor_path"],
    )
    write_csv(
        tables_dir / f"table_k15_p0_nearest_neighbors{tag}.csv",
        neighbor_rows,
        ["event_id", "class_label", "cosine_similarity", "l2_distance", "max_baseline_score", "pred_recall1", "source_frames", "source_frame_indices", "keyframe_tensor_path"],
    )
    figures = make_figures(robustness_rows, hard_negative_rows, tag)

    baseline_rows = [
        row
        for row in robustness_rows
        if fnum(row["range_noise_std"]) == 0.0 and fnum(row["beam_dropout_rate"]) == 0.0 and fnum(row["frame_dropout_rate"]) == 0.0
    ]
    report_path = Path(args.out or f"reports/k15_robustness_hard_negative_report{tag}.md")
    report = "\n".join(
        [
            "# K15 Robustness and Hard-Negative Report",
            "",
            "## Baseline Re-inference",
            "",
            markdown_table(
                ["policy", "threshold", "recall mean", "FAR mean", "P0 detected trials"],
                [
                    [row["policy"], row["threshold"], row["alarm_recall_mean"], row["safe_false_alarm_rate_mean"], row["p0_detected_trials"]]
                    for row in baseline_rows
                ],
            ),
            "",
            "## Top Hard-Negative Safe Events",
            "",
            markdown_table(
                ["event", "max score", "recall1 false notify", "k5 false stop"],
                [
                    [row["event_id"], row["max_score"], row["pred_recall1"], row["pred_k5_false_stop"]]
                    for row in hard_negative_rows[:12]
                ],
            ),
            "",
            "## P0 Nearest Safe Neighbors",
            "",
            markdown_table(
                ["event", "cosine", "l2", "max score"],
                [
                    [row["event_id"], fmt(row["cosine_similarity"]), fmt(row["l2_distance"]), row["max_baseline_score"]]
                    for row in neighbor_rows[:12]
                ],
            ),
            "",
            "## Boundary",
            "",
            "- K15 uses true tensor perturbation and re-inference through saved LOAO checkpoints.",
            "- The perturbations are offline stress tests, not calibrated sensor physics or live-field validation.",
            "- Hard-negative tables rank safe events by model score and P0 keyframe similarity for review; they are not relabeling operations.",
            "",
            "## Outputs",
            "",
            f"- `reports/tables/table_k15_robustness{tag}.csv`",
            f"- `reports/tables/table_k15_hard_negative_top_safe{tag}.csv`",
            f"- `reports/tables/table_k15_p0_nearest_neighbors{tag}.csv`",
            *[f"- `{path}`" for path in figures],
            "",
        ]
    )
    write_text(report_path, report)
    append_status(f"K15 robustness and hard-negative report generated: {report_path}")
    print(f"Wrote {report_path}")
    print(f"Wrote {tables_dir / f'table_k15_robustness{tag}.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
