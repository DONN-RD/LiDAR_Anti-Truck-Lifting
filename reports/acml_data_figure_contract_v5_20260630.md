# ACML v5 data-first figure contract

Date: 2026-06-30

This version removes the previous icon-heavy/flowchart-style main figures and uses only table-backed panels.
Each panel has an exported source-data CSV and categorical encodings are accompanied by legends.

## Main figures
- `fig_acml01_main_evidence_v5`: formats pdf, png, svg, tiff; source data in `paper\figures\acml_data_v5\source_data`.
- `fig_acml02_operating_policy_v5`: formats pdf, png, svg, tiff; source data in `paper\figures\acml_data_v5\source_data`.
- `fig_acml03_controls_limits_v5`: formats pdf, png, svg, tiff; source data in `paper\figures\acml_data_v5\source_data`.

## Tables
- `paper\tables\acml_data_v5\table_acml_v5_keyframe_evidence.tex`
- `paper\tables\acml_data_v5\table_acml_v5_policy_evidence.tex`
- `paper\tables\acml_data_v5\table_acml_v5_controls_evidence.tex`
- `paper\tables\acml_data_v5\acml_data_v5_table_manifest.csv`

## Manifest and LaTeX
- Figure manifest: `paper\figures\acml_data_v5\acml_data_v5_figure_manifest.csv`
- LaTeX snippet: `paper\latex\acml_data_v5\acml_v5_figures_tables_snippets.tex`

## Scope boundary
- The main-text figure set emphasizes LOAO recovery, P0 recovery, threshold trade-offs, controls, stress limits, and deployment latency.
- Claim-boundary prose and method-flow exposition should be carried by tables, captions, or supplementary material rather than large text blocks inside the main figures.
