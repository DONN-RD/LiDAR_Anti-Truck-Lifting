# Semantic Silver Label Audit

- Status: PASS
- Silver rows: 315
- Expected task rows: 315
- Imported rows: 315
- Duplicate silver task_ids: 0
- Missing task_ids: 0
- Status counts: {'silver_consensus_ok': 311, 'silver_partial_or_fallback': 4}
- Silver label types: {'auto_silver_llm_ensemble': 315}
- Imported label types: {'auto_silver_llm_ensemble': 315}
- Beam coverage per task: min=720, max=720
- Total labeled beams: 226800
- Provider failure records: 7

## Label Distribution

| label | beam_count | coverage_fraction |
| --- | --- | --- |
| container | 83546 | 0.3684 |
| chassis | 50728 | 0.2237 |
| wheel | 259 | 0.0011 |
| ground | 40232 | 0.1774 |
| gap | 2745 | 0.0121 |
| noise | 9244 | 0.0408 |
| unknown | 40046 | 0.1766 |

## Source Distribution

| source | beam_count |
| --- | --- |
| high_confidence_rule_guard | 3305 |
| llm_insufficient_or_conflict | 6476 |
| llm_provider_agreement | 217019 |

## Provider Outcomes

| provider | model | ok | count |
| --- | --- | --- | --- |
| provider_a | provider_a-v4-pro | False | 3 |
| provider_a | provider_a-v4-pro | True | 312 |
| provider_b | provider_b3.7-plus | False | 4 |
| provider_b | provider_b3.7-plus | True | 311 |

## Provider Failures

| task_id | provider | model | error |
| --- | --- | --- | --- |
| safe:portatl_safe_0028::kf1 | provider_b | provider_b3.7-plus | URLError: <urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1017)> |
| safe:portatl_safe_0028::kf2 | provider_a | provider_a-v4-pro | URLError: <urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1017)> |
| safe:portatl_safe_0028::kf2 | provider_b | provider_b3.7-plus | URLError: <urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1017)> |
| safe:portatl_safe_0028::kf3 | provider_a | provider_a-v4-pro | URLError: <urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1017)> |
| safe:portatl_safe_0028::kf3 | provider_b | provider_b3.7-plus | URLError: <urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1017)> |
| safe:portatl_safe_0028::kf4 | provider_a | provider_a-v4-pro | URLError: <urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1017)> |
| safe:portatl_safe_0028::kf4 | provider_b | provider_b3.7-plus | URLError: <urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1017)> |

## Interpretation

- These are auto-silver semantic labels, not human semantic gold.
- The imported compatibility file intentionally uses the existing gold_labels field for downstream scripts.
- The four partial/fallback tasks should be retained with status metadata or re-run if a zero-provider-failure corpus is required.
- Pseudo-vs-auto-silver agreement can support weak-label consistency analysis, not manual segmentation accuracy.
