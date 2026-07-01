# Exact Risk Bound Report

- Generated at: 2026-06-26T15:09:28
- Run prefix: `acml_full_20260626_102640`
- Confidence level: 0.950
- Miss target: 0.001
- False alarm target: 0.001

## Field Certification Boundary

| Target | Zero-failure samples required | Current per-seed test samples |
| --- | --- | --- |
| miss <= target | 2995 | 3 alarm events per seed |
| false alarm <= target | 2995 | 40 safe events per seed |

The current development splits are useful for model comparison, but they cannot certify a field-level risk target of 0.001. With zero observed failures, a 95% one-sided upper bound below 0.001 requires roughly 2995 independent zero-failure samples.

## Certification Status

| Metric | Rows meeting target | Total rows |
| --- | --- | --- |
| miss upper bound <= target | 0 | 135 |
| false alarm upper bound <= target | 0 | 135 |

## Family Summary

| Family | Operating point | Rows | Mean miss | Mean miss upper | Mean FAR | Mean FAR upper | Miss target certified rows | FAR target certified rows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ATL CNN1D | default_prediction | 5 | 0.200 | 0.748 | 0.010 | 0.088 | 0 | 0 |
| ATL CNN1D | false_alarm_target_max_recall | 5 | 0.267 | 0.752 | 0.000 | 0.072 | 0 | 0 |
| ATL CNN1D | recall1_min_false_alarm | 5 | 0.000 | 0.632 | 0.020 | 0.103 | 0 | 0 |
| ATL TCN | default_prediction | 5 | 0.267 | 0.795 | 0.020 | 0.103 | 0 | 0 |
| ATL TCN | false_alarm_target_max_recall | 5 | 0.333 | 0.798 | 0.000 | 0.072 | 0 | 0 |
| ATL TCN | recall1_min_false_alarm | 5 | 0.000 | 0.632 | 0.025 | 0.111 | 0 | 0 |
| ATL Transformer | default_prediction | 5 | 0.333 | 0.819 | 0.015 | 0.096 | 0 | 0 |
| ATL Transformer | false_alarm_target_max_recall | 5 | 0.400 | 0.779 | 0.000 | 0.072 | 0 | 0 |
| ATL Transformer | recall1_min_false_alarm | 5 | 0.000 | 0.632 | 0.030 | 0.116 | 0 | 0 |
| Classical RF | default_prediction | 5 | 0.467 | 0.892 | 0.005 | 0.080 | 0 | 0 |
| Classical RF | false_alarm_target_max_recall | 5 | 0.467 | 0.869 | 0.000 | 0.072 | 0 | 0 |
| Classical RF | recall1_min_false_alarm | 5 | 0.000 | 0.632 | 0.045 | 0.140 | 0 | 0 |
| FROG SSL + CNN1D | default_prediction | 5 | 0.333 | 0.819 | 0.010 | 0.088 | 0 | 0 |
| FROG SSL + CNN1D | false_alarm_target_max_recall | 5 | 0.333 | 0.776 | 0.000 | 0.072 | 0 | 0 |
| FROG SSL + CNN1D | recall1_min_false_alarm | 5 | 0.000 | 0.632 | 0.015 | 0.096 | 0 | 0 |
| FROG SSL + TCN | default_prediction | 5 | 0.333 | 0.798 | 0.025 | 0.111 | 0 | 0 |
| FROG SSL + TCN | false_alarm_target_max_recall | 5 | 0.200 | 0.771 | 0.000 | 0.072 | 0 | 0 |
| FROG SSL + TCN | recall1_min_false_alarm | 5 | 0.000 | 0.632 | 0.035 | 0.124 | 0 | 0 |
| FROG SSL + Transformer | default_prediction | 5 | 0.333 | 0.798 | 0.020 | 0.103 | 0 | 0 |
| FROG SSL + Transformer | false_alarm_target_max_recall | 5 | 0.467 | 0.826 | 0.000 | 0.072 | 0 | 0 |
| FROG SSL + Transformer | recall1_min_false_alarm | 5 | 0.000 | 0.632 | 0.200 | 0.285 | 0 | 0 |
| Ours semantic-motion | default_prediction | 5 | 0.200 | 0.771 | 0.015 | 0.096 | 0 | 0 |
| Ours semantic-motion | false_alarm_target_max_recall | 5 | 0.467 | 0.826 | 0.000 | 0.072 | 0 | 0 |
| Ours semantic-motion | recall1_min_false_alarm | 5 | 0.000 | 0.632 | 0.020 | 0.104 | 0 | 0 |
| Rule baseline | default_prediction | 5 | 1.000 | 1.000 | 0.000 | 0.072 | 0 | 0 |
| Rule baseline | false_alarm_target_max_recall | 5 | 0.933 | 0.997 | 0.000 | 0.072 | 0 | 0 |
| Rule baseline | recall1_min_false_alarm | 5 | 0.000 | 0.632 | 0.170 | 0.282 | 0 | 0 |

## Interpretation

- Observed development metrics and field certification claims are separated.
- Small test sets make exact upper bounds wide even when observed misses or false alarms are zero.
- A recall=1 operating point is still valuable operationally, but it is not a statistical guarantee at 0.001 risk.
- Additional field evidence or much larger independent test sets are required for certification-level claims.
