# ATL Event-Level Splits

- Generated at: 2026-06-26T10:27:16
- ATL index: `processed/atl_index.csv`
- Seeds: `[0, 1, 2, 3, 4]`

## Seed Summaries

### Seed 0

| Split | Class | Events |
| --- | --- | --- |
| test | alarm | 3 |
| test | safe | 40 |
| train | alarm | 7 |
| train | safe | 120 |
| val | alarm | 3 |
| val | safe | 40 |

### Seed 1

| Split | Class | Events |
| --- | --- | --- |
| test | alarm | 3 |
| test | safe | 40 |
| train | alarm | 7 |
| train | safe | 120 |
| val | alarm | 3 |
| val | safe | 40 |

### Seed 2

| Split | Class | Events |
| --- | --- | --- |
| test | alarm | 3 |
| test | safe | 40 |
| train | alarm | 7 |
| train | safe | 120 |
| val | alarm | 3 |
| val | safe | 40 |

### Seed 3

| Split | Class | Events |
| --- | --- | --- |
| test | alarm | 3 |
| test | safe | 40 |
| train | alarm | 7 |
| train | safe | 120 |
| val | alarm | 3 |
| val | safe | 40 |

### Seed 4

| Split | Class | Events |
| --- | --- | --- |
| test | alarm | 3 |
| test | safe | 40 |
| train | alarm | 7 |
| train | safe | 120 |
| val | alarm | 3 |
| val | safe | 40 |

## Files

- `<REPO_ROOT>\processed\splits\seed0_split.csv`
- `<REPO_ROOT>\processed\splits\seed0_smoke.json`
- `<REPO_ROOT>\processed\splits\seed1_split.csv`
- `<REPO_ROOT>\processed\splits\seed1_smoke.json`
- `<REPO_ROOT>\processed\splits\seed2_split.csv`
- `<REPO_ROOT>\processed\splits\seed2_smoke.json`
- `<REPO_ROOT>\processed\splits\seed3_split.csv`
- `<REPO_ROOT>\processed\splits\seed3_smoke.json`
- `<REPO_ROOT>\processed\splits\seed4_split.csv`
- `<REPO_ROOT>\processed\splits\seed4_smoke.json`

## Few-Shot Files

- `<REPO_ROOT>\processed\splits\seed0_fewshot_alarm5.csv`
- `<REPO_ROOT>\processed\splits\seed1_fewshot_alarm5.csv`
- `<REPO_ROOT>\processed\splits\seed2_fewshot_alarm5.csv`
- `<REPO_ROOT>\processed\splits\seed3_fewshot_alarm5.csv`
- `<REPO_ROOT>\processed\splits\seed4_fewshot_alarm5.csv`

## Warnings

- seed 0: alarm_shots=10 skipped; not enough train alarm events.
- seed 0: alarm_shots=20 skipped; not enough train alarm events.
- seed 0: alarm_shots=50 skipped; not enough train alarm events.
- seed 0: alarm_shots=100 skipped; not enough train alarm events.
- seed 0: alarm_shots=200 skipped; not enough train alarm events.
- seed 1: alarm_shots=10 skipped; not enough train alarm events.
- seed 1: alarm_shots=20 skipped; not enough train alarm events.
- seed 1: alarm_shots=50 skipped; not enough train alarm events.
- seed 1: alarm_shots=100 skipped; not enough train alarm events.
- seed 1: alarm_shots=200 skipped; not enough train alarm events.
- seed 2: alarm_shots=10 skipped; not enough train alarm events.
- seed 2: alarm_shots=20 skipped; not enough train alarm events.
- seed 2: alarm_shots=50 skipped; not enough train alarm events.
- seed 2: alarm_shots=100 skipped; not enough train alarm events.
- seed 2: alarm_shots=200 skipped; not enough train alarm events.
- seed 3: alarm_shots=10 skipped; not enough train alarm events.
- seed 3: alarm_shots=20 skipped; not enough train alarm events.
- seed 3: alarm_shots=50 skipped; not enough train alarm events.
- seed 3: alarm_shots=100 skipped; not enough train alarm events.
- seed 3: alarm_shots=200 skipped; not enough train alarm events.
- seed 4: alarm_shots=10 skipped; not enough train alarm events.
- seed 4: alarm_shots=20 skipped; not enough train alarm events.
- seed 4: alarm_shots=50 skipped; not enough train alarm events.
- seed 4: alarm_shots=100 skipped; not enough train alarm events.
- seed 4: alarm_shots=200 skipped; not enough train alarm events.

## Notes

- Splits are assigned only at event_id level.
- Few-shot subsets alter train alarm counts only; val/test rows are not changed.
