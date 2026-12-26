# SkillBridge matching evaluation: dev-eval-1

> Development evaluation dataset: synthetic candidates and sample jobs, not real user data.

## Dataset

- Candidates: 14 (fictional profiles); jobs: 20 (sample catalogue); judgements: 280
- Label distribution (0-3): {'0': 201, '1': 33, '2': 20, '3': 26}
- Relevant for Precision/Recall: label >= 2; relevant jobs per candidate: 2-5
- Dataset fingerprint: `5c080371403f005c`

## Versions

- embedding_model_name: `sentence-transformers/all-MiniLM-L6-v2`
- embedding_model_version: `all-MiniLM-L6-v2@1110a243fdf4+onnx`
- resume_text_version: `resume-text-1`
- job_text_version: `job-text-1`
- skills_algorithm_version: `skills-2 (required 0.70, preferred 0.30, related 0.50, uncalibrated)`
- ranking_algorithm_version: `hybrid-1 (semantic 0.60, skills 0.40, experimental, uncalibrated)`
- python: `3.14.2`
- onnxruntime: `1.32.0`
- tokenizers: `0.23.3`
- numpy: `2.5.5`

## Overall averages

| Approach | P@5 | R@5 | NDCG@5 | P@10 | R@10 | NDCG@10 |
|---|---|---|---|---|---|---|
| keyword | 0.586 | 0.919 | 0.918 | 0.329 | 1.000 | 0.942 |
| semantic | 0.557 | 0.852 | 0.904 | 0.329 | 1.000 | 0.942 |
| hybrid | 0.657 | 1.000 | 0.983 | 0.329 | 1.000 | 0.984 |

## Per-candidate NDCG@10 and P@5

| Candidate | Case | Relevant | keyword NDCG@10 | semantic NDCG@10 | hybrid NDCG@10 | keyword P@5 | semantic P@5 | hybrid P@5 |
|---|---|---|---|---|---|---|---|---|
| dev-c01 | Python backend fresher with a clear skill list | 5 | 0.937 | 0.946 | 0.961 | 0.80 | 0.80 | 1.00 |
| dev-c02 | Java and Spring Boot backend graduate | 3 | 0.955 | 0.969 | 0.971 | 0.60 | 0.60 | 0.60 |
| dev-c03 | React frontend developer | 4 | 0.994 | 0.981 | 0.994 | 0.80 | 0.60 | 0.80 |
| dev-c04 | MERN full-stack developer | 4 | 0.976 | 0.970 | 0.976 | 0.80 | 0.80 | 0.80 |
| dev-c05 | Data analyst with BI tools | 3 | 0.988 | 0.996 | 1.000 | 0.60 | 0.60 | 0.60 |
| dev-c06 | Machine learning graduate (NLP projects) | 3 | 0.993 | 0.938 | 0.987 | 0.60 | 0.60 | 0.60 |
| dev-c07 | DevOps-focused graduate | 2 | 0.988 | 0.965 | 0.988 | 0.40 | 0.40 | 0.40 |
| dev-c08 | Cloud support fresher (AWS added by the candidate) | 3 | 0.839 | 0.940 | 0.987 | 0.60 | 0.40 | 0.60 |
| dev-c09 | Security-minded networking graduate | 2 | 0.988 | 0.891 | 0.946 | 0.40 | 0.20 | 0.40 |
| dev-c10 | Python backend developer who lists only one skill (rest is in prose) | 5 | 0.641 | 0.964 | 0.996 | 0.40 | 0.80 | 1.00 |
| dev-c11 | Frontend learner whose JavaScript/HTML are only inferred (not accepted) | 3 | 0.958 | 0.914 | 0.980 | 0.40 | 0.40 | 0.60 |
| dev-c12 | Mechanical engineer moving into data analysis | 2 | 0.955 | 0.836 | 0.986 | 0.40 | 0.40 | 0.40 |
| dev-c13 | Java graduate trainee profile (fundamentals) | 3 | 1.000 | 0.922 | 1.000 | 0.60 | 0.60 | 0.60 |
| dev-c14 | Django and React full-stack fresher | 4 | 0.978 | 0.958 | 1.000 | 0.80 | 0.60 | 0.80 |

## Observations

- Mean NDCG@10: hybrid 0.984, keyword 0.942, semantic 0.942.
- hybrid vs semantic on NDCG@10: better on 14, equal on 0, worse on 0 of 14 candidates (mean difference +0.042).
- hybrid vs keyword on NDCG@10: better on 8, equal on 4, worse on 2 of 14 candidates (mean difference +0.042).
- semantic vs keyword on NDCG@10: better on 5, equal on 0, worse on 9 of 14 candidates (mean difference +0.000).
- keyword: weakest on dev-c10 (Python backend developer who lists only one skill (rest is in prose), NDCG@10 0.641); strongest on dev-c13 (1.000).
- semantic: weakest on dev-c12 (Mechanical engineer moving into data analysis, NDCG@10 0.836); strongest on dev-c05 (0.996).
- hybrid: weakest on dev-c09 (Security-minded networking graduate, NDCG@10 0.946); strongest on dev-c14 (1.000).
- The gap between the top two approaches is 0.042 NDCG@10 over only 14 synthetic candidates labelled by one person; treat it as an indication, not proof of superiority.

## Limitations

- Small: 14 synthetic candidates and 20 synthetic jobs, so one label can move an average noticeably.
- Labels were assigned by one person (the developer), who also wrote the jobs and the algorithms; there is no second annotator and no agreement measure.
- Candidates and jobs are written in tidy, consistent English; real resumes and listings are messier.
- Every candidate is ranked against the same 20 jobs, so K=10 already covers half the catalogue.
- Labels judge role fit only; location, seniority preferences and employment type are ignored.

## Top 5 per candidate ([label])

**dev-c01**: Python backend fresher with a clear skill list
- keyword: Python Developer [3]; Backend Engineering Intern [3]; Full Stack Developer (Django, React) [2]; Python Developer Intern [2]; Data Analyst Intern [0]
- semantic: Python Developer [3]; Backend Engineering Intern [3]; Backend Developer (Node.js) [1]; Full Stack Developer (Django, React) [2]; Junior Data Engineer [2]
- hybrid: Python Developer [3]; Backend Engineering Intern [3]; Junior Data Engineer [2]; Python Developer Intern [2]; Full Stack Developer (Django, React) [2]

**dev-c02**: Java and Spring Boot backend graduate
- keyword: Backend Developer (Java, Spring Boot) [3]; Graduate Trainee - Java (12-month contract) [3]; Java Developer [3]; Python Developer [1]; Python Developer Intern [0]
- semantic: Backend Developer (Java, Spring Boot) [3]; Java Developer [3]; Graduate Trainee - Java (12-month contract) [3]; Frontend Developer Intern [0]; Machine Learning Engineer [0]
- hybrid: Backend Developer (Java, Spring Boot) [3]; Graduate Trainee - Java (12-month contract) [3]; Java Developer [3]; Python Developer Intern [0]; Python Developer [1]

**dev-c03**: React frontend developer
- keyword: Frontend Developer Intern [3]; Frontend Developer (React) [3]; UI Developer (Angular) [2]; Backend Developer (Node.js) [1]; Full Stack Developer (MERN) [2]
- semantic: Frontend Developer (React) [3]; Frontend Developer Intern [3]; Backend Developer (Node.js) [1]; Full Stack Developer (MERN) [2]; Full Stack Developer (Django, React) [1]
- hybrid: Frontend Developer (React) [3]; Frontend Developer Intern [3]; UI Developer (Angular) [2]; Backend Developer (Node.js) [1]; Full Stack Developer (MERN) [2]

**dev-c04**: MERN full-stack developer
- keyword: Backend Developer (Node.js) [3]; Full Stack Developer (MERN) [3]; Frontend Developer Intern [2]; Frontend Developer (React) [2]; Full Stack Developer (Django, React) [1]
- semantic: Full Stack Developer (MERN) [3]; Backend Developer (Node.js) [3]; Frontend Developer (React) [2]; Full Stack Developer (Django, React) [1]; Frontend Developer Intern [2]
- hybrid: Full Stack Developer (MERN) [3]; Backend Developer (Node.js) [3]; Frontend Developer (React) [2]; Frontend Developer Intern [2]; Full Stack Developer (Django, React) [1]

**dev-c05**: Data analyst with BI tools
- keyword: Data Analyst [3]; Data Analyst Intern [3]; Python Developer Intern [1]; Junior Data Engineer [2]; Python Developer [0]
- semantic: Data Analyst [3]; Data Analyst Intern [3]; Junior Data Engineer [2]; Machine Learning Engineer [1]; Junior Security Analyst (Part-time) [0]
- hybrid: Data Analyst [3]; Data Analyst Intern [3]; Junior Data Engineer [2]; Python Developer Intern [1]; Machine Learning Engineer [1]

**dev-c06**: Machine learning graduate (NLP projects)
- keyword: Machine Learning Intern (NLP) [3]; Machine Learning Engineer [3]; Python Developer Intern [2]; Data Analyst [1]; Data Analyst Intern [1]
- semantic: Machine Learning Intern (NLP) [3]; Machine Learning Engineer [3]; Python Developer [1]; Python Developer Intern [2]; Full Stack Developer (Django, React) [0]
- hybrid: Machine Learning Intern (NLP) [3]; Machine Learning Engineer [3]; Python Developer Intern [2]; Backend Engineering Intern [0]; Python Developer [1]

**dev-c07**: DevOps-focused graduate
- keyword: DevOps Engineer [3]; Cloud Support Associate (AWS) [3]; Python Developer Intern [0]; Junior Security Analyst (Part-time) [1]; Java Developer [0]
- semantic: DevOps Engineer [3]; Cloud Support Associate (AWS) [3]; Junior Data Engineer [1]; Full Stack Developer (MERN) [0]; Frontend Developer Intern [0]
- hybrid: DevOps Engineer [3]; Cloud Support Associate (AWS) [3]; Python Developer Intern [0]; Junior Security Analyst (Part-time) [1]; Python Developer [0]

**dev-c08**: Cloud support fresher (AWS added by the candidate)
- keyword: Junior Security Analyst (Part-time) [2]; Cloud Support Associate (AWS) [3]; Python Developer Intern [1]; Data Analyst Intern [0]; DevOps Engineer [2]
- semantic: Cloud Support Associate (AWS) [3]; DevOps Engineer [2]; Full Stack Developer (MERN) [0]; Python Developer [0]; Junior Data Engineer [0]
- hybrid: Cloud Support Associate (AWS) [3]; Junior Security Analyst (Part-time) [2]; Python Developer Intern [1]; DevOps Engineer [2]; Junior Data Engineer [0]

**dev-c09**: Security-minded networking graduate
- keyword: Junior Security Analyst (Part-time) [3]; Cloud Support Associate (AWS) [2]; Python Developer Intern [0]; Data Analyst Intern [0]; DevOps Engineer [1]
- semantic: Junior Security Analyst (Part-time) [3]; Python Developer Intern [0]; DevOps Engineer [1]; Machine Learning Engineer [0]; Backend Engineering Intern [0]
- hybrid: Junior Security Analyst (Part-time) [3]; Python Developer Intern [0]; Cloud Support Associate (AWS) [2]; Backend Engineering Intern [0]; DevOps Engineer [1]

**dev-c10**: Python backend developer who lists only one skill (rest is in prose)
- keyword: Python Developer Intern [2]; Data Analyst Intern [0]; Junior Security Analyst (Part-time) [0]; Backend Engineering Intern [3]; Machine Learning Intern (NLP) [0]
- semantic: Python Developer [3]; Backend Engineering Intern [3]; Full Stack Developer (Django, React) [2]; Backend Developer (Node.js) [0]; Junior Data Engineer [2]
- hybrid: Backend Engineering Intern [3]; Python Developer [3]; Python Developer Intern [2]; Full Stack Developer (Django, React) [2]; Junior Data Engineer [2]

**dev-c11**: Frontend learner whose JavaScript/HTML are only inferred (not accepted)
- keyword: Frontend Developer Intern [3]; Frontend Developer (React) [3]; Full Stack Developer (MERN) [1]; Full Stack Developer (Django, React) [0]; Python Developer [0]
- semantic: Frontend Developer (React) [3]; Full Stack Developer (MERN) [1]; Frontend Developer Intern [3]; Full Stack Developer (Django, React) [0]; Backend Developer (Node.js) [0]
- hybrid: Frontend Developer (React) [3]; Frontend Developer Intern [3]; Full Stack Developer (MERN) [1]; Full Stack Developer (Django, React) [0]; UI Developer (Angular) [2]

**dev-c12**: Mechanical engineer moving into data analysis
- keyword: Data Analyst Intern [3]; Data Analyst [2]; Python Developer Intern [1]; Junior Security Analyst (Part-time) [0]; Backend Engineering Intern [0]
- semantic: Data Analyst [2]; Data Analyst Intern [3]; Junior Data Engineer [0]; Machine Learning Engineer [1]; Junior Security Analyst (Part-time) [0]
- hybrid: Data Analyst Intern [3]; Data Analyst [2]; Junior Data Engineer [0]; Python Developer Intern [1]; Machine Learning Engineer [1]

**dev-c13**: Java graduate trainee profile (fundamentals)
- keyword: Graduate Trainee - Java (12-month contract) [3]; Java Developer [3]; Backend Developer (Java, Spring Boot) [2]; Python Developer [0]; Python Developer Intern [0]
- semantic: Java Developer [3]; Backend Developer (Java, Spring Boot) [2]; Junior Data Engineer [0]; Graduate Trainee - Java (12-month contract) [3]; Machine Learning Engineer [0]
- hybrid: Java Developer [3]; Graduate Trainee - Java (12-month contract) [3]; Backend Developer (Java, Spring Boot) [2]; Junior Data Engineer [0]; Machine Learning Engineer [0]

**dev-c14**: Django and React full-stack fresher
- keyword: Backend Engineering Intern [3]; Full Stack Developer (Django, React) [3]; Python Developer [2]; Python Developer Intern [2]; Frontend Developer Intern [1]
- semantic: Full Stack Developer (Django, React) [3]; Backend Engineering Intern [3]; Frontend Developer (React) [1]; Full Stack Developer (MERN) [0]; Python Developer [2]
- hybrid: Full Stack Developer (Django, React) [3]; Backend Engineering Intern [3]; Python Developer [2]; Python Developer Intern [2]; Junior Data Engineer [1]

