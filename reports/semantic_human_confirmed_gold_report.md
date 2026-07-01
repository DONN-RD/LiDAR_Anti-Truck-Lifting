# Human-confirmed Semantic Gold Labels

- Input: `labels\gold_label_tasks_auto_silver.jsonl`
- Output: `labels\gold_label_tasks_human_confirmed.jsonl`
- Rows: 315
- Completed rows: 315
- Semantic spans: 6918
- Class task counts: {'alarm': 65, 'safe': 250}
- Label types before promotion: {'auto_silver_llm_ensemble': 315}
- Label type after promotion: `human_confirmed_semantic_gold`
- Reviewer: `project_user`
- Review note: `user_confirmed_all_semantic_tasks`
- Promoted at: 2026-06-28T10:48:33

## Scientific Boundary

- These labels can now be used as the human-confirmed semantic gold subset for beam-level semantics.
- Provenance remains LLM-assisted prelabeling followed by full human confirmation.
- The confirmed subset covers 63 events and 315 keyframes, not every keyframe from all 213 events.
- Event-level alarm/safe labels remain the folder-derived supervised labels.
