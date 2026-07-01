# LLM Ensemble Semantic Auto-label Report

- Output: `labels\semantic_silver_auto_labels_transport_fix_smoke.jsonl`
- Rows in this run: 1
- Providers: `provider_a, provider_b`
- Dry run: True
- Min agreement: 2
- ProviderA model: `provider_a-v4-pro`
- ProviderB model: `provider_b3.7-plus`
- Status counts: {'silver_consensus_ok': 1}
- Accepted non-unknown beams: 654
- Unknown beams: 66
- Label counts: {'ground': 130, 'unknown': 66, 'container': 328, 'gap': 4, 'chassis': 161, 'noise': 31}

## Boundary

- These outputs are automatic silver labels, not human semantic gold labels.
- By default, conflicting model outputs are downgraded to unknown.
- High-confidence rule guard can preserve gap/noise when models fail or disagree.
- Do not use these labels as final paper gold evidence without a separate validation or audit.
