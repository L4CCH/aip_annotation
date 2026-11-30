# Corpus statistics

Original export SHA-256 `716b74b3728203b8ce4f3c1d4a2daf2c0d00e36fbc657d1f3098e20ed69705ef`.

Lengths use Python Unicode characters. Context length includes the focal text. A turn was subdivided if it exceeded the preparation character limit. Sampling memberships count toward both strata when they overlap.

## Transcript preprocessing, passage construction, and partitioning

| Statistic | Overall | Development | Test |
| --- | --- | --- | --- |
| Interviews | 1,577 | 1,183 | 394 |
| Interviewee groups | 1,228 | 904 | 324 |
| Turns | 415,533 | 315,767 | 99,766 |
| Interviews with warnings | 167 | 117 | 50 |
| Unknown speaker turns | 278 | 226 | 52 |
| Unresolved speaker turns | 15,218 | 10,443 | 4,775 |
| Subdivided turns | 12,877 | 9,824 | 3,053 |
| Focal passages | 433,748 | 329,743 | 104,005 |
| Turns per interview (mean) | 263.5 | 266.92 | 253.21 |
| Turns per interview (median) | 210 | 213 | 199 |
| Canonical transcript characters (mean) | 83,750.31 | 85,223.27 | 79,327.7 |
| Canonical transcript characters (median) | 72,895 | 73,033 | 72,356 |
| Parser warning counts (no speaker labels) | 81 | 52 | 29 |
| Parser warning counts (non speaker heading) | 49 | 38 | 11 |
| Parser warning counts (unknown speaker text) | 167 | 117 | 50 |

## Table 7. Pooled passage lengths

| Passage group | Passages | Median focal characters | Median context characters |
| --- | --- | --- | --- |
| Full population | 433,748 | 104 | 1,091 |
| Random sample | 150 | 105.5 | 980 |
| Lexical sample | 150 | 983.5 | 2,535.5 |
| Combined sample | 300 | 349 | 1,625 |

## Passage sampling

| Split | Stratum | Population | Selected | Exclusive selections | Median focal characters | Median context characters |
| --- | --- | --- | --- | --- | --- | --- |
| development | random | 329,743 | 75 | 75 | 116 | 1,127 |
| development | candidate | 24,156 | 75 | 75 | 858 | 2,406 |
| development | all selected | — | 150 | — | 346 | 1,579 |
| test | random | 104,005 | 75 | 75 | 98 | 867 |
| test | candidate | 7,226 | 75 | 75 | 1,129 | 2,629 |
| test | all selected | — | 150 | — | 381 | 1,742.5 |

| Split | Selected by both strata |
| --- | --- |
| development | 0 |
| test | 0 |

## Annotation workload

| Statistic | Count |
| --- | --- |
| Assigned passages | 300 |
| Development assigned passages | 150 |
| Test assigned passages | 150 |
| Assigned reviews | 600 |
| Reviewers | 3 |

| Assigned reviews per reviewer | Reviewers |
| --- | --- |
| 200 | 3 |
