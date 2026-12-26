# Match quality evaluation (quality-1)

- Classification: quality-1 (strong: all required skills and semantic 60+; partial: a third of required skills and semantic 52.5+; uncalibrated)
- Skills: skills-2 (required 0.70, preferred 0.30, related 0.50, uncalibrated); embeddings: all-MiniLM-L6-v2@1110a243fdf4+onnx
- Cases: 96 (32 synthetic candidates x 3 catalogues), expected {'strong': 28, 'partial': 30, 'none': 38}
- All three states correct: 70/96; strong vs not strong correct: 89/96
- Guards (must be 0): {'none_classed_strong': 0, 'strong_classed_none': 0} -> pass

Thresholds were chosen on these same cases, so these numbers are optimistic.

## Expected (rows) vs classified (columns)

| expected | strong | partial | none |
|---|---|---|---|
| strong | 22 | 6 | 0 |
| partial | 1 | 23 | 6 |
| none | 0 | 13 | 25 |

## Cases

| candidate | catalogue | expected | classified | strong / partial jobs | top job (hybrid) |
|---|---|---|---|---|---|
| q01 | full | strong | strong | 2 / 1 | Frontend Developer (React) (86.78) |
| q01 | no3 | partial | partial | 0 / 1 | UI Developer (Angular) (55.54) |
| q01 | no2plus | none | none | 0 / 0 | Full Stack Developer (MERN) (50.34) |
| q02 | full | strong | strong | 1 / 2 | UI Developer (Angular) (91.22) |
| q02 | no3 | partial | partial | 0 / 2 | Frontend Developer Intern (66.28) |
| q02 | no2plus | none | none | 0 / 0 | Backend Engineering Intern (47.56) |
| q03 | full | strong | strong | 1 / 1 | Frontend Developer Intern (65.41) |
| q03 | no3 | partial | partial | 0 / 1 | Frontend Developer (React) (58.59) |
| q03 | no2plus | none | none | 0 / 0 | Backend Developer (Node.js) (39.21) |
| q04 | full | strong | strong | 1 / 5 | Backend Developer (Node.js) (87.83) |
| q04 | no3 | partial | partial | 0 / 5 | Full Stack Developer (MERN) (71.04) |
| q04 | no2plus | none | partial ✗ | 0 / 4 | Python Developer (52.92) |
| q05 | full | strong | strong | 3 / 1 | Backend Developer (Java, Spring Boot) (82.43) |
| q05 | no3 | none | partial ✗ | 0 / 1 | Backend Engineering Intern (51.13) |
| q05 | no2plus | none | partial ✗ | 0 / 1 | Backend Engineering Intern (51.13) |
| q06 | full | partial | partial | 0 / 4 | Python Developer (64.61) |
| q06 | no3 | partial | partial | 0 / 4 | Python Developer (64.61) |
| q06 | no2plus | none | partial ✗ | 0 / 2 | DevOps Engineer (56.32) |
| q07 | full | strong | strong | 2 / 2 | Full Stack Developer (MERN) (79.05) |
| q07 | no3 | partial | partial | 0 / 2 | Frontend Developer Intern (75.41) |
| q07 | no2plus | none | none | 0 / 0 | Full Stack Developer (Django, React) (44.08) |
| q08 | full | strong | strong | 2 / 4 | Full Stack Developer (Django, React) (88.97) |
| q08 | no3 | partial | partial | 0 / 4 | Python Developer (68.94) |
| q08 | no2plus | none | partial ✗ | 0 / 3 | Junior Data Engineer (60.53) |
| q09 | full | strong | strong | 2 / 1 | Data Analyst (79.99) |
| q09 | no3 | none | partial ✗ | 0 / 1 | Junior Data Engineer (43.5) |
| q09 | no2plus | none | partial ✗ | 0 / 1 | Junior Data Engineer (43.5) |
| q10 | full | strong | partial ✗ | 0 / 3 | Data Analyst Intern (62.93) |
| q10 | no3 | partial | partial | 0 / 2 | Machine Learning Engineer (52.94) |
| q10 | no2plus | none | partial ✗ | 0 / 1 | Junior Data Engineer (50.39) |
| q11 | full | strong | partial ✗ | 0 / 1 | Machine Learning Intern (NLP) (55.29) |
| q11 | no3 | partial | none ✗ | 0 / 0 | Machine Learning Intern (NLP) (55.29) |
| q11 | no2plus | none | none | 0 / 0 | Python Developer Intern (37.62) |
| q12 | full | strong | strong | 2 / 0 | Machine Learning Intern (NLP) (81.83) |
| q12 | no3 | none | none | 0 / 0 | Python Developer Intern (48.17) |
| q12 | no2plus | none | none | 0 / 0 | Python Developer Intern (48.17) |
| q13 | full | strong | strong | 1 / 1 | DevOps Engineer (82.93) |
| q13 | no3 | none | none | 0 / 0 | Python Developer Intern (61.72) |
| q13 | no2plus | none | none | 0 / 0 | Python Developer Intern (61.72) |
| q14 | full | strong | strong | 1 / 1 | Junior Security Analyst (Part-time) (71.22) |
| q14 | no3 | partial | partial | 0 / 1 | Cloud Support Associate (AWS) (51.82) |
| q14 | no2plus | none | none | 0 / 0 | DevOps Engineer (46.97) |
| q15 | full | partial | none ✗ | 0 / 0 | Backend Engineering Intern (40.4) |
| q15 | no3 | partial | none ✗ | 0 / 0 | Backend Engineering Intern (40.4) |
| q15 | no2plus | none | none | 0 / 0 | Backend Engineering Intern (40.4) |
| q16 | full | partial | partial | 0 / 4 | Java Developer (52.51) |
| q16 | no3 | partial | partial | 0 / 4 | Java Developer (52.51) |
| q16 | no2plus | none | partial ✗ | 0 / 4 | Java Developer (52.51) |
| q17 | full | partial | partial | 0 / 1 | Python Developer Intern (45.6) |
| q17 | no3 | partial | partial | 0 / 1 | Python Developer Intern (45.6) |
| q17 | no2plus | none | none | 0 / 0 | Machine Learning Intern (NLP) (42.13) |
| q18 | full | strong | strong | 2 / 5 | Frontend Developer Intern (79.26) |
| q18 | no3 | partial | partial | 0 / 5 | Full Stack Developer (Django, React) (68.9) |
| q18 | no2plus | none | partial ✗ | 0 / 4 | Full Stack Developer (Django, React) (68.9) |
| dev-c01 | full | strong | strong | 4 / 2 | Python Developer (86.8) |
| dev-c01 | no3 | partial | strong ✗ | 2 / 2 | Junior Data Engineer (65.31) |
| dev-c01 | no2plus | none | partial ✗ | 0 / 1 | Data Analyst Intern (53.16) |
| dev-c02 | full | strong | strong | 2 / 1 | Backend Developer (Java, Spring Boot) (84.07) |
| dev-c02 | no3 | none | none | 0 / 0 | Python Developer Intern (41.32) |
| dev-c02 | no2plus | none | none | 0 / 0 | Python Developer Intern (41.32) |
| dev-c03 | full | strong | strong | 2 / 1 | Frontend Developer (React) (87.22) |
| dev-c03 | no3 | partial | partial | 0 / 1 | UI Developer (Angular) (54.93) |
| dev-c03 | no2plus | none | none | 0 / 0 | Backend Developer (Node.js) (50.9) |
| dev-c04 | full | strong | strong | 2 / 2 | Full Stack Developer (MERN) (81.53) |
| dev-c04 | no3 | partial | partial | 0 / 2 | Frontend Developer (React) (53.28) |
| dev-c04 | no2plus | none | none | 0 / 0 | Full Stack Developer (Django, React) (48.53) |
| dev-c05 | full | strong | strong | 2 / 1 | Data Analyst (91.97) |
| dev-c05 | no3 | partial | partial | 0 / 1 | Junior Data Engineer (58.09) |
| dev-c05 | no2plus | none | none | 0 / 0 | Python Developer Intern (48.18) |
| dev-c06 | full | strong | strong | 1 / 1 | Machine Learning Intern (NLP) (77.55) |
| dev-c06 | no3 | partial | none ✗ | 0 / 0 | Python Developer Intern (44.79) |
| dev-c06 | no2plus | none | none | 0 / 0 | Backend Engineering Intern (36.37) |
| dev-c07 | full | strong | strong | 2 / 0 | DevOps Engineer (91.15) |
| dev-c07 | no3 | none | none | 0 / 0 | Python Developer Intern (50.64) |
| dev-c07 | no2plus | none | none | 0 / 0 | Python Developer Intern (50.64) |
| dev-c08 | full | strong | strong | 1 / 4 | Cloud Support Associate (AWS) (80.5) |
| dev-c08 | no3 | partial | partial | 0 / 4 | Junior Security Analyst (Part-time) (72.91) |
| dev-c08 | no2plus | none | partial ✗ | 0 / 3 | Python Developer Intern (54.03) |
| dev-c09 | full | strong | strong | 1 / 0 | Junior Security Analyst (Part-time) (79.51) |
| dev-c09 | no3 | partial | none ✗ | 0 / 0 | Python Developer Intern (50.71) |
| dev-c09 | no2plus | none | none | 0 / 0 | Python Developer Intern (50.71) |
| dev-c10 | full | strong | partial ✗ | 0 / 3 | Backend Engineering Intern (58.68) |
| dev-c10 | no3 | partial | partial | 0 / 2 | Python Developer Intern (50.65) |
| dev-c10 | no2plus | none | none | 0 / 0 | Machine Learning Intern (NLP) (42.12) |
| dev-c11 | full | strong | partial ✗ | 0 / 2 | Frontend Developer (React) (57.01) |
| dev-c11 | no3 | partial | none ✗ | 0 / 0 | Full Stack Developer (MERN) (42.08) |
| dev-c11 | no2plus | none | none | 0 / 0 | Full Stack Developer (MERN) (42.08) |
| dev-c12 | full | strong | partial ✗ | 0 / 3 | Data Analyst Intern (60.54) |
| dev-c12 | no3 | partial | partial | 0 / 2 | Data Analyst (54.75) |
| dev-c12 | no2plus | none | partial ✗ | 0 / 1 | Junior Data Engineer (47.46) |
| dev-c13 | full | strong | partial ✗ | 0 / 3 | Java Developer (55.01) |
| dev-c13 | no3 | partial | partial | 0 / 1 | Backend Developer (Java, Spring Boot) (50.18) |
| dev-c13 | no2plus | none | none | 0 / 0 | Junior Data Engineer (33.5) |
| dev-c14 | full | strong | strong | 2 / 2 | Full Stack Developer (Django, React) (84.7) |
| dev-c14 | no3 | partial | partial | 0 / 2 | Python Developer (67.38) |
| dev-c14 | no2plus | none | none | 0 / 0 | Junior Data Engineer (54.41) |
