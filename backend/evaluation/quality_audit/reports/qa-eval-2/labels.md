# qa-eval-2: labels for the 12 new jobs

qa-eval-2 is qa-eval-1 with labels added for sample-021 to sample-032. The qa-eval-1 labels for the first 20 jobs are unchanged. Pairs not listed below are 0.

3 = demonstrated role fit and most required skills. 2 = relevant role family with a meaningful technology gap. 1 = transferable fundamentals only. A label of 2 or more counts as relevant.

Backend rule: demonstrated backend work makes a backend job in another language a 2. This rule was added for qa-eval-2 after review. It changed six draft labels from 1 to 2: q04, q05 and q08 against the Go and PHP jobs. The older qa-eval-1 labels were not relabelled.

| Candidate | Job | Label | Reason |
|---|---|---|---|
| q01 React fresher | 029 UI/UX Engineer | 3 | Frontend role; has Figma, HTML and CSS, and did accessibility work |
| | 022 Flutter Intern | 1 | UI work and Git only |
| | 025 PHP (Laravel) | 1 | JavaScript only, no backend work |
| q02 Angular dev | 029 UI/UX Engineer | 2 | Same family; no Figma or design work |
| | 025 PHP (Laravel) | 1 | TypeScript and REST only |
| q03 Bootcamp frontend | 029 UI/UX Engineer | 3 | Designed a page in Figma and built it in HTML and CSS |
| | 025 PHP (Laravel) | 1 | JavaScript only |
| q04 Node backend | 026 Go Backend | 2 | Backend work; different language |
| | 025 PHP (Laravel) | 2 | Backend work and JavaScript; no PHP or MySQL |
| q05 Java/Spring MCA | 024 .NET (C#) | 2 | Nearest stack to Java; has SQL, OOP and unit testing |
| | 023 QA Automation | 2 | Java, SQL and JUnit for a neighbouring role |
| | 025 PHP · 026 Go | 2 · 2 | Backend project work; different language |
| | 021 Android | 1 | Java only |
| | 032 Embedded | 1 | DSA only; no C or C++ |
| q06 Go backend | 026 Go Backend | 3 | Go, REST, PostgreSQL and Docker, all in work |
| | 024 .NET · 025 PHP | 2 · 2 | Backend work; other stack |
| | 031 Azure Cloud Trainee | 1 | Linux, Docker and Git only |
| q07 MERN | 025 PHP · 029 UI/UX | 1 · 1 | JavaScript, or HTML and CSS, only |
| q08 Django + React | 026 Go · 025 PHP | 2 · 2 | Backend work with PostgreSQL and Docker; other language |
| | 027 Data Scientist | 1 | Python only |
| q09 Accountant to analyst | 027 Data Scientist | 2 | SQL and data analysis; no Python or Pandas |
| q10 Statistics graduate | 027 Data Scientist | 3 | Every required and preferred skill, plus a churn model |
| | 028 Computer Vision | 1 | Python and NumPy only |
| q11 Computer vision graduate | 028 Computer Vision | 3 | Exact role, with CNN projects |
| | 027 Data Scientist | 1 | Python and Matplotlib only |
| q12 NLP postgraduate | 028 Computer Vision | 2 | Adjacent ML role; no CV |
| | 027 Data Scientist | 2 | Python, Pandas and scikit-learn; no SQL |
| q13 DevOps (AWS) | 031 Azure Cloud Trainee | 2 | Cloud family; AWS, not Azure |
| | 030 IT Support | 1 | Linux and Bash only |
| q14 Sysadmin (CCNA) | 030 IT Support Engineer | 3 | Already does this job |
| | 031 Azure Cloud Trainee | 2 | Three of the four required skills; no Azure |
| q15 Android (Kotlin) | 021 Android Developer | 3 | Exact role and skills |
| | 022 Flutter Intern | 2 | Mobile family; no Flutter or Dart |
| q16 QA tester | 023 QA Automation | 3 | Exact role and skills |
| q17 Sparse | 032 Embedded · 029 UI/UX | 1 · 1 | C only, or HTML only |
| q18 Padded skills | 029 UI/UX Engineer | 2 | Real work is frontend; no Figma |
| | 027 · 028 · 031 | 1 · 1 · 1 | Listed but no work shown |

## Limitations

- One person wrote every label, and had already seen some match ratings and rankings (q06, q11, q15, q16 and invented test profiles). No second person has reviewed the labels blind, so results from this dataset are an internal check, not an independent benchmark.
- No candidate is in the embedded family. sample-032's highest label is 1, so it can only appear as a false positive. sample-025 (PHP) has no PHP candidate, but the backend candidates are labelled 2 for it, so it can still count as relevant.
- The labels were fixed before any ranking ran on the 32-job catalogue.
