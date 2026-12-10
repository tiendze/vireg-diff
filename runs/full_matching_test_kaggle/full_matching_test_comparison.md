## Ghép cặp

| config | subset | split | n_gold | R@1 | R@3 | R@5 | MRR | P | R | F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| full | all | test | 510 | 0.836 | 0.951 | 0.986 | 0.894 | 0.645 | 0.716 | 0.678 |
| full | easy | test | 510 | 0.970 | 1.000 | 1.000 | 0.981 | 0.873 | 0.899 | 0.886 |
| full | hard | test | 510 | 0.782 | 0.931 | 0.980 | 0.859 | 0.591 | 0.672 | 0.629 |
| full_coverage | all | test | 510 | 0.836 | 0.951 | 0.986 | 0.894 | 0.700 | 0.802 | 0.748 |
| full_coverage | easy | test | 510 | 0.970 | 1.000 | 1.000 | 0.981 | 0.913 | 0.949 | 0.931 |
| full_coverage | hard | test | 510 | 0.782 | 0.931 | 0.980 | 0.859 | 0.654 | 0.766 | 0.705 |
| full_coverage_idf | all | test | 510 | 0.836 | 0.951 | 0.986 | 0.894 | 0.698 | 0.804 | 0.747 |
| full_coverage_idf | easy | test | 510 | 0.970 | 1.000 | 1.000 | 0.981 | 0.903 | 0.939 | 0.921 |
| full_coverage_idf | hard | test | 510 | 0.782 | 0.931 | 0.980 | 0.859 | 0.652 | 0.771 | 0.707 |

## Phân loại

| config | subset | split | n_gold | macro-F1 | coarse_acc | F1_REWORDED |
| --- | --- | --- | --- | --- | --- | --- |
| full | all | test | 510 | 0.521 | 0.661 | 0.233 |
| full | easy | test | 510 | 0.544 | 0.838 | 0.286 |
| full | hard | test | 510 | 0.433 | 0.618 | 0.222 |
| full_coverage | all | test | 510 | 0.562 | 0.739 | 0.340 |
| full_coverage | easy | test | 510 | 0.557 | 0.879 | 0.250 |
| full_coverage | hard | test | 510 | 0.483 | 0.706 | 0.359 |
| full_coverage_idf | all | test | 510 | 0.566 | 0.741 | 0.340 |
| full_coverage_idf | easy | test | 510 | 0.542 | 0.869 | 0.250 |
| full_coverage_idf | hard | test | 510 | 0.488 | 0.710 | 0.359 |

## Phát hiện, trích dẫn, chi phí

| config | subset | split | n_gold | det_R | det_P | node_P | node_R | node_F1 | cit_valid | cit_n | n_calls | prompt_tok | completion_tok | latency_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| full | all | test | 510 | 0.674 | 0.993 | 0.988 | 0.990 | 0.989 | 1.000 | 863 | 276 | 635103 | 85203 | 764366 |
| full | easy | test | 510 | 0.741 | 0.909 | 0.847 | 0.926 | 0.885 | 1.000 | 195 | — | — | — | — |
| full | hard | test | 510 | 0.669 | 1.000 | 1.000 | 0.996 | 0.998 | 1.000 | 675 | — | — | — | — |
| full_coverage | all | test | 510 | 0.765 | 0.991 | 0.989 | 0.992 | 0.990 | 1.000 | 872 | 279 | 640157 | 84865 | 794772 |
| full_coverage | easy | test | 510 | 0.778 | 0.875 | 0.862 | 0.926 | 0.893 | 1.000 | 197 | — | — | — | — |
| full_coverage | hard | test | 510 | 0.764 | 1.000 | 1.000 | 0.997 | 0.999 | 1.000 | 677 | — | — | — | — |
| full_coverage_idf | all | test | 510 | 0.767 | 0.991 | 0.989 | 0.992 | 0.990 | 1.000 | 872 | 277 | 633256 | 84450 | 813118 |
| full_coverage_idf | easy | test | 510 | 0.741 | 0.870 | 0.862 | 0.926 | 0.893 | 1.000 | 198 | — | — | — | — |
| full_coverage_idf | hard | test | 510 | 0.769 | 1.000 | 1.000 | 0.997 | 0.999 | 1.000 | 679 | — | — | — | — |

## Gián tiếp

| config | subset | split | n_gold | n | R | P |
| --- | --- | --- | --- | --- | --- | --- |
| full | all | test | 510 | 111 | 0.385 | 0.714 |
| full | easy | test | 510 | 15 | 1.000 | 1.000 |
| full | hard | test | 510 | 96 | 0.111 | 0.333 |
| full_coverage | all | test | 510 | 111 | 0.385 | 0.833 |
| full_coverage | easy | test | 510 | 15 | 1.000 | 1.000 |
| full_coverage | hard | test | 510 | 96 | 0.111 | 0.500 |
| full_coverage_idf | all | test | 510 | 111 | 0.385 | 0.833 |
| full_coverage_idf | easy | test | 510 | 15 | 1.000 | 1.000 |
| full_coverage_idf | hard | test | 510 | 96 | 0.111 | 0.500 |
