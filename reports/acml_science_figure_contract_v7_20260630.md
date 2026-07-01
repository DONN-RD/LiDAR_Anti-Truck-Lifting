# ACML Science-style figure contract v7

Date: 2026-06-30

Core conclusion: saliency-guided event representation provides the main LOAO recovery evidence, while semantic controls, stress tests, policy calibration, and deployment reporting define the supported boundary.

Design changes from v6:
- removed large illustrative scene-style panels;
- reduced empty space through compact 2x2 / 3-panel Science-style layouts;
- made all arrows and plotted lines carry explicit labels or legends;
- kept implementation-count tags out of visible figure text;
- exported source data for every quantitative panel.

Figures:
- `fig_acml01_study_design_v7`: SVG/PDF/PNG/TIFF
- `fig_acml02_main_evidence_v7`: SVG/PDF/PNG/TIFF
- `fig_acml03_ablation_controls_v7`: SVG/PDF/PNG/TIFF
- `fig_acml04_policy_deployment_v7`: SVG/PDF/PNG/TIFF

Tables:
- `paper\tables\acml_science_v7\table_acml_v7_representation_evidence.tex`
- `paper\tables\acml_science_v7\table_acml_v7_policy_evidence.tex`
- `paper\tables\acml_science_v7\acml_science_v7_table_manifest.csv`

Figure manifest: `paper\figures\acml_science_v7\acml_science_v7_figure_manifest.csv`
LaTeX snippet: `paper\latex\acml_science_v7\acml_v7_figures_tables_snippets.tex`

QA note: figure text uses manuscript-level labels; source data retains original implementation identifiers for auditability.
