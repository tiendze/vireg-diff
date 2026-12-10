## Ghép cặp

| config | subset | split | n_gold | R@1 | R@3 | R@5 | MRR | P | R | F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| full_a4_dev | all | dev | 50 | 0.886 | 0.977 | 1.000 | 0.934 | 0.644 | 0.760 | 0.697 |
| full_a4_dev | easy | dev | 50 | 0.923 | 1.000 | 1.000 | 0.949 | 0.857 | 0.923 | 0.889 |
| full_a4_dev | hard | dev | 50 | 0.871 | 0.968 | 1.000 | 0.927 | 0.565 | 0.703 | 0.627 |
| full_coverage | all | dev | 50 | 0.886 | 0.977 | 1.000 | 0.934 | 0.778 | 0.840 | 0.808 |
| full_coverage | easy | dev | 50 | 0.923 | 1.000 | 1.000 | 0.949 | 0.857 | 0.923 | 0.889 |
| full_coverage | hard | dev | 50 | 0.871 | 0.968 | 1.000 | 0.927 | 0.750 | 0.811 | 0.779 |
| full_coverage_idf | all | dev | 50 | 0.886 | 0.977 | 1.000 | 0.934 | 0.800 | 0.880 | 0.838 |
| full_coverage_idf | easy | dev | 50 | 0.923 | 1.000 | 1.000 | 0.949 | 0.857 | 0.923 | 0.889 |
| full_coverage_idf | hard | dev | 50 | 0.871 | 0.968 | 1.000 | 0.927 | 0.780 | 0.865 | 0.821 |

## Phân loại

| config | subset | split | n_gold | macro-F1 | coarse_acc | F1_REWORDED |
| --- | --- | --- | --- | --- | --- | --- |
| full_a4_dev | all | dev | 50 | 0.492 | 0.720 | 0.000 |
| full_a4_dev | easy | dev | 50 | 0.667 | 0.923 | — |
| full_a4_dev | hard | dev | 50 | 0.395 | 0.649 | 0.000 |
| full_coverage | all | dev | 50 | 0.555 | 0.800 | 0.000 |
| full_coverage | easy | dev | 50 | 0.667 | 0.923 | — |
| full_coverage | hard | dev | 50 | 0.474 | 0.757 | 0.000 |
| full_coverage_idf | all | dev | 50 | 0.571 | 0.840 | 0.000 |
| full_coverage_idf | easy | dev | 50 | 0.667 | 0.923 | — |
| full_coverage_idf | hard | dev | 50 | 0.498 | 0.811 | 0.000 |

## Phát hiện, trích dẫn, chi phí

| config | subset | split | n_gold | det_R | det_P | node_P | node_R | node_F1 | cit_valid | cit_n | n_calls | prompt_tok | completion_tok | latency_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| full_a4_dev | all | dev | 50 | 0.700 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 104 | 276 | 635103 | 85203 | 764366 |
| full_a4_dev | easy | dev | 50 | 0.667 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 27 | — | — | — | — |
| full_a4_dev | hard | dev | 50 | 0.703 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 79 | — | — | — | — |
| full_coverage | all | dev | 50 | 0.800 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 102 | 279 | 640157 | 84865 | 794772 |
| full_coverage | easy | dev | 50 | 0.667 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 26 | — | — | — | — |
| full_coverage | hard | dev | 50 | 0.811 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 76 | — | — | — | — |
| full_coverage_idf | all | dev | 50 | 0.850 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 102 | 277 | 633256 | 84450 | 813118 |
| full_coverage_idf | easy | dev | 50 | 0.667 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 26 | — | — | — | — |
| full_coverage_idf | hard | dev | 50 | 0.865 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 76 | — | — | — | — |

## Gián tiếp

| config | subset | split | n_gold | n | R | P |
| --- | --- | --- | --- | --- | --- | --- |
| full_a4_dev | all | dev | 50 | 7 | 1.000 | 1.000 |
| full_a4_dev | easy | dev | 50 | 1 | 1.000 | 1.000 |
| full_a4_dev | hard | dev | 50 | 6 | — | — |
| full_coverage | all | dev | 50 | 7 | 1.000 | 1.000 |
| full_coverage | easy | dev | 50 | 1 | 1.000 | 1.000 |
| full_coverage | hard | dev | 50 | 6 | — | — |
| full_coverage_idf | all | dev | 50 | 7 | 1.000 | 1.000 |
| full_coverage_idf | easy | dev | 50 | 1 | 1.000 | 1.000 |
| full_coverage_idf | hard | dev | 50 | 6 | — | — |
