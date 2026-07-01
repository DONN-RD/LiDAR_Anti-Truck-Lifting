# LLM Ensemble Semantic Auto-label Report

- Output: `labels\semantic_silver_auto_labels.jsonl`
- Rows in this run: 4
- Providers: `provider_a, provider_b`
- Dry run: False
- Min agreement: 2
- ProviderA model: `provider_a-v4-pro`
- ProviderB model: `provider_b3.7-plus`
- Status counts: {'silver_consensus_ok': 4}
- Accepted non-unknown beams: 2493
- Unknown beams: 387
- Label counts: {'ground': 520, 'unknown': 387, 'container': 1175, 'gap': 27, 'chassis': 676, 'wheel': 6, 'noise': 89}

## Boundary

- These outputs are automatic silver labels, not human semantic gold labels.
- By default, conflicting model outputs are downgraded to unknown.
- High-confidence rule guard can preserve gap/noise when models fail or disagree.
- Do not use these labels as final paper gold evidence without a separate validation or audit.
