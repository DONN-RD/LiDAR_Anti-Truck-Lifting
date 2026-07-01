# Leave-one-alarm-style Audit

| event_id | test_appearances | detected_count | mean_score | min_score | families | status |
| --- | --- | --- | --- | --- | --- | --- |
| alarm:portatl_alarm_0001 | 9 | 3 | 0.3617694444444444 | 0.005649 | ATL CNN1D;ATL TCN;ATL Transformer;Classical RF;FROG SSL CNN1D;FROG SSL TCN;FROG SSL Transformer;Ours semantic-motion;Rule baseline | existing_seed_test_audit_not_true_loao_retraining |
| alarm:portatl_alarm_0002 | 18 | 6 | 0.41240066666666664 | 0.007733 | ATL CNN1D;ATL TCN;ATL Transformer;Classical RF;FROG SSL CNN1D;FROG SSL TCN;FROG SSL Transformer;Ours semantic-motion;Rule baseline | existing_seed_test_audit_not_true_loao_retraining |

## Boundary

- This script audits existing seed test predictions by alarm event.
- It is not a true leave-one-alarm-out retraining experiment.
- A true LOAO claim requires retraining models with one alarm event held out each fold.
