# ACML Science-Style Figure Contract

Core conclusion: saliency-guided 8-keyframe representation with TCN recovers the hard P0 alarm under full LOAO and supports a development-stage layered operating policy.

Figure archetypes:
- Fig. 1: schematic-led composite for data, saliency keyframes, model architecture, and policy thresholds.
- Fig. 2: schematic-led evidence flow from K11 to bounded ACML claim.
- Fig. 3: quantitative grid for K12 ablation, P0 score, K13 negative control, and K16 supplementary few-shot behavior.
- Fig. 4: mixed policy/limitation/deployment figure for K14, K15, and K17.

Target journal/output: ACML submission with restrained Science-like styling; SVG is the primary editable format, with PDF, PNG, and TIFF secondary exports.

Backend: Python/matplotlib only.

Evidence hierarchy:
- Hero evidence: K12 saliency_k8 reaches 13/13 alarms and P0 detection.
- Validation evidence: K14 layered notify/stop operating policy.
- Controls and limitations: K13 semantic auxiliary negative control, K15 perturbation fragility, K16 few-shot instability.
- Deployment evidence: K17 ONNX FP32 and INT8 QLinear measured CPU artifact latency.

Reviewer risks handled in the figures: small alarm count, offline LOAO scope, no field 0.001 certification, no replay/live equivalence, no semantic-causality claim, and no robustness claim.

Generated artifacts:

- fig_acml01_architecture: paper/figures/acml_science/fig_acml01_architecture.svg;paper/figures/acml_science/fig_acml01_architecture.pdf;paper/figures/acml_science/fig_acml01_architecture.png;paper/figures/acml_science/fig_acml01_architecture.tiff
- fig_acml02_evidence_flow: paper/figures/acml_science/fig_acml02_evidence_flow.svg;paper/figures/acml_science/fig_acml02_evidence_flow.pdf;paper/figures/acml_science/fig_acml02_evidence_flow.png;paper/figures/acml_science/fig_acml02_evidence_flow.tiff
- fig_acml03_ablation: paper/figures/acml_science/fig_acml03_ablation.svg;paper/figures/acml_science/fig_acml03_ablation.pdf;paper/figures/acml_science/fig_acml03_ablation.png;paper/figures/acml_science/fig_acml03_ablation.tiff
- fig_acml04_policy_limits_deployment: paper/figures/acml_science/fig_acml04_policy_limits_deployment.svg;paper/figures/acml_science/fig_acml04_policy_limits_deployment.pdf;paper/figures/acml_science/fig_acml04_policy_limits_deployment.png;paper/figures/acml_science/fig_acml04_policy_limits_deployment.tiff
