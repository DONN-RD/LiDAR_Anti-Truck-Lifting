# Framework Comparison

- Run prefix: `acml_full_20260626_102640`
- Comparison basis: event-level test predictions across seed0-4.
- Safety priority: alarm recall, false alarm rate, balanced accuracy, AUPRC.

## Conclusion

Ours does not exceed the strongest existing method by mean balanced accuracy; best is ATL CNN1D with BA=0.895, while Ours has BA=0.892.

The proposed semantic-motion framework is competitive and has lower recall variance than ATL CNN1D in this run, but it does not strictly outperform the strongest ATL-only CNN1D baseline. It outperforms the temporal and FROG-transfer variants by mean balanced accuracy, while FROG SSL transfer does not provide a stable aggregate gain here.

## Family Summary

| Family | Rows | Alarm recall mean +/- std | False alarm mean +/- std | Balanced accuracy mean +/- std | AUPRC mean |
| --- | --- | --- | --- | --- | --- |
| Rule baseline | 5 | 0.000 +/- 0.000 | 0.000 +/- 0.000 | 0.500 +/- 0.000 | 0.495 |
| Classical RF | 5 | 0.533 +/- 0.298 | 0.005 +/- 0.011 | 0.764 +/- 0.148 | 0.812 |
| ATL CNN1D | 5 | 0.800 +/- 0.298 | 0.010 +/- 0.022 | 0.895 +/- 0.145 | 0.947 |
| ATL TCN | 5 | 0.733 +/- 0.279 | 0.020 +/- 0.027 | 0.857 +/- 0.128 | 0.918 |
| ATL Transformer | 5 | 0.667 +/- 0.333 | 0.015 +/- 0.022 | 0.826 +/- 0.164 | 0.869 |
| FROG SSL + CNN1D | 5 | 0.667 +/- 0.333 | 0.010 +/- 0.022 | 0.828 +/- 0.161 | 0.944 |
| FROG SSL + TCN | 5 | 0.667 +/- 0.408 | 0.025 +/- 0.025 | 0.821 +/- 0.197 | 0.919 |
| FROG SSL + Transformer | 5 | 0.667 +/- 0.408 | 0.020 +/- 0.027 | 0.823 +/- 0.199 | 0.773 |
| Ours semantic-motion | 5 | 0.800 +/- 0.183 | 0.015 +/- 0.022 | 0.892 +/- 0.081 | 0.918 |

## Paired Seed Deltas: Ours Minus Comparator

| Comparator | Matched seeds | Delta recall | Delta false alarm | Delta balanced accuracy | Delta AUPRC | Ours better BA |
| --- | --- | --- | --- | --- | --- | --- |
| Rule baseline | 5 | 0.800 | 0.015 | 0.392 | 0.423 | 5/5 |
| Classical RF | 5 | 0.267 | 0.010 | 0.128 | 0.106 | 2/5 |
| FROG SSL + TCN | 5 | 0.133 | -0.010 | 0.072 | -0.001 | 2/5 |
| FROG SSL + Transformer | 5 | 0.133 | -0.005 | 0.069 | 0.144 | 2/5 |
| ATL Transformer | 5 | 0.133 | 0.000 | 0.067 | 0.049 | 2/5 |
| FROG SSL + CNN1D | 5 | 0.133 | 0.005 | 0.064 | -0.027 | 2/5 |
| ATL TCN | 5 | 0.067 | -0.005 | 0.036 | 0.000 | 1/5 |
| ATL CNN1D | 5 | 0.000 | 0.005 | -0.003 | -0.029 | 1/5 |

## Bootstrap CI Output

- Detailed CI table: `reports/tables/table2_bootstrap_ci.csv`
- Updated main table: `reports/tables/table2_main_results.csv`
