# ATL/FROG Data Audit

- Generated at: 2026-06-26T10:26:40
- ATL manifest: `<REPO_ROOT>\processed\atl_manifest.csv`
- FROG manifest: `<REPO_ROOT>\processed\frog_manifest.csv`
- Limit files: `none`

## ATL Summary

| Metric | Value |
| --- | --- |
| ATL files | 213 |
| Alarm files/events | 13 |
| Safe files/events | 200 |
| Safe/alarm ratio | 15.385 |
| Total bytes | 215891989 |
| Unique event_id | 213 |

## ATL Classes

| Class | Files |
| --- | --- |
| safe | 200 |
| alarm | 13 |

## ATL Extensions

| Extension | Files |
| --- | --- |
| .log | 193 |
| .txt | 20 |

## ATL Event Boundary Heuristic

| Boundary source | Files |
| --- | --- |
| single_file_in_class_dir | 213 |

## FROG Summary

| Metric | Value |
| --- | --- |
| FROG files | 2 |
| Total bytes | 508890164 |
| Split hints | test, train+val |

## FROG Extensions

| Extension | Files |
| --- | --- |
| .h5 | 2 |

## Warnings And Decisions

- No train/val/test split is written in Phase B; Phase D owns event-level splits.
- No duplicate ATL event_id values were observed in this scan.
- Raw data were not modified.
