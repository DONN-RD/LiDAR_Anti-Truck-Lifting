# Label Studio Semantic Export Import

- Output: `labels\gold_label_tasks_auto_silver.jsonl`
- Tasks: 315
- Completed tasks: 315
- Gold spans: 6918
- Label types: {'auto_silver_llm_ensemble': 315}

Next validation command:

`conda run -n atl_lidar --no-capture-output python -u scripts\66_validate_pseudo_labels.py --config configs\paths.yaml --pseudo labels\pseudo_labels.jsonl --gold labels\gold_label_tasks_auto_silver.jsonl`
