"""Create a paper claim support checklist."""

from __future__ import annotations

import argparse
from pathlib import Path

from next_phase_utils import write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create ATL paper claim checklist.")
    parser.add_argument("--config", default="configs/paths.yaml")
    return parser.parse_args()


def main() -> int:
    parse_args()
    report = "\n".join(
        [
            "# Paper Claim Checklist",
            "",
            "## Supported",
            "",
            "- The dataset contains 213 ATL events with 13 alarm and 200 safe events.",
            "- ATL CNN1D is the strongest mean BA/AUPRC baseline in the current full run.",
            "- Ours semantic-motion is competitive and provides weak semantic-motion evidence.",
            "- A human-confirmed beam-level semantic gold subset is available for 63 events and 315 keyframes.",
            "- ONNX FP32 deployment is measured and faster than PyTorch FP32 in the current table.",
            "- Operating curves and exact risk bounds are available.",
            "",
            "## Partially Supported",
            "",
            "- Human-confirmed semantic labels support supervised semantic-head experiments on the confirmed subset.",
            "- Physics counterfactuals can support training augmentation experiments after real-test evaluation.",
            "- FROG SSL may be useful for few-shot settings, but current few-shot retraining is not yet run.",
            "- Layered safety fusion is currently smoke-level unless full fusion evaluation is run.",
            "",
            "## Unsupported or Must Not Claim",
            "",
            "- Do not claim current data certifies miss or false-alarm probability below 0.001.",
            "- Do not claim GAN or synthetic data proves field safety.",
            "- Do not claim Transformer is the best model.",
            "- Do not claim INT8 latency speedup while ConvInteger INT8 benchmark is unsupported.",
            "- Do not claim full all-frame/all-event semantic segmentation; the confirmed semantic subset is 315 keyframes.",
            "- Do not claim semantic-motion uniformly outperforms CNN1D.",
            "",
        ]
    )
    write_text(Path("reports/paper_claim_checklist.md"), report)
    print("Wrote reports/paper_claim_checklist.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
