# Reference Revision Log

Date: 2026-07-01

## Source Guide

- `ATL_ACML_reference_format_insertion_guide_v20260701.md`
- Manuscript directory: `paper/acml_submission_v20260701`
- Output PDF: `paper/acml_submission_v20260701/main_reference36.pdf`

## Reference Selection

Selected 36 references from the 40-reference pool:

- Kept: R01--R13, R15--R18, R21--R40.
- Excluded: R14 `wu2022pointtransformerv2`, R19 `yu2022pointbert`, R20 `pang2022pointmae`, R27 `wu2023timesnet`.

Rationale: the kept set preserves the paper's core evidence chain: ATL sensing, single-line/range-view LiDAR context, weak and label-efficient semantic evidence, event-frame/token selection, temporal modeling, long-tail evaluation, risk-control boundaries, synthetic-data limitations, and measured deployment.

## Citation Insertion

- Introduction: ATL vision and multi-line LiDAR context, public 2D range-finder context, and the SICK LMS111-10100 brownfield setup.
- Related Work: ATL/industrial anti-lifting, LiDAR representation, weak and label-efficient semantics, token selection, temporal modeling, long-tail learning, and risk-control methods.
- Method: saliency-guided event frame selection related to adaptive token selection, without claiming reuse of those models.
- Experimental Protocol: FROG context, long-tail metrics, risk-control boundaries, and corruption/stress-test motivation.
- Results: measured ONNX FP32/INT8 deployment framed by efficient inference and TinyML references.
- Discussion: synthetic and counterfactual data restricted to training augmentation, not validation or safety evidence.
- Citation style: body evidence citations were converted to natbib `\citet{...}` commands so the rendered text follows the ACML/JMLR template's narrative author-year form, e.g., `Zhou and Washio (2009)`.

## Installation Information Added

- Sensor model: SICK LMS111-10100.
- Site label: LS-001.
- Laser installation: approximately 1.7 m above the lane, mounted level.
- Neighboring inspection cameras: VC-001 and VC-002, approximately 1.6 m above the lane.
- Boundary: the classifier uses the LiDAR profile sequence, not camera image streams.

## Compile Check

- Compiler: TeX Live 2026 via `latexmk`.
- Command: `latexmk -norc -pdf -interaction=nonstopmode -halt-on-error -synctex=1 -jobname=main_reference36 main.tex`.
- Final page count: 16 pages, including references and appendix.
- Undefined citations: none.
- Undefined references: none.
- Overfull boxes: none found in final log scan.
- Float-too-large warnings: none found in final log scan.

## Bibliography Formatting Note

The printable `references.bib` retains complete author lists, titles, venues, years, page ranges, and DOI fields where available. URL fields were omitted from the printable bibliography to keep 36 references within the 16-page ACML conference-track budget and avoid long-URL line-breaking warnings.
