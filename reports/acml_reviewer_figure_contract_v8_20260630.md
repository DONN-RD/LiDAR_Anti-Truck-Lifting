# ACML reviewer-oriented figure contract v8

Date: 2026-06-30

Core conclusion: saliency-guided event representation provides the main LOAO recovery evidence; system geometry, ablation controls, stress maps, policy operating points, and semantic support figures define the scope of the claim.

Design changes from v7:
- replaced the abstract Fig. 1 workflow boxes with a physical single-line LiDAR geometry schematic;
- replaced the crowded Fig. 2 scatter/direct-label panel with a LOAO recovery-count panel;
- replaced the Fig. 3 stress curve with a dropout stress map;
- replaced the Fig. 4 operating curve with discrete policy operating points;
- added a supporting semantic beam-profile/keyframe-stack figure from local human-confirmed labels;
- kept implementation-count tags out of visible figure text;
- exported source data for every quantitative panel.

Figures:
- `fig_acml01_system_geometry_v8`: SVG/PDF/PNG/TIFF
- `fig_acml02_main_evidence_v8`: SVG/PDF/PNG/TIFF
- `fig_acml03_ablation_controls_v8`: SVG/PDF/PNG/TIFF
- `fig_acml04_policy_deployment_v8`: SVG/PDF/PNG/TIFF
- `fig_acmlS01_semantic_support_v8`: SVG/PDF/PNG/TIFF

Tables:
- `paper\tables\acml_reviewer_v8\table_acml_v8_representation_evidence.tex`
- `paper\tables\acml_reviewer_v8\table_acml_v8_policy_evidence.tex`
- `paper\tables\acml_reviewer_v8\acml_reviewer_v8_table_manifest.csv`

Figure manifest: `paper\figures\acml_reviewer_v8\acml_reviewer_v8_figure_manifest.csv`
LaTeX snippet: `paper\latex\acml_reviewer_v8\acml_v8_figures_tables_snippets.tex`

QA note: figure text uses manuscript-level labels; source data retains original implementation identifiers for auditability.
