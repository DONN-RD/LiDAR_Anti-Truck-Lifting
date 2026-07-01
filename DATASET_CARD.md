# Dataset Card

## Port ATL Dataset

- Task: event-level anti-truck-lifting detection from single-line vertical LiDAR logs.
- Labels: `alarm` and `safe`.
- Events: 213 total, 13 alarm, 200 safe.
- Raw size: 205.89 MiB.
- Naming: original filenames were replaced with anonymous IDs. Original-to-anonymous mapping is held outside the public package.
- Content policy: raw frame content is copied without geometric alteration; only file/event names and result references are anonymized.

## Public FROG Data

FROG h5 files are included in this package. They are used for public-data pretraining experiments.

## Known Limitations

- Hoist-height decoding remains unresolved in the released evidence; keyframe experiments use normalized progress or saliency.
- Current splits support development evidence and comparative analysis, not field certification.
- Semantic labels are useful for audit/interpretability but do not prove causal improvement for the saliency-k8 result.
