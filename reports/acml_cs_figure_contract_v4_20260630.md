# ACML CS-Style Figure/Table Contract v4

Core conclusion: saliency-guided 8-keyframe TCN recovers the hard P0 alarm under full leave-one-alarm-out evaluation; the layered policy and CPU artifact measurements support only a bounded development-stage claim.

Archetype: schematic-led composite for Fig. 1 and quantitative grid/evidence matrix for Figs. 2-4.

Backend: Python/matplotlib only.

Typography: Times New Roman serif family for ACML/computer-science paper compatibility; SVG text remains editable.

Design choices:
- Use aligned rounded rectangles only as compact information containers.
- Move exact numeric evidence into companion ACML booktabs tables; keep figure callouts small.
- Use vector icons for data, saliency, TCN, policy, review, speed, supported, and unsupported states.
- Keep saliency K8/navy as the main method color throughout.
- Reserve red for false alarms, stops, and limitations.
- Keep controls and unsupported claims visible but visually quieter than the main positive result.

Figure map:
- Fig. 1: method overview, evaluation protocol, and P0 keyframe selection.
- Fig. 2: evidence ladder and explicit claim boundary.
- Fig. 3: keyframe ablation with semantic and few-shot controls.
- Fig. 4: policy thresholds, score band, deployment latency, and robustness limits.

Generated figure artifacts:

- fig_acml01_method_overview_v4: paper/figures/acml_cs_v4/fig_acml01_method_overview_v4.svg;paper/figures/acml_cs_v4/fig_acml01_method_overview_v4.pdf;paper/figures/acml_cs_v4/fig_acml01_method_overview_v4.png;paper/figures/acml_cs_v4/fig_acml01_method_overview_v4.tiff
- fig_acml02_evidence_ladder_v4: paper/figures/acml_cs_v4/fig_acml02_evidence_ladder_v4.svg;paper/figures/acml_cs_v4/fig_acml02_evidence_ladder_v4.pdf;paper/figures/acml_cs_v4/fig_acml02_evidence_ladder_v4.png;paper/figures/acml_cs_v4/fig_acml02_evidence_ladder_v4.tiff
- fig_acml03_ablation_controls_v4: paper/figures/acml_cs_v4/fig_acml03_ablation_controls_v4.svg;paper/figures/acml_cs_v4/fig_acml03_ablation_controls_v4.pdf;paper/figures/acml_cs_v4/fig_acml03_ablation_controls_v4.png;paper/figures/acml_cs_v4/fig_acml03_ablation_controls_v4.tiff
- fig_acml04_policy_deployment_limits_v4: paper/figures/acml_cs_v4/fig_acml04_policy_deployment_limits_v4.svg;paper/figures/acml_cs_v4/fig_acml04_policy_deployment_limits_v4.pdf;paper/figures/acml_cs_v4/fig_acml04_policy_deployment_limits_v4.png;paper/figures/acml_cs_v4/fig_acml04_policy_deployment_limits_v4.tiff

Generated LaTeX tables:

- table_acml_dataset_protocol_v4: paper/tables/acml_cs_v4/table_acml_dataset_protocol_v4.tex
- table_acml_evidence_boundary_v4: paper/tables/acml_cs_v4/table_acml_evidence_boundary_v4.tex
- table_acml_keyframe_ablation_v4: paper/tables/acml_cs_v4/table_acml_keyframe_ablation_v4.tex
- table_acml_controls_limits_v4: paper/tables/acml_cs_v4/table_acml_controls_limits_v4.tex
- table_acml_policy_v4: paper/tables/acml_cs_v4/table_acml_policy_v4.tex
- table_acml_deployment_v4: paper/tables/acml_cs_v4/table_acml_deployment_v4.tex

LaTeX snippets: paper/latex/acml_cs_v4/acml_v4_figures_tables_snippets.tex
