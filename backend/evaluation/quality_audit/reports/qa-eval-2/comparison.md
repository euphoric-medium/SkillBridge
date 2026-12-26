# 20-job vs 32-job catalogue (qa-eval-2)

Ranking hybrid-1 (semantic 0.60, skills 0.40, experimental, uncalibrated); skills skills-2 (required 0.70, preferred 0.30, related 0.50, uncalibrated); embedding model all-MiniLM-L6-v2@1110a243fdf4+onnx. Same algorithm and thresholds in both runs.

Labels: one author, written before ranking the 32-job catalogue, not reviewed blind by a second person. Treat this as an internal check, not an independent benchmark.

## Averages over 18 candidates

| Metric | 20 jobs | 32 jobs | Mean change, 95% CI |
|---|---|---|---|
| P@5 | 0.4556 | 0.6556 | (0.1444, 0.2556) |
| R@5 | 0.9167 | 0.887 | (-0.1167, 0.0794) |
| NDCG@5 | 0.9139 | 0.9472 | (-0.0154, 0.0984) |
| Best possible P@5 | 0.4889 | 0.7333 | |

Relevant jobs in top 5, all candidates: 41 -> 59.  
Top-5 jobs labelled 0 or 1: 49 -> 31 (4 of them new jobs).

Recall@5 has a larger denominator on 32 jobs (more relevant jobs per candidate), so compare it with the relevant-in-top-5 counts.

## Dataset verification

- candidates: True
- same candidates as qa eval 1: True
- jobs 20: True
- jobs 32: True
- qa eval 1 labels unchanged: True
- new labels 44: True
- labels reference catalogue jobs: True
- labels in range: True
- candidate count: 18
- labelled pairs 20: 91
- labelled pairs 32: 135
- new labelled pairs: 44
- pairs 32: 576

## Candidate wins, ties and regressions (32 jobs vs 20)

| Metric | Wins | Ties | Regressions |
|---|---|---|---|
| P@5 | 15 | 3 | 0 |
| R@5 | 1 | 12 | 5 |
| NDCG@5 | 7 | 3 | 8 |

## Groups

| Group | Candidates | P@5 | R@5 | NDCG@5 |
|---|---|---|---|---|
| previously unsupported | q06, q15, q16 | 0.2 -> 0.4667 | 0.5 -> 0.6984 | 0.6342 -> 0.9014 |
| no new relevant job | q07, q17 | 0.5 -> 0.5 | 1.0 -> 1.0 | 0.9553 -> 0.9183 |

## Per candidate

Top 5 as job number (label); * marks a new job.

| Candidate | Match state | P@5 | NDCG@5 | Top 5, 20 jobs | Top 5, 32 jobs |
|---|---|---|---|---|---|
| q01 frontend | strong -> strong | 0.6 -> 0.8 | 0.9718 -> 1.0 | 006 (3); 007 (3); 008 (2); 009 (1); 003 (0) | 006 (3); 007 (3); 029* (3); 008 (2); 009 (1) |
| q02 frontend | strong -> strong | 0.6 -> 0.8 | 0.9602 -> 0.968 | 008 (3); 007 (2); 006 (2); 005 (0); 003 (0) | 008 (3); 007 (2); 006 (2); 029* (2); 021* (0) |
| q03 frontend | strong -> strong | 0.4 -> 0.6 | 0.9885 -> 0.9686 | 007 (3); 006 (2); 003 (0); 008 (1); 009 (1) | 029* (3); 007 (3); 006 (2); 003 (0); 008 (1) |
| q04 backend | strong -> strong | 0.4 -> 0.6 | 1.0 -> 0.9286 | 003 (3); 009 (2); 001 (1); 007 (1); 005 (1) | 003 (3); 009 (2); 026* (2); 001 (1); 007 (1) |
| q05 backend | strong -> strong | 0.6 -> 0.8 | 1.0 -> 0.9555 | 004 (3); 012 (3); 011 (3); 005 (1); 001 (1) | 004 (3); 012 (3); 011 (3); 023* (2); 005 (1) |
| q06 backend | partial -> strong | 0.4 -> 0.6 | 0.7215 -> 0.8727 | 001 (2); 005 (2); 018 (1); 015 (1); 010 (0) | 026* (3); 001 (2); 005 (2); 018 (1); 015 (1) |
| q07 fullstack | strong -> strong | 0.8 -> 0.8 | 0.9641 -> 0.9641 | 009 (3); 007 (2); 003 (3); 006 (2); 010 (1) | 009 (3); 007 (2); 003 (3); 006 (2); 029* (1) |
| q08 fullstack | strong -> strong | 0.6 -> 0.8 | 1.0 -> 0.944 | 010 (3); 005 (3); 001 (2); 015 (1); 009 (1) | 010 (3); 005 (3); 001 (2); 015 (1); 026* (2) |
| q09 data_analyst | strong -> strong | 0.4 -> 0.6 | 1.0 -> 0.9896 | 013 (3); 014 (3); 015 (1); 011 (0); 001 (0) | 013 (3); 014 (3); 015 (1); 027* (2); 023* (0) |
| q10 data_analyst | partial -> strong | 0.8 -> 1.0 | 1.0 -> 1.0 | 014 (3); 016 (2); 013 (2); 002 (2); 015 (1) | 027* (3); 014 (3); 016 (2); 013 (2); 002 (2) |
| q11 ml | partial -> strong | 0.4 -> 0.6 | 0.8428 -> 0.9337 | 017 (2); 016 (3); 002 (1); 005 (0); 010 (0) | 028* (3); 017 (2); 016 (3); 002 (1); 005 (0) |
| q12 ml | strong -> strong | 0.4 -> 0.8 | 0.9651 -> 0.9845 | 017 (3); 016 (3); 002 (1); 005 (0); 001 (0) | 017 (3); 016 (3); 002 (1); 027* (2); 028* (2) |
| q13 devops | strong -> strong | 0.4 -> 0.6 | 0.956 -> 0.9405 | 018 (3); 019 (3); 002 (0); 001 (0); 015 (1) | 018 (3); 019 (3); 031* (2); 002 (0); 001 (0) |
| q14 devops | strong -> strong | 0.4 -> 0.8 | 1.0 -> 1.0 | 020 (3); 019 (2); 018 (1); 002 (0); 004 (0) | 020 (3); 030* (3); 031* (2); 019 (2); 018 (1) |
| q15 out_of_catalogue | none -> strong | 0.0 -> 0.4 | 0.4232 -> 0.8724 | 005 (1); 001 (0); 011 (1); 004 (1); 010 (0) | 021* (3); 022* (2); 005 (1); 001 (0); 011 (1) |
| q16 out_of_catalogue | partial -> strong | 0.2 -> 0.4 | 0.7579 -> 0.9592 | 011 (1); 004 (1); 012 (2); 001 (0); 005 (0) | 023* (3); 011 (1); 004 (1); 012 (2); 001 (0) |
| q17 sparse | partial -> partial | 0.2 -> 0.2 | 0.9465 -> 0.8725 | 002 (2); 017 (0); 005 (1); 001 (1); 007 (1) | 002 (2); 017 (0); 032* (1); 005 (1); 001 (1) |
| q18 keyword_stuffed | strong -> strong | 0.6 -> 0.6 | 0.9522 -> 0.896 | 007 (3); 006 (3); 010 (1); 002 (0); 009 (2) | 007 (3); 006 (3); 010 (1); 002 (0); 009 (2) |

## New jobs in a top 5 with label 0 or 1

- q02: Android Developer (Kotlin) (sample-021), label 0, hybrid 47.63
- q07: UI/UX Engineer (sample-029), label 1, hybrid 53.13
- q09: QA Engineer (Test Automation) (sample-023), label 0, hybrid 35.58
- q17: Embedded Software Engineer (C/C++) (sample-032), label 1, hybrid 41.14

## New relevant jobs outside the top 5

- q04: PHP Developer (Laravel) (sample-025), label 2, rank 7
- q05: .NET Developer (C#) (sample-024), label 2, rank 8
- q05: PHP Developer (Laravel) (sample-025), label 2, rank 11
- q05: Backend Developer (Go) (sample-026), label 2, rank 17
- q06: PHP Developer (Laravel) (sample-025), label 2, rank 13
- q06: .NET Developer (C#) (sample-024), label 2, rank 25
- q08: PHP Developer (Laravel) (sample-025), label 2, rank 12
- q18: UI/UX Engineer (sample-029), label 2, rank 7

## Match-quality classifier (quality-1, thresholds unchanged)

18 candidates x 3 scenarios (full catalogue; label-3 jobs removed; label-2+ jobs removed). The 20-job states reproduce reports/quality-1 for these candidates.

| | 20 jobs | 32 jobs |
|---|---|---|
| Correct (of 54) | 39 | 44 |
| Strong vs not strong correct | 52 | 54 |
| Guard: none classed strong | 0 | 0 |
| Guard: strong classed none | 0 | 0 |

Expected -> classified counts:

| Pair | 20 jobs | 32 jobs |
|---|---|---|
| strong->strong | 12 | 17 |
| strong->partial | 2 | 0 |
| partial->partial | 15 | 17 |
| partial->none | 3 | 2 |
| none->partial | 10 | 8 |
| none->none | 12 | 10 |

Cases whose expected or classified state changed (expected/classified):

- q05 no3: none/partial -> partial/partial
- q06 full: partial/partial -> strong/strong
- q09 no3: none/partial -> partial/partial
- q10 full: strong/partial -> strong/strong
- q11 full: strong/partial -> strong/strong
- q12 no3: none/none -> partial/none
- q13 no3: none/none -> partial/partial
- q15 full: partial/none -> strong/strong
- q15 no3: partial/none -> partial/partial
- q16 full: partial/partial -> strong/strong
