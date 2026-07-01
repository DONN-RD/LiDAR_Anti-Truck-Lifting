# K12 Keyframe Ablation Index Report

## Generated Variants

| variant | events | keyframes | index |
| --- | --- | --- | --- |
| fixed_k5 | 213 | 5 | processed\ablation_indices\atl_keyframe_index_fixed_k5.csv |
| uniform_k5 | 213 | 5 | processed\ablation_indices\atl_keyframe_index_uniform_k5.csv |
| saliency_k5 | 213 | 5 | processed\ablation_indices\atl_keyframe_index_saliency_k5.csv |
| saliency_k8 | 213 | 8 | processed\ablation_indices\atl_keyframe_index_saliency_k8.csv |
| saliency_window_k12 | 213 | 12 | processed\ablation_indices\atl_keyframe_index_saliency_window_k12.csv |

## P0 Selected Frames

| variant | source frames | keyframes | selected indices | mean selected saliency |
| --- | --- | --- | --- | --- |
| fixed_k5 | 1238 | 5 | 0;309;618;928;1237 | 0.408977 |
| uniform_k5 | 1238 | 5 | 124;371;618;866;1113 | 0.396797 |
| saliency_k5 | 1238 | 5 | 56;472;726;927;1105 | 0.854598 |
| saliency_k8 | 1238 | 8 | 56;223;318;472;726;927;1069;1105 | 0.735939 |
| saliency_window_k12 | 1238 | 12 | 40;41;48;49;50;51;55;56;1101;1102;1103;1105 | 1.121948 |

## Boundary

- K12 changes only keyframe representation; the event labels and LOAO splits remain unchanged.
- The saliency score is label-free and uses temporal change plus beam gradient.
- Extra frames in k8/k12 variants receive event supervision; beam semantic auxiliary labels remain limited to confirmed keyframes.
- These tensors are offline processed artifacts and are not field-safety certification evidence.
