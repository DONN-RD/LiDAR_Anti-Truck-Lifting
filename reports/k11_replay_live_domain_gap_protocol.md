# K11 Replay-Live Domain Gap Protocol

Date: 2026-06-29

## Source Context

This note incorporates the companion ATL algorithm memory from `PROJECT_MEMORY_20260629.md`.

Key external finding:

```text
Raw data_new/data is not a perfect frame-level replay of field `new test:` decisions.
```

The companion project found that field `new test:` logs belong to the V1 embedded shadow module, while offline evaluators and standalone V1.1-style logic can differ in integration behavior. The best current field-log consistency baseline there is adjusted replay data, not raw online point-cloud files.

## Implication for K11-K18

K11-K18 in this repository use offline ATL event tensors and saliency keyframes. Therefore:

- K11 LOAO can support offline model-development evidence.
- K11 LOAO can test whether saliency-keyframe representation recovers the hard alarm under controlled held-out splits.
- K11 LOAO must not be described as proof of online field-log equivalence.
- Deployment claims need matched online point-cloud/log pairs, exact frame IDs, and timestamp alignment.

## Reporting Boundary

Allowed:

```text
Saliency-guided keyframes improve offline LOAO recovery of a previously missed hard alarm.
```

Not allowed:

```text
The offline replay result proves the same behavior in live field operation.
```

## Recommended Future Data Contract

For future field validation, record the following at the exact `process_atl()` input point:

- frame id
- timestamp
- source file or cycle id
- key decision log line
- point-cloud frame checksum or compact hash
- raw and adjusted replay mapping if correction is required

This should be treated as an evidence-chain requirement for online deployment claims.
