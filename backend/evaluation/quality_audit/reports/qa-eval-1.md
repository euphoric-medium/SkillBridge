# Matching quality audit: qa-eval-1

Model: `all-MiniLM-L6-v2@1110a243fdf4+onnx`. Dataset: {'version': 'qa-eval-1', 'candidates': 18, 'jobs': 20, 'judgements': 360, 'label_distribution': {'0': 269, '1': 47, '2': 21, '3': 23}, 'relevant_threshold': 2}

## Averages

| Approach | P@5 | R@5 | NDCG@5 | P@10 | R@10 | NDCG@10 |
|---|---|---|---|---|---|---|
| keyword | 0.422 | 0.852 | 0.853 | 0.217 | 0.907 | 0.874 |
| semantic | 0.456 | 0.870 | 0.878 | 0.239 | 0.944 | 0.912 |
| hybrid | 0.456 | 0.917 | 0.914 | 0.239 | 0.986 | 0.930 |

Best possible mean P@5 given the labels: 0.489

## Paired comparisons

- hybrid_vs_semantic NDCG@5: better 12, equal 2, worse 4, mean +0.035, 95% CI [-0.0218, 0.0956]
- hybrid_vs_semantic P@5: better 2, equal 15, worse 1, mean -0.000, 95% CI [-0.0556, 0.0444]
- hybrid_vs_semantic NDCG@10: better 12, equal 1, worse 5, mean +0.018, 95% CI [-0.0212, 0.0601]
- hybrid_vs_keyword NDCG@5: better 12, equal 3, worse 3, mean +0.060, 95% CI [-0.006, 0.1375]
- hybrid_vs_keyword P@5: better 2, equal 16, worse 0, mean +0.033, 95% CI [0.0, 0.0889]
- hybrid_vs_keyword NDCG@10: better 13, equal 1, worse 4, mean +0.056, 95% CI [-0.0062, 0.127]
- semantic_vs_keyword NDCG@5: better 5, equal 1, worse 12, mean +0.025, 95% CI [-0.0865, 0.1388]
- semantic_vs_keyword P@5: better 3, equal 13, worse 2, mean +0.033, 95% CI [-0.0333, 0.1111]
- semantic_vs_keyword NDCG@10: better 7, equal 0, worse 11, mean +0.038, 95% CI [-0.0549, 0.1393]

## By background

- backend: keyword P@5 0.47, NDCG@5 0.87, NDCG@10 0.88; semantic P@5 0.60, NDCG@5 0.97, NDCG@10 0.97; hybrid P@5 0.47, NDCG@5 0.91, NDCG@10 0.93
- data_analyst: keyword P@5 0.60, NDCG@5 0.99, NDCG@10 0.99; semantic P@5 0.60, NDCG@5 0.99, NDCG@10 0.99; hybrid P@5 0.60, NDCG@5 1.00, NDCG@10 1.00
- devops: keyword P@5 0.40, NDCG@5 0.99, NDCG@10 0.99; semantic P@5 0.40, NDCG@5 0.97, NDCG@10 0.97; hybrid P@5 0.40, NDCG@5 0.98, NDCG@10 0.99
- frontend: keyword P@5 0.53, NDCG@5 0.96, NDCG@10 0.98; semantic P@5 0.47, NDCG@5 0.92, NDCG@10 0.95; hybrid P@5 0.53, NDCG@5 0.97, NDCG@10 0.99
- fullstack: keyword P@5 0.70, NDCG@5 0.91, NDCG@10 0.91; semantic P@5 0.70, NDCG@5 0.97, NDCG@10 0.95; hybrid P@5 0.70, NDCG@5 0.98, NDCG@10 0.98
- keyword_stuffed: keyword P@5 0.20, NDCG@5 0.51, NDCG@10 0.52; semantic P@5 0.60, NDCG@5 0.93, NDCG@10 0.90; hybrid P@5 0.60, NDCG@5 0.95, NDCG@10 0.88
- ml: keyword P@5 0.30, NDCG@5 0.69, NDCG@10 0.69; semantic P@5 0.40, NDCG@5 0.98, NDCG@10 1.00; hybrid P@5 0.40, NDCG@5 0.90, NDCG@10 0.92
- out_of_catalogue: keyword P@5 0.10, NDCG@5 0.67, NDCG@10 0.81; semantic P@5 0.00, NDCG@5 0.31, NDCG@10 0.50; hybrid P@5 0.10, NDCG@5 0.59, NDCG@10 0.69
- sparse: keyword P@5 0.20, NDCG@5 0.84, NDCG@10 0.84; semantic P@5 0.20, NDCG@5 0.80, NDCG@10 0.93; hybrid P@5 0.20, NDCG@5 0.95, NDCG@10 0.95

## Scores by label

- keyword: label 0: {'n': 269, 'mean': 0.119, 'min': 0.0, 'max': 0.833}; label 1: {'n': 47, 'mean': 0.343, 'min': 0.0, 'max': 0.75}; label 2: {'n': 21, 'mean': 0.474, 'min': 0.0, 'max': 1.0}; label 3: {'n': 23, 'mean': 0.764, 'min': 0.143, 'max': 1.0}
- semantic: label 0: {'n': 269, 'mean': 0.393, 'min': 0.207, 'max': 0.658}; label 1: {'n': 47, 'mean': 0.511, 'min': 0.347, 'max': 0.665}; label 2: {'n': 21, 'mean': 0.577, 'min': 0.309, 'max': 0.767}; label 3: {'n': 23, 'mean': 0.718, 'min': 0.555, 'max': 0.883}
- hybrid: label 0: {'n': 269, 'mean': 28.426, 'min': 12.438, 'max': 63.74}; label 1: {'n': 47, 'mean': 45.644, 'min': 24.574, 'max': 68.901}; label 2: {'n': 21, 'mean': 54.305, 'min': 27.893, 'max': 75.408}; label 3: {'n': 23, 'mean': 75.877, 'min': 40.287, 'max': 91.222}

## What-if (offline only)

- qa-eval-1: semantic_weight_0.0 {'NDCG@5': 0.8507, 'P@5': 0.4333}; semantic_weight_0.2 {'NDCG@5': 0.8813, 'P@5': 0.4444}; semantic_weight_0.4 {'NDCG@5': 0.8936, 'P@5': 0.4444}; semantic_weight_0.5 {'NDCG@5': 0.9008, 'P@5': 0.4444}; semantic_weight_0.6 {'NDCG@5': 0.9136, 'P@5': 0.4556}; semantic_weight_0.7 {'NDCG@5': 0.9078, 'P@5': 0.4556}; semantic_weight_0.8 {'NDCG@5': 0.9039, 'P@5': 0.4667}; semantic_weight_1.0 {'NDCG@5': 0.8782, 'P@5': 0.4556}; hybrid_0.6_with_inferred_accepted {'NDCG@5': 0.9051, 'P@5': 0.4556}
- dev-eval-1: semantic_weight_0.0 {'NDCG@5': 0.9358, 'P@5': 0.6143}; semantic_weight_0.2 {'NDCG@5': 0.9573, 'P@5': 0.6286}; semantic_weight_0.4 {'NDCG@5': 0.9722, 'P@5': 0.6429}; semantic_weight_0.5 {'NDCG@5': 0.9828, 'P@5': 0.6571}; semantic_weight_0.6 {'NDCG@5': 0.9828, 'P@5': 0.6571}; semantic_weight_0.7 {'NDCG@5': 0.9812, 'P@5': 0.6571}; semantic_weight_0.8 {'NDCG@5': 0.973, 'P@5': 0.6429}; semantic_weight_1.0 {'NDCG@5': 0.9045, 'P@5': 0.5571}; hybrid_0.6_with_inferred_accepted {'NDCG@5': 0.9835, 'P@5': 0.6571}

## Per candidate

### q01 (frontend): React fresher with an internship (core case)
- parsed: {'explicit': ['JavaScript', 'TypeScript', 'React', 'Figma', 'HTML', 'CSS', 'Git'], 'inferred_unaccepted': [], 'experience': 1, 'projects': 1, 'education': 1, 'resume_text_words': 74}
- relevant 3, ideal P@5 0.6, semantic cosine range [0.28, 0.846], hybrid top-1 {'job': 'Frontend Developer (React)', 'hybrid': 86.8, 'semantic': 84.6, 'skill': 90.0, 'label': 3}, best relevant rank 1
- keyword P@5 0.60 NDCG@5 0.969 NDCG@10 0.995: Frontend Developer Intern [3] 1.0; Frontend Developer (React) [3] 0.857; UI Developer (Angular) [2] 0.5; Backend Developer (Node.js) [0] 0.286; Full Stack Developer (MERN) [1] 0.286
- semantic P@5 0.40 NDCG@5 0.896 NDCG@10 0.974: Frontend Developer (React) [3] 0.846; Frontend Developer Intern [3] 0.718; Full Stack Developer (MERN) [1] 0.656; Backend Developer (Node.js) [0] 0.637; Full Stack Developer (Django, React) [1] 0.59
- hybrid P@5 0.60 NDCG@5 0.972 NDCG@10 0.998: Frontend Developer (React) [3] 86.783; Frontend Developer Intern [3] 83.105; UI Developer (Angular) [2] 55.538; Full Stack Developer (MERN) [1] 50.342; Backend Developer (Node.js) [0] 49.247
- explanations: {"explicit_evidence_only_skills_list": 17, "explicit_matched_total": 25, "top5_low_required_coverage": ["#4 Full Stack Developer (MERN): required 25%, semantic 65.6, hybrid 50.3 [label 1]", "#5 Backend Developer (Node.js): required 25%, semantic 63.7, hybrid 49.2 [label 0]"]}

### q02 (frontend): Angular developer with one year of experience
- parsed: {'explicit': ['Angular', 'Unit Testing', 'REST APIs', 'TypeScript', 'HTML', 'CSS', 'Git'], 'inferred_unaccepted': ['JavaScript'], 'experience': 1, 'projects': 0, 'education': 1, 'resume_text_words': 72}
- relevant 3, ideal P@5 0.6, semantic cosine range [0.332, 0.854], hybrid top-1 {'job': 'UI Developer (Angular)', 'hybrid': 91.2, 'semantic': 85.4, 'skill': 100.0, 'label': 3}, best relevant rank 1
- keyword P@5 0.60 NDCG@5 0.960 NDCG@10 0.960: UI Developer (Angular) [3] 1.0; Frontend Developer Intern [2] 0.6; Frontend Developer (React) [2] 0.429; Backend Engineering Intern [0] 0.4; Python Developer [0] 0.286
- semantic P@5 0.60 NDCG@5 0.905 NDCG@10 0.938: UI Developer (Angular) [3] 0.854; Backend Developer (Node.js) [0] 0.658; Frontend Developer Intern [2] 0.616; Frontend Developer (React) [2] 0.602; Backend Developer (Java, Spring Boot) [0] 0.572
- hybrid P@5 0.60 NDCG@5 0.960 NDCG@10 0.987: UI Developer (Angular) [3] 91.222; Frontend Developer Intern [2] 61.615; Frontend Developer (React) [2] 54.111; Backend Engineering Intern [0] 47.557; Python Developer [0] 44.237
- explanations: {"explicit_evidence_only_skills_list": 16, "explicit_matched_total": 25, "missing_with_related_skill": ["Frontend Developer Intern: JavaScript (required) missing, profile has TypeScript", "Frontend Developer (React): JavaScript (required) missing, profile has TypeScript", "Backend Developer (Node.js): JavaScript (required) missing, profile has TypeScript"], "unconfirmed_suggestions": ["Frontend Developer Intern: JavaScript", "Frontend Developer (React): JavaScript", "Backend Developer (Node.js): JavaScript"]}

### q03 (frontend): Self-taught frontend learner, commerce degree, no framework
- parsed: {'explicit': ['JavaScript', 'Bootstrap', 'Figma', 'HTML', 'CSS', 'GitHub'], 'inferred_unaccepted': ['Git'], 'experience': 0, 'projects': 2, 'education': 1, 'resume_text_words': 73}
- relevant 2, ideal P@5 0.4, semantic cosine range [0.216, 0.624], hybrid top-1 {'job': 'Frontend Developer Intern', 'hybrid': 65.4, 'semantic': 62.4, 'skill': 70.0, 'label': 3}, best relevant rank 1
- keyword P@5 0.40 NDCG@5 0.956 NDCG@10 0.987: Frontend Developer Intern [3] 0.6; Frontend Developer (React) [2] 0.571; UI Developer (Angular) [1] 0.333; Backend Developer (Node.js) [0] 0.143; Python Developer [0] 0.0
- semantic P@5 0.40 NDCG@5 0.949 NDCG@10 0.949: Frontend Developer Intern [3] 0.624; Frontend Developer (React) [2] 0.56; Backend Developer (Node.js) [0] 0.537; Full Stack Developer (MERN) [1] 0.525; Backend Engineering Intern [0] 0.431
- hybrid P@5 0.40 NDCG@5 0.989 NDCG@10 0.989: Frontend Developer Intern [3] 65.412; Frontend Developer (React) [2] 58.586; Backend Developer (Node.js) [0] 39.211; UI Developer (Angular) [1] 34.84; Full Stack Developer (MERN) [1] 31.527
- explanations: {"explicit_matched_total": 10, "unconfirmed_suggestions": ["Frontend Developer Intern: Git", "Backend Engineering Intern: Git", "Full Stack Developer (Django, React): Git", "Java Developer: Git", "DevOps Engineer: Git", "Python Developer Intern: Git", "Python Developer: Git"], "top5_low_required_coverage": ["#3 Backend Developer (Node.js): required 25%, semantic 53.7, hybrid 39.2 [label 0]", "#5 Full Stack Developer (MERN): required 0%, semantic 52.5, hybrid 31.5 [label 1]"]}

### q04 (backend): Node.js backend developer with one year of experience
- parsed: {'explicit': ['Node.js', 'Express.js', 'REST APIs', 'JavaScript', 'MongoDB', 'Docker', 'Redis', 'Git'], 'inferred_unaccepted': [], 'experience': 1, 'projects': 0, 'education': 1, 'resume_text_words': 66}
- relevant 2, ideal P@5 0.4, semantic cosine range [0.288, 0.864], hybrid top-1 {'job': 'Backend Developer (Node.js)', 'hybrid': 87.8, 'semantic': 86.4, 'skill': 90.0, 'label': 3}, best relevant rank 1
- keyword P@5 0.40 NDCG@5 0.958 NDCG@10 0.989: Backend Developer (Node.js) [3] 0.857; Full Stack Developer (MERN) [2] 0.571; Python Developer [1] 0.429; Full Stack Developer (Django, React) [0] 0.429; Backend Engineering Intern [1] 0.4
- semantic P@5 0.40 NDCG@5 0.958 NDCG@10 0.987: Backend Developer (Node.js) [3] 0.864; Full Stack Developer (MERN) [2] 0.767; Frontend Developer Intern [1] 0.615; Frontend Developer (React) [0] 0.603; Python Developer [1] 0.582
- hybrid P@5 0.40 NDCG@5 1.000 NDCG@10 1.000: Backend Developer (Node.js) [3] 87.83; Full Stack Developer (MERN) [2] 71.04; Python Developer [1] 52.921; Frontend Developer Intern [1] 52.249; Backend Engineering Intern [1] 50.779
- explanations: {"explicit_evidence_only_skills_list": 10, "explicit_matched_total": 29, "top5_low_required_coverage": ["#4 Frontend Developer Intern: required 33%, semantic 61.5, hybrid 52.2 [label 1]"]}

### q05 (backend): Java and Spring Boot fresher with an MCA
- parsed: {'explicit': ['Java', 'Data Structures and Algorithms', 'Object-Oriented Programming', 'Spring Boot', 'Hibernate', 'MySQL', 'Unit Testing', 'SQL', 'Git', 'REST APIs'], 'inferred_unaccepted': [], 'experience': 0, 'projects': 1, 'education': 2, 'resume_text_words': 72}
- relevant 3, ideal P@5 0.6, semantic cosine range [0.324, 0.774], hybrid top-1 {'job': 'Backend Developer (Java, Spring Boot)', 'hybrid': 82.4, 'semantic': 77.4, 'skill': 90.0, 'label': 3}, best relevant rank 1
- keyword P@5 0.60 NDCG@5 1.000 NDCG@10 0.978: Backend Developer (Java, Spring Boot) [3] 0.857; Java Developer [3] 0.833; Graduate Trainee - Java (12-month contract) [3] 0.8; Python Developer [1] 0.429; Backend Engineering Intern [1] 0.4
- semantic P@5 0.60 NDCG@5 0.975 NDCG@10 0.993: Backend Developer (Java, Spring Boot) [3] 0.774; Graduate Trainee - Java (12-month contract) [3] 0.647; Java Developer [3] 0.646; Backend Engineering Intern [1] 0.552; Frontend Developer Intern [0] 0.533
- hybrid P@5 0.60 NDCG@5 1.000 NDCG@10 0.998: Backend Developer (Java, Spring Boot) [3] 82.426; Java Developer [3] 74.741; Graduate Trainee - Java (12-month contract) [3] 72.791; Backend Engineering Intern [1] 51.133; Python Developer [1] 50.394
- explanations: {"explicit_evidence_only_skills_list": 17, "explicit_matched_total": 30, "missing_but_written_in_resume": ["Graduate Trainee - Java (12-month contract): Spring (preferred)"]}

### q06 (backend): Go backend developer: no Go job exists in the catalogue
- parsed: {'explicit': ['REST APIs', 'PostgreSQL', 'Docker', 'Linux', 'Git', 'Go'], 'inferred_unaccepted': ['SQL'], 'experience': 1, 'projects': 0, 'education': 1, 'resume_text_words': 53}
- relevant 4, ideal P@5 0.8, semantic cosine range [0.309, 0.652], hybrid top-1 {'job': 'Python Developer', 'hybrid': 61.1, 'semantic': 65.2, 'skill': 55.0, 'label': 2}, best relevant rank 1
- keyword P@5 0.40 NDCG@5 0.654 NDCG@10 0.670: Backend Engineering Intern [2] 0.6; Python Developer [2] 0.571; Full Stack Developer (Django, React) [0] 0.571; Python Developer Intern [0] 0.5; Cloud Support Associate (AWS) [1] 0.4
- semantic P@5 0.80 NDCG@5 0.972 NDCG@10 0.938: Python Developer [2] 0.652; Backend Developer (Node.js) [2] 0.625; DevOps Engineer [1] 0.589; Backend Engineering Intern [2] 0.572; Backend Developer (Java, Spring Boot) [2] 0.571
- hybrid P@5 0.40 NDCG@5 0.716 NDCG@10 0.786: Python Developer [2] 61.111; Backend Engineering Intern [2] 56.333; DevOps Engineer [1] 56.324; Full Stack Developer (Django, React) [0] 51.718; Cloud Support Associate (AWS) [1] 48.865
- explanations: {"explicit_evidence_only_skills_list": 11, "explicit_matched_total": 28, "missing_with_related_skill": ["Python Developer: SQL (required) missing, profile has PostgreSQL", "Junior Data Engineer: SQL (required) missing, profile has PostgreSQL", "Java Developer: SQL (required) missing, profile has PostgreSQL", "Backend Developer (Java, Spring Boot): SQL (required) missing, profile has PostgreSQL", "Graduate Trainee - Java (12-month contract): SQL (required) missing, profile has PostgreSQL", "Data Analyst Intern: SQL (required) missing, profile has PostgreSQL", "Data Analyst: SQL (required) missing, profile has PostgreSQL"], "unconfirmed_suggestions": ["Python Developer: SQL", "Junior Data Engineer: SQL", "Java Developer: SQL", "Backend Developer (Java, Spring Boot): SQL", "Graduate Trainee - Java (12-month contract): SQL", "Data Analyst Intern: SQL", "Data Analyst: SQL"], "top5_low_required_coverage": ["#4 Full Stack Developer (Django, React): required 25%, semantic 54.5, hybrid 51.7 [label 0]"]}

### q07 (fullstack): MERN developer who writes skills with alternate spellings
- parsed: {'explicit': ['Express.js', 'React', 'Node.js', 'HTML', 'MongoDB', 'CSS', 'Git', 'JavaScript'], 'inferred_unaccepted': [], 'experience': 0, 'projects': 1, 'education': 1, 'resume_text_words': 49}
- relevant 4, ideal P@5 0.8, semantic cosine range [0.25, 0.851], hybrid top-1 {'job': 'Full Stack Developer (MERN)', 'hybrid': 79.1, 'semantic': 85.1, 'skill': 70.0, 'label': 3}, best relevant rank 1
- keyword P@5 0.80 NDCG@5 0.844 NDCG@10 0.848: Frontend Developer Intern [2] 1.0; Backend Developer (Node.js) [3] 0.571; Frontend Developer (React) [2] 0.571; Full Stack Developer (MERN) [3] 0.571; UI Developer (Angular) [1] 0.333
- semantic P@5 0.80 NDCG@5 1.000 NDCG@10 0.976: Full Stack Developer (MERN) [3] 0.851; Backend Developer (Node.js) [3] 0.713; Frontend Developer (React) [2] 0.596; Frontend Developer Intern [2] 0.59; Full Stack Developer (Django, React) [1] 0.551
- hybrid P@5 0.80 NDCG@5 0.964 NDCG@10 0.965: Full Stack Developer (MERN) [3] 79.053; Frontend Developer Intern [2] 75.408; Backend Developer (Node.js) [3] 70.793; Frontend Developer (React) [2] 63.77; Full Stack Developer (Django, React) [1] 44.08
- explanations: {"explicit_evidence_only_skills_list": 16, "explicit_matched_total": 26, "top5_low_required_coverage": ["#5 Full Stack Developer (Django, React): required 25%, semantic 55.1, hybrid 44.1 [label 1]"]}

### q08 (fullstack): Django and React developer whose frameworks are only in prose
- parsed: {'explicit': ['JavaScript', 'Python', 'PostgreSQL', 'Django', 'REST APIs', 'Docker', 'React'], 'inferred_unaccepted': ['SQL', 'HTML'], 'experience': 1, 'projects': 0, 'education': 1, 'resume_text_words': 65}
- relevant 3, ideal P@5 0.6, semantic cosine range [0.381, 0.883], hybrid top-1 {'job': 'Full Stack Developer (Django, React)', 'hybrid': 89.0, 'semantic': 88.3, 'skill': 90.0, 'label': 3}, best relevant rank 1
- keyword P@5 0.60 NDCG@5 0.972 NDCG@10 0.968: Full Stack Developer (Django, React) [3] 0.857; Backend Engineering Intern [3] 0.8; Python Developer [2] 0.571; Junior Data Engineer [1] 0.5; Frontend Developer Intern [0] 0.4
- semantic P@5 0.60 NDCG@5 0.934 NDCG@10 0.934: Full Stack Developer (Django, React) [3] 0.883; Python Developer [2] 0.724; Backend Engineering Intern [3] 0.692; Full Stack Developer (MERN) [1] 0.654; Backend Developer (Node.js) [0] 0.652
- hybrid P@5 0.60 NDCG@5 1.000 NDCG@10 0.995: Full Stack Developer (Django, React) [3] 88.967; Backend Engineering Intern [3] 77.547; Python Developer [2] 65.442; Junior Data Engineer [1] 55.861; Full Stack Developer (MERN) [1] 50.245
- explanations: {"explicit_evidence_only_skills_list": 14, "explicit_matched_total": 36, "missing_with_related_skill": ["Python Developer: SQL (required) missing, profile has PostgreSQL", "Junior Data Engineer: SQL (required) missing, profile has PostgreSQL", "Backend Developer (Java, Spring Boot): SQL (required) missing, profile has PostgreSQL", "Data Analyst Intern: SQL (required) missing, profile has PostgreSQL", "Data Analyst: SQL (required) missing, profile has PostgreSQL", "Java Developer: SQL (required) missing, profile has PostgreSQL", "Graduate Trainee - Java (12-month contract): SQL (required) missing, profile has PostgreSQL"], "unconfirmed_suggestions": ["Python Developer: SQL", "Junior Data Engineer: SQL", "Frontend Developer Intern: HTML", "Frontend Developer (React): HTML", "UI Developer (Angular): HTML", "Backend Developer (Java, Spring Boot): SQL", "Data Analyst Intern: SQL", "Data Analyst: SQL", "Java Developer: SQL", "Graduate Trainee - Java (12-month contract): SQL"], "top5_low_required_coverage": ["#5 Full Stack Developer (MERN): required 25%, semantic 65.4, hybrid 50.2 [label 1]"]}

### q09 (data_analyst): Accountant moving into data analysis (B.Com, certificate)
- parsed: {'explicit': ['Data Analysis', 'Power BI', 'Excel', 'SQL'], 'inferred_unaccepted': [], 'experience': 1, 'projects': 0, 'education': 1, 'resume_text_words': 62}
- relevant 2, ideal P@5 0.4, semantic cosine range [0.252, 0.8], hybrid top-1 {'job': 'Data Analyst', 'hybrid': 80.0, 'semantic': 80.0, 'skill': 80.0, 'label': 3}, best relevant rank 1
- keyword P@5 0.40 NDCG@5 0.991 NDCG@10 0.991: Data Analyst [3] 0.667; Data Analyst Intern [3] 0.5; Graduate Trainee - Java (12-month contract) [0] 0.2; Java Developer [0] 0.167; Junior Data Engineer [1] 0.167
- semantic P@5 0.40 NDCG@5 1.000 NDCG@10 1.000: Data Analyst [3] 0.8; Data Analyst Intern [3] 0.656; Junior Data Engineer [1] 0.569; Junior Security Analyst (Part-time) [0] 0.401; Frontend Developer Intern [0] 0.395
- hybrid P@5 0.40 NDCG@5 1.000 NDCG@10 1.000: Data Analyst [3] 79.994; Data Analyst Intern [3] 67.335; Junior Data Engineer [1] 43.503; Java Developer [0] 29.338; Python Developer [0] 28.581
- explanations: {"explicit_evidence_only_skills_list": 9, "explicit_matched_total": 11, "missing_with_related_skill": ["Data Analyst Intern: Tableau (preferred) missing, profile has Power BI"], "top5_low_required_coverage": ["#3 Junior Data Engineer: required 33%, semantic 56.9, hybrid 43.5 [label 1]", "#4 Java Developer: required 33%, semantic 33.3, hybrid 29.3 [label 0]", "#5 Python Developer: required 25%, semantic 36.0, hybrid 28.6 [label 0]"]}

### q10 (data_analyst): Statistics graduate between data analysis and ML
- parsed: {'explicit': ['Data Analysis', 'Matplotlib', 'Tableau', 'Python', 'Pandas', 'NumPy', 'SQL', 'R', 'scikit-learn'], 'inferred_unaccepted': ['Machine Learning'], 'experience': 0, 'projects': 2, 'education': 1, 'resume_text_words': 62}
- relevant 4, ideal P@5 0.8, semantic cosine range [0.268, 0.616], hybrid top-1 {'job': 'Data Analyst Intern', 'hybrid': 62.9, 'semantic': 61.6, 'skill': 65.0, 'label': 3}, best relevant rank 1
- keyword P@5 0.80 NDCG@5 1.000 NDCG@10 1.000: Data Analyst Intern [3] 0.75; Data Analyst [2] 0.667; Python Developer Intern [2] 0.5; Machine Learning Engineer [2] 0.429; Machine Learning Intern (NLP) [1] 0.4
- semantic P@5 0.80 NDCG@5 0.981 NDCG@10 0.980: Data Analyst Intern [3] 0.616; Machine Learning Engineer [2] 0.532; Junior Data Engineer [1] 0.529; Python Developer Intern [2] 0.521; Data Analyst [2] 0.519
- hybrid P@5 0.80 NDCG@5 1.000 NDCG@10 1.000: Data Analyst Intern [3] 62.934; Machine Learning Engineer [2] 52.936; Data Analyst [2] 52.457; Python Developer Intern [2] 51.261; Junior Data Engineer [1] 50.386
- explanations: {"explicit_evidence_only_skills_list": 20, "explicit_matched_total": 25, "missing_with_related_skill": ["Machine Learning Engineer: Machine Learning (required) missing, profile has scikit-learn", "Data Analyst: Power BI (required) missing, profile has Tableau", "Machine Learning Intern (NLP): Machine Learning (required) missing, profile has scikit-learn"], "unconfirmed_suggestions": ["Machine Learning Engineer: Machine Learning", "Machine Learning Intern (NLP): Machine Learning"], "top5_low_required_coverage": ["#3 Data Analyst: required 33%, semantic 51.9, hybrid 52.5 [label 2]"]}

### q11 (ml): Computer-vision graduate (TensorFlow, not scikit-learn/PyTorch)
- parsed: {'explicit': ['Computer Vision', 'Deep Learning', 'TensorFlow', 'Matplotlib', 'Python', 'NumPy', 'Keras'], 'inferred_unaccepted': ['Machine Learning'], 'experience': 0, 'projects': 2, 'education': 1, 'resume_text_words': 66}
- relevant 2, ideal P@5 0.4, semantic cosine range [0.216, 0.555], hybrid top-1 {'job': 'Machine Learning Intern (NLP)', 'hybrid': 48.3, 'semantic': 50.5, 'skill': 45.0, 'label': 2}, best relevant rank 1
- keyword P@5 0.20 NDCG@5 0.387 NDCG@10 0.387: Machine Learning Intern (NLP) [2] 0.4; Python Developer Intern [1] 0.25; Data Analyst Intern [0] 0.25; Junior Security Analyst (Part-time) [0] 0.25; Backend Engineering Intern [0] 0.2
- semantic P@5 0.40 NDCG@5 1.000 NDCG@10 1.000: Machine Learning Engineer [3] 0.555; Machine Learning Intern (NLP) [2] 0.505; Python Developer Intern [1] 0.394; Full Stack Developer (Django, React) [0] 0.381; Backend Engineering Intern [0] 0.349
- hybrid P@5 0.40 NDCG@5 0.843 NDCG@10 0.843: Machine Learning Intern (NLP) [2] 48.295; Machine Learning Engineer [3] 40.287; Python Developer Intern [1] 37.617; Backend Engineering Intern [0] 34.943; Full Stack Developer (Django, React) [0] 29.874
- explanations: {"explicit_evidence_only_skills_list": 12, "explicit_matched_total": 12, "missing_with_related_skill": ["Machine Learning Intern (NLP): Machine Learning (required) missing, profile has Deep Learning, Keras, TensorFlow", "Machine Learning Intern (NLP): PyTorch (preferred) missing, profile has Keras, TensorFlow", "Machine Learning Engineer: Machine Learning (required) missing, profile has Deep Learning, Keras, TensorFlow", "Machine Learning Engineer: PyTorch (preferred) missing, profile has Keras, TensorFlow"], "unconfirmed_suggestions": ["Machine Learning Intern (NLP): Machine Learning", "Machine Learning Engineer: Machine Learning"], "top5_low_required_coverage": ["#2 Machine Learning Engineer: required 25%, semantic 55.5, hybrid 40.3 [label 3]", "#5 Full Stack Developer (Django, React): required 25%, semantic 38.1, hybrid 29.9 [label 0]"]}

### q12 (ml): NLP postgraduate with PyTorch and research experience
- parsed: {'explicit': ['Natural Language Processing', 'Machine Learning', 'scikit-learn', 'PyTorch', 'Python', 'Pandas', 'NumPy'], 'inferred_unaccepted': [], 'experience': 1, 'projects': 0, 'education': 1, 'resume_text_words': 57}
- relevant 2, ideal P@5 0.4, semantic cosine range [0.244, 0.697], hybrid top-1 {'job': 'Machine Learning Intern (NLP)', 'hybrid': 81.8, 'semantic': 69.7, 'skill': 100.0, 'label': 3}, best relevant rank 1
- keyword P@5 0.40 NDCG@5 0.997 NDCG@10 0.997: Machine Learning Intern (NLP) [3] 1.0; Machine Learning Engineer [3] 0.714; Python Developer Intern [1] 0.5; Data Analyst [0] 0.333; Data Analyst Intern [1] 0.25
- semantic P@5 0.40 NDCG@5 0.965 NDCG@10 0.992: Machine Learning Intern (NLP) [3] 0.697; Machine Learning Engineer [3] 0.6; Python Developer Intern [1] 0.469; Python Developer [0] 0.455; Full Stack Developer (Django, React) [0] 0.392
- hybrid P@5 0.40 NDCG@5 0.965 NDCG@10 0.990: Machine Learning Intern (NLP) [3] 81.832; Machine Learning Engineer [3] 68.006; Python Developer Intern [1] 48.167; Backend Engineering Intern [0] 36.311; Python Developer [0] 34.328
- explanations: {"explicit_evidence_only_skills_list": 18, "explicit_matched_total": 21, "missing_with_related_skill": ["Data Analyst: Data Analysis (preferred) missing, profile has Pandas"], "top5_low_required_coverage": ["#5 Python Developer: required 25%, semantic 45.5, hybrid 34.3 [label 0]"]}

### q13 (devops): DevOps graduate whose pipelines are Jenkins/GitHub Actions (no literal 'CI/CD')
- parsed: {'explicit': ['GitHub Actions', 'Kubernetes', 'Terraform', 'Jenkins', 'Python', 'Docker', 'Linux', 'Bash', 'AWS', 'Git'], 'inferred_unaccepted': [], 'experience': 1, 'projects': 0, 'education': 1, 'resume_text_words': 70}
- relevant 2, ideal P@5 0.4, semantic cosine range [0.25, 0.774], hybrid top-1 {'job': 'Cloud Support Associate (AWS)', 'hybrid': 82.3, 'semantic': 70.6, 'skill': 100.0, 'label': 3}, best relevant rank 1
- keyword P@5 0.40 NDCG@5 0.991 NDCG@10 0.991: Cloud Support Associate (AWS) [3] 1.0; DevOps Engineer [3] 0.875; Python Developer Intern [0] 0.75; Junior Security Analyst (Part-time) [1] 0.75; Junior Data Engineer [1] 0.5
- semantic P@5 0.40 NDCG@5 0.960 NDCG@10 0.960: DevOps Engineer [3] 0.774; Cloud Support Associate (AWS) [3] 0.706; Full Stack Developer (MERN) [0] 0.537; Junior Data Engineer [1] 0.522; Python Developer [0] 0.512
- hybrid P@5 0.40 NDCG@5 0.956 NDCG@10 0.985: Cloud Support Associate (AWS) [3] 82.344; DevOps Engineer [3] 79.435; Python Developer Intern [0] 61.721; Python Developer [0] 48.734; Junior Data Engineer [1] 48.672
- explanations: {"explicit_evidence_only_skills_list": 26, "explicit_matched_total": 40, "missing_with_related_skill": ["DevOps Engineer: CI/CD (required) missing, profile has GitHub Actions, Jenkins"], "top5_low_required_coverage": ["#5 Junior Data Engineer: required 33%, semantic 52.2, hybrid 48.7 [label 1]"]}

### q14 (devops): System administrator / network support (CCNA)
- parsed: {'explicit': ['Computer Networks', 'Linux', 'Bash'], 'inferred_unaccepted': [], 'experience': 1, 'projects': 0, 'education': 1, 'resume_text_words': 57}
- relevant 2, ideal P@5 0.4, semantic cosine range [0.358, 0.62], hybrid top-1 {'job': 'Junior Security Analyst (Part-time)', 'hybrid': 71.2, 'semantic': 62.0, 'skill': 85.0, 'label': 3}, best relevant rank 1
- keyword P@5 0.40 NDCG@5 0.993 NDCG@10 0.993: Junior Security Analyst (Part-time) [3] 0.75; Cloud Support Associate (AWS) [2] 0.4; Python Developer Intern [0] 0.25; DevOps Engineer [1] 0.25; Java Developer [0] 0.167
- semantic P@5 0.40 NDCG@5 0.972 NDCG@10 0.972: Junior Security Analyst (Part-time) [3] 0.62; DevOps Engineer [1] 0.616; Cloud Support Associate (AWS) [2] 0.564; Backend Developer (Java, Spring Boot) [0] 0.548; Machine Learning Engineer [0] 0.525
- hybrid P@5 0.40 NDCG@5 1.000 NDCG@10 1.000: Junior Security Analyst (Part-time) [3] 71.219; Cloud Support Associate (AWS) [2] 51.824; DevOps Engineer [1] 46.967; Python Developer Intern [0] 34.148; Backend Developer (Java, Spring Boot) [0] 32.885
- explanations: {"explicit_evidence_only_skills_list": 4, "explicit_matched_total": 9, "top5_low_required_coverage": ["#3 DevOps Engineer: required 25%, semantic 61.6, hybrid 47.0 [label 1]", "#4 Python Developer Intern: required 0%, semantic 46.9, hybrid 34.1 [label 0]", "#5 Backend Developer (Java, Spring Boot): required 0%, semantic 54.8, hybrid 32.9 [label 0]"]}

### q15 (out_of_catalogue): Android (Kotlin) developer: no mobile jobs in the catalogue
- parsed: {'explicit': ['Kotlin', 'REST APIs', 'Firebase', 'Android', 'Java', 'Git'], 'inferred_unaccepted': [], 'experience': 0, 'projects': 1, 'education': 1, 'resume_text_words': 43}
- relevant 1, ideal P@5 0.2, semantic cosine range [0.207, 0.435], hybrid top-1 {'job': 'Backend Engineering Intern', 'hybrid': 40.4, 'semantic': 37.3, 'skill': 45.0, 'label': 1}, best relevant rank 8
- keyword P@5 0.00 NDCG@5 0.357 NDCG@10 0.643: Backend Engineering Intern [1] 0.4; Java Developer [1] 0.333; Python Developer [0] 0.286; Full Stack Developer (Django, React) [0] 0.286; Python Developer Intern [0] 0.25
- semantic P@5 0.00 NDCG@5 0.219 NDCG@10 0.366: Backend Developer (Java, Spring Boot) [1] 0.435; Backend Developer (Node.js) [0] 0.415; Full Stack Developer (MERN) [0] 0.409; Python Developer [0] 0.4; Frontend Developer Intern [0] 0.388
- hybrid P@5 0.00 NDCG@5 0.423 NDCG@10 0.631: Backend Engineering Intern [1] 40.401; Python Developer [0] 38.001; Java Developer [1] 36.434; Backend Developer (Java, Spring Boot) [1] 33.079; Full Stack Developer (Django, React) [0] 30.819
- explanations: {"explicit_evidence_only_skills_list": 14, "explicit_matched_total": 14, "top5_low_required_coverage": ["#3 Java Developer: required 33%, semantic 38.5, hybrid 36.4 [label 1]", "#4 Backend Developer (Java, Spring Boot): required 25%, semantic 43.5, hybrid 33.1 [label 1]", "#5 Full Stack Developer (Django, React): required 0%, semantic 38.0, hybrid 30.8 [label 0]"]}

### q16 (out_of_catalogue): Manual/automation QA tester: no QA jobs in the catalogue
- parsed: {'explicit': ['Postman', 'Agile', 'Java', 'Jira', 'SQL', 'REST APIs'], 'inferred_unaccepted': [], 'experience': 1, 'projects': 0, 'education': 1, 'resume_text_words': 66}
- relevant 1, ideal P@5 0.2, semantic cosine range [0.353, 0.602], hybrid top-1 {'job': 'Java Developer', 'hybrid': 52.5, 'semantic': 56.4, 'skill': 46.7, 'label': 1}, best relevant rank 3
- keyword P@5 0.20 NDCG@5 0.983 NDCG@10 0.983: Graduate Trainee - Java (12-month contract) [2] 0.4; Java Developer [1] 0.333; Python Developer [0] 0.286; Backend Developer (Java, Spring Boot) [1] 0.286; Data Analyst Intern [0] 0.25
- semantic P@5 0.00 NDCG@5 0.395 NDCG@10 0.637: Backend Developer (Java, Spring Boot) [1] 0.602; Java Developer [1] 0.564; Junior Data Engineer [0] 0.548; Python Developer [0] 0.529; Backend Developer (Node.js) [0] 0.519
- hybrid P@5 0.20 NDCG@5 0.758 NDCG@10 0.758: Java Developer [1] 52.506; Backend Developer (Java, Spring Boot) [1] 50.096; Graduate Trainee - Java (12-month contract) [2] 47.848; Python Developer [0] 45.734; Backend Engineering Intern [0] 43.403
- explanations: {"explicit_evidence_only_skills_list": 7, "explicit_matched_total": 14}

### q17 (sparse): Very sparse fresher resume (three skills, nothing else)
- parsed: {'explicit': ['Python', 'HTML', 'C'], 'inferred_unaccepted': [], 'experience': 0, 'projects': 0, 'education': 1, 'resume_text_words': 13}
- relevant 1, ideal P@5 0.2, semantic cosine range [0.303, 0.527], hybrid top-1 {'job': 'Python Developer Intern', 'hybrid': 45.6, 'semantic': 52.7, 'skill': 35.0, 'label': 2}, best relevant rank 1
- keyword P@5 0.20 NDCG@5 0.837 NDCG@10 0.837: Python Developer Intern [2] 0.25; Data Analyst Intern [0] 0.25; Junior Security Analyst (Part-time) [0] 0.25; Backend Engineering Intern [1] 0.2; Frontend Developer Intern [1] 0.2
- semantic P@5 0.20 NDCG@5 0.796 NDCG@10 0.931: Python Developer Intern [2] 0.527; Python Developer [1] 0.501; Full Stack Developer (Django, React) [0] 0.483; Machine Learning Engineer [0] 0.48; Machine Learning Intern (NLP) [0] 0.469
- hybrid P@5 0.20 NDCG@5 0.947 NDCG@10 0.947: Python Developer Intern [2] 45.599; Machine Learning Intern (NLP) [0] 42.132; Backend Engineering Intern [1] 40.676; Python Developer [1] 37.055; Frontend Developer Intern [1] 36.318
- explanations: {"explicit_evidence_only_skills_list": 14, "explicit_matched_total": 14, "top5_low_required_coverage": ["#4 Python Developer: required 25%, semantic 50.1, hybrid 37.1 [label 1]", "#5 Frontend Developer Intern: required 33%, semantic 45.0, hybrid 36.3 [label 1]"]}

### q18 (keyword_stuffed): Padded skills list; the only real work is frontend
- parsed: {'explicit': ['Machine Learning', 'Spring Boot', 'JavaScript', 'TensorFlow', 'Power BI', 'Kubernetes', 'Node.js', 'Python', 'Django', 'Docker', 'React', 'Excel', 'Linux', 'Java', 'HTML', 'SQL', 'CSS', 'AWS', 'Git'], 'inferred_unaccepted': [], 'experience': 0, 'projects': 2, 'education': 1, 'resume_text_words': 61}
- relevant 3, ideal P@5 0.6, semantic cosine range [0.364, 0.731], hybrid top-1 {'job': 'Frontend Developer Intern', 'hybrid': 79.3, 'semantic': 65.4, 'skill': 100.0, 'label': 3}, best relevant rank 1
- keyword P@5 0.20 NDCG@5 0.510 NDCG@10 0.521: Frontend Developer Intern [3] 1.0; Java Developer [0] 0.833; Cloud Support Associate (AWS) [0] 0.8; Python Developer Intern [0] 0.75; Data Analyst Intern [0] 0.75
- semantic P@5 0.60 NDCG@5 0.932 NDCG@10 0.898: Frontend Developer (React) [3] 0.731; Full Stack Developer (MERN) [2] 0.692; Full Stack Developer (Django, React) [1] 0.665; Frontend Developer Intern [3] 0.654; Backend Developer (Node.js) [1] 0.604
- hybrid P@5 0.60 NDCG@5 0.952 NDCG@10 0.875: Frontend Developer Intern [3] 79.263; Frontend Developer (React) [3] 71.851; Full Stack Developer (Django, React) [1] 68.901; Python Developer Intern [0] 63.74; Full Stack Developer (MERN) [2] 63.541
- explanations: {"explicit_evidence_only_skills_list": 63, "explicit_matched_total": 70, "missing_but_written_in_resume": ["Graduate Trainee - Java (12-month contract): Spring (preferred)"], "missing_with_related_skill": ["Data Analyst Intern: Tableau (preferred) missing, profile has Power BI", "Machine Learning Intern (NLP): PyTorch (preferred) missing, profile has TensorFlow", "Data Analyst: Data Analysis (preferred) missing, profile has Power BI", "Machine Learning Engineer: PyTorch (preferred) missing, profile has TensorFlow"]}

## Catalogue

```
{
 "most_similar_by_text": [
  {
   "a": "Backend Developer (Node.js)",
   "b": "Full Stack Developer (MERN)",
   "cosine": 0.828,
   "skill_jaccard": 0.556
  },
  {
   "a": "Backend Developer (Java, Spring Boot)",
   "b": "Java Developer",
   "cosine": 0.797,
   "skill_jaccard": 0.3
  },
  {
   "a": "Python Developer",
   "b": "Backend Engineering Intern",
   "cosine": 0.757,
   "skill_jaccard": 0.5
  },
  {
   "a": "Backend Engineering Intern",
   "b": "Frontend Developer Intern",
   "cosine": 0.757,
   "skill_jaccard": 0.111
  },
  {
   "a": "Backend Developer (Node.js)",
   "b": "Frontend Developer Intern",
   "cosine": 0.753,
   "skill_jaccard": 0.091
  },
  {
   "a": "Java Developer",
   "b": "Graduate Trainee - Java (12-month contract)",
   "cosine": 0.746,
   "skill_jaccard": 0.222
  },
  {
   "a": "Python Developer",
   "b": "Full Stack Developer (Django, React)",
   "cosine": 0.735,
   "skill_jaccard": 0.556
  },
  {
   "a": "Data Analyst",
   "b": "Data Analyst Intern",
   "cosine": 0.734,
   "skill_jaccard": 0.429
  },
  {
   "a": "Python Developer Intern",
   "b": "Backend Engineering Intern",
   "cosine": 0.733,
   "skill_jaccard": 0.286
  },
  {
   "a": "Backend Engineering Intern",
   "b": "Full Stack Developer (Django, React)",
   "cosine": 0.73,
   "skill_jaccard": 0.714
  }
 ],
 "most_similar_by_skills": [
  {
   "a": "Backend Engineering Intern",
   "b": "Full Stack Developer (Django, React)",
   "cosine": 0.73,
   "skill_jaccard": 0.714
  },
  {
   "a": "Python Developer",
   "b": "Full Stack Developer (Django, React)",
   "cosine": 0.735,
   "skill_jaccard": 0.556
  },
  {
   "a": "Backend Developer (Node.js)",
   "b": "Full Stack Developer (MERN)",
   "cosine": 0.828,
   "skill_jaccard": 0.556
  },
  {
   "a": "Python Developer",
   "b": "Backend Engineering Intern",
   "cosine": 0.757,
   "skill_jaccard": 0.5
  },
  {
   "a": "Backend Developer (Java, Spring Boot)",
   "b": "Graduate Trainee - Java (12-month contract)",
   "cosine": 0.716,
   "skill_jaccard": 0.5
  },
  {
   "a": "Frontend Developer (React)",
   "b": "Frontend Developer Intern",
   "cosine": 0.711,
   "skill_jaccard": 0.5
  },
  {
   "a": "Cloud Support Associate (AWS)",
   "b": "Junior Security Analyst (Part-time)",
   "cosine": 0.444,
   "skill_jaccard": 0.5
  },
  {
   "a": "Python Developer",
   "b": "Junior Data Engineer",
   "cosine": 0.663,
   "skill_jaccard": 0.444
  }
 ],
 "text_cosine_between_jobs": {
  "min": 0.269,
  "mean": 0.508,
  "max": 0.828
 },
 "skill_frequency": {
  "Python": {
   "required": 7,
   "preferred": 4
  },
  "Docker": {
   "required": 1,
   "preferred": 7
  },
  "SQL": {
   "required": 7,
   "preferred": 0
  },
  "Git": {
   "required": 3,
   "preferred": 4
  },
  "Linux": {
   "required": 3,
   "preferred": 2
  },
  "REST APIs": {
   "required": 2,
   "preferred": 2
  },
  "PostgreSQL": {
   "required": 2,
   "preferred": 2
  },
  "TypeScript": {
   "required": 1,
   "preferred": 3
  },
  "React": {
   "required": 3,
   "preferred": 1
  },
  "AWS": {
   "required": 1,
   "preferred": 3
  },
  "Pandas": {
   "required": 1,
   "preferred": 2
  },
  "JavaScript": {
   "required": 3,
   "preferred": 0
  },
  "Java": {
   "required": 3,
   "preferred": 0
  },
  "Unit Testing": {
   "required": 0,
   "preferred": 3
  },
  "HTML": {
   "required": 3,
   "preferred": 0
  },
  "CSS": {
   "required": 3,
   "preferred": 0
  },
  "Bash": {
   "required": 0,
   "preferred": 3
  },
  "FastAPI": {
   "required": 0,
   "preferred": 2
  },
  "Node.js": {
   "required": 2,
   "preferred": 0
  },
  "Express.js": {
   "required": 2,
   "preferred": 0
  },
  "MongoDB": {
   "required": 2,
   "preferred": 0
  },
  "Spring Boot": {
   "required": 1,
   "preferred": 1
  },
  "Object-Oriented Programming": {
   "required": 2,
   "preferred": 0
  },
  "Django": {
   "required": 1,
   "preferred": 1
  },
  "Excel": {
   "required": 2,
   "preferred": 0
  },
  "Machine Learning": {
   "required": 2,
   "preferred": 0
  },
  "PyTorch": {
   "required": 0,
   "preferred": 2
  },
  "Redis": {
   "required": 0,
   "preferred": 1
  },
  "Hibernate": {
   "required": 0,
   "preferred": 1
  },
  "Kafka": {
   "required": 0,
   "preferred": 1
  },
  "Redux": {
   "required": 0,
   "preferred": 1
  },
  "Figma": {
   "required": 0,
   "preferred": 1
  },
  "Angular": {
   "required": 1,
   "preferred": 0
  },
  "Data Structures and Algorithms": {
   "required": 1,
   "preferred": 0
  },
  "Spring": {
   "required": 0,
   "preferred": 1
  },
  "Power BI": {
   "required": 1,
   "preferred": 0
  },
  "Data Analysis": {
   "required": 0,
   "preferred": 1
  },
  "Tableau": {
   "required": 0,
   "preferred": 1
  },
  "Apache Airflow": {
   "required": 0,
   "preferred": 1
  },
  "scikit-learn": {
   "required": 1,
   "preferred": 0
  },
  "Natural Language Processing": {
   "required": 0,
   "preferred": 1
  },
  "NumPy": {
   "required": 0,
   "preferred": 1
  },
  "CI/CD": {
   "required": 1,
   "preferred": 0
  },
  "Kubernetes": {
   "required": 0,
   "preferred": 1
  },
  "Terraform": {
   "required": 0,
   "preferred": 1
  },
  "Computer Networks": {
   "required": 1,
   "preferred": 0
  }
 },
 "taxonomy_skills_in_no_job": [
  ".NET",
  "Agile",
  "Android",
  "Bootstrap",
  "C",
  "C#",
  "C++",
  "Computer Vision",
  "DBMS",
  "Dart",
  "Deep Learning",
  "Firebase",
  "Flask",
  "Flutter",
  "GitHub",
  "GitHub Actions",
  "Go",
  "Google Cloud",
  "GraphQL",
  "Jenkins",
  "Jira",
  "Keras",
  "Kotlin",
  "Laravel",
  "MATLAB",
  "Matplotlib",
  "Microsoft Azure",
  "MySQL",
  "Next.js",
  "Nginx",
  "Operating Systems",
  "Oracle Database",
  "PHP",
  "Postman",
  "R",
  "React Native",
  "Ruby",
  "Ruby on Rails",
  "Rust",
  "SQLite",
  "Scala",
  "Swift",
  "Tailwind CSS",
  "TensorFlow",
  "Vite",
  "Vue.js",
  "jQuery"
 ],
 "jobs": [
  {
   "id": "sample-001",
   "title": "Python Developer",
   "required": 4,
   "preferred": 3,
   "description_words": 54,
   "job_text_words": 61
  },
  {
   "id": "sample-002",
   "title": "Python Developer Intern",
   "required": 2,
   "preferred": 2,
   "description_words": 49,
   "job_text_words": 53
  },
  {
   "id": "sample-003",
   "title": "Backend Developer (Node.js)",
   "required": 4,
   "preferred": 3,
   "description_words": 48,
   "job_text_words": 55
  },
  {
   "id": "sample-004",
   "title": "Backend Developer (Java, Spring Boot)",
   "required": 4,
   "preferred": 3,
   "description_words": 48,
   "job_text_words": 60
  },
  {
   "id": "sample-005",
   "title": "Backend Engineering Intern",
   "required": 2,
   "preferred": 3,
   "description_words": 44,
   "job_text_words": 50
  },
  {
   "id": "sample-006",
   "title": "Frontend Developer (React)",
   "required": 4,
   "preferred": 3,
   "description_words": 49,
   "job_text_words": 56
  },
  {
   "id": "sample-007",
   "title": "Frontend Developer Intern",
   "required": 3,
   "preferred": 2,
   "description_words": 43,
   "job_text_words": 48
  },
  {
   "id": "sample-008",
   "title": "UI Developer (Angular)",
   "required": 4,
   "preferred": 2,
   "description_words": 46,
   "job_text_words": 54
  },
  {
   "id": "sample-009",
   "title": "Full Stack Developer (MERN)",
   "required": 4,
   "preferred": 3,
   "description_words": 45,
   "job_text_words": 53
  },
  {
   "id": "sample-010",
   "title": "Full Stack Developer (Django, React)",
   "required": 4,
   "preferred": 3,
   "description_words": 46,
   "job_text_words": 56
  },
  {
   "id": "sample-011",
   "title": "Java Developer",
   "required": 3,
   "preferred": 3,
   "description_words": 43,
   "job_text_words": 52
  },
  {
   "id": "sample-012",
   "title": "Graduate Trainee - Java (12-month contract)",
   "required": 3,
   "preferred": 2,
   "description_words": 44,
   "job_text_words": 54
  },
  {
   "id": "sample-013",
   "title": "Data Analyst",
   "required": 3,
   "preferred": 3,
   "description_words": 49,
   "job_text_words": 56
  },
  {
   "id": "sample-014",
   "title": "Data Analyst Intern",
   "required": 2,
   "preferred": 2,
   "description_words": 41,
   "job_text_words": 45
  },
  {
   "id": "sample-015",
   "title": "Junior Data Engineer",
   "required": 3,
   "preferred": 3,
   "description_words": 51,
   "job_text_words": 58
  },
  {
   "id": "sample-016",
   "title": "Machine Learning Engineer",
   "required": 4,
   "preferred": 3,
   "description_words": 42,
   "job_text_words": 50
  },
  {
   "id": "sample-017",
   "title": "Machine Learning Intern (NLP)",
   "required": 2,
   "preferred": 3,
   "description_words": 43,
   "job_text_words": 52
  },
  {
   "id": "sample-018",
   "title": "DevOps Engineer",
   "required": 4,
   "preferred": 4,
   "description_words": 48,
   "job_text_words": 55
  },
  {
   "id": "sample-019",
   "title": "Cloud Support Associate (AWS)",
   "required": 2,
   "preferred": 3,
   "description_words": 42,
   "job_text_words": 48
  },
  {
   "id": "sample-020",
   "title": "Junior Security Analyst (Part-time)",
   "required": 2,
   "preferred": 2,
   "description_words": 44,
   "job_text_words": 50
  }
 ],
 "hybrid_top5_exposure": [
  {
   "title": "Python Developer",
   "top5": 11,
   "top5_not_relevant": 9
  },
  {
   "title": "Backend Engineering Intern",
   "top5": 10,
   "top5_not_relevant": 8
  },
  {
   "title": "Python Developer Intern",
   "top5": 7,
   "top5_not_relevant": 5
  },
  {
   "title": "Frontend Developer Intern",
   "top5": 7,
   "top5_not_relevant": 2
  },
  {
   "title": "Full Stack Developer (MERN)",
   "top5": 6,
   "top5_not_relevant": 3
  },
  {
   "title": "Full Stack Developer (Django, React)",
   "top5": 6,
   "top5_not_relevant": 5
  },
  {
   "title": "Frontend Developer (React)",
   "top5": 5,
   "top5_not_relevant": 0
  },
  {
   "title": "Backend Developer (Node.js)",
   "top5": 4,
   "top5_not_relevant": 2
  },
  {
   "title": "Backend Developer (Java, Spring Boot)",
   "top5": 4,
   "top5_not_relevant": 3
  },
  {
   "title": "Java Developer",
   "top5": 4,
   "top5_not_relevant": 3
  },
  {
   "title": "Junior Data Engineer",
   "top5": 4,
   "top5_not_relevant": 4
  },
  {
   "title": "UI Developer (Angular)",
   "top5": 3,
   "top5_not_relevant": 1
  },
  {
   "title": "Machine Learning Engineer",
   "top5": 3,
   "top5_not_relevant": 0
  },
  {
   "title": "Machine Learning Intern (NLP)",
   "top5": 3,
   "top5_not_relevant": 1
  },
  {
   "title": "DevOps Engineer",
   "top5": 3,
   "top5_not_relevant": 2
  },
  {
   "title": "Cloud Support Associate (AWS)",
   "top5": 3,
   "top5_not_relevant": 1
  },
  {
   "title": "Graduate Trainee - Java (12-month contract)",
   "top5": 2,
   "top5_not_relevant": 0
  },
  {
   "title": "Data Analyst",
   "top5": 2,
   "top5_not_relevant": 0
  },
  {
   "title": "Data Analyst Intern",
   "top5": 2,
   "top5_not_relevant": 0
  },
  {
   "title": "Junior Security Analyst (Part-time)",
   "top5": 1,
   "top5_not_relevant": 0
  }
 ]
}
```
