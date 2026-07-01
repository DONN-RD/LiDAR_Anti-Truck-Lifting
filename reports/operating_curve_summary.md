# Threshold Operating Curve Summary

- Generated at: 2026-06-26T15:08:28
- Run prefix: `acml_full_20260626_102640`
- Prediction runs: 45
- Curve rows: 45045

## Best AUPRC Run

- `acml_full_20260626_102640_classical_rf_seed4` AUPRC=1.000000

## Recall=1 False Alarm Summary By Family

| Family | Runs | Mean recall=1 FAR | Min recall=1 FAR |
| --- | --- | --- | --- |
| ATL CNN1D | 5 | 0.020000 | 0.0 |
| ATL TCN | 5 | 0.025000 | 0.0 |
| ATL Transformer | 5 | 0.030000 | 0.0 |
| Classical RF | 5 | 0.045000 | 0.0 |
| FROG SSL + CNN1D | 5 | 0.015000 | 0.0 |
| FROG SSL + TCN | 5 | 0.035000 | 0.0 |
| FROG SSL + Transformer | 5 | 0.200000 | 0.0 |
| Ours semantic-motion | 5 | 0.020000 | 0.0 |
| Rule baseline | 5 | 0.170000 | 0.05 |

## Interpretation

- These are development operating points from small held-out event splits.
- A recall=1 point on 3 alarm events per seed does not certify field miss risk.
- Use scripts/68_exact_risk_report.py for exact binomial risk bounds.
