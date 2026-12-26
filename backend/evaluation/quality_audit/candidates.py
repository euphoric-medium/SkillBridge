"""Matching-quality audit dataset "qa-eval-1": 18 synthetic resumes with relevance labels.

NOT REAL PEOPLE. Every resume below was written for this audit: the names are
placeholders ("Test Candidate"), contact details use example.com, and every
employer and institution is invented. The jobs are the app's own sample
catalogue (app/modules/jobs/sample_jobs.py).

Unlike dev-eval-1, candidates are plain resume TEXT and go through the real
parser (parse_resume -> profile_from_extraction), so extraction, alias
normalisation and skill inference are part of what is evaluated. Inferred
skills stay unaccepted, as after a real upload.

Labels were written by hand BEFORE any algorithm ranked these candidates.
Rubric (job judged against what a human reads in the whole resume, not
against what the parser extracted; seniority, location and employment type
are ignored):

    3  strong fit: the job is the candidate's demonstrated role family AND
       the resume shows most of its required skills (anywhere in the text)
    2  good fit: same or adjacent role family with a clear skill/stack gap,
       or the right skills for a neighbouring role
    1  weak fit: only transferable skills (a shared language, tool or
       fundamentals) for a different role
    0  not relevant

"Relevant" for Precision/Recall = label >= 2. Unlisted jobs are 0.
"""

from dataclasses import dataclass, field

DATASET_VERSION = "qa-eval-1"
RELEVANT_THRESHOLD = 2


@dataclass(frozen=True)
class Resume:
    id: str
    background: str  # role family, for grouping results
    probe: str       # what this case is meant to test
    text: str
    labels: dict[str, int] = field(default_factory=dict)


def _r(body: str) -> str:
    return "Test Candidate\ncandidate@example.com\n" + body.strip() + "\n"


RESUMES: list[Resume] = [
    # ---------------- Frontend ----------------
    Resume("q01", "frontend", "React fresher with an internship (core case)", _r("""
Summary
Computer science graduate who builds accessible, responsive web interfaces.
Skills
React, JavaScript, TypeScript, HTML, CSS, Git, Figma
Experience
Frontend Intern | Fictional Web Studio | Jan 2025 - Jun 2025
- Built reusable React components for a booking dashboard.
- Fixed responsive layout bugs and improved Lighthouse accessibility scores.
Projects
Recipe Finder
- Single-page app in React and TypeScript that searches recipes from a public API.
Education
B.Tech in Computer Science, Fictional Institute of Technology, 2025
"""), {"sample-006": 3, "sample-007": 3, "sample-008": 2, "sample-009": 1, "sample-010": 1}),

    Resume("q02", "frontend", "Angular developer with one year of experience", _r("""
Summary
Frontend developer with one year of experience building Angular applications for banking clients.
Skills
Angular, TypeScript, RxJS, HTML, CSS, REST APIs, Unit Testing, Git
Experience
Associate Software Engineer | Fictional Banking Software Pvt Ltd | Jul 2024 - Present
- Developed Angular screens for loan applications using TypeScript and RxJS.
- Wrote unit tests with Jasmine and integrated REST APIs from the backend team.
Education
B.E. in Information Technology, Fictional Engineering College, 2024
"""), {"sample-008": 3, "sample-006": 2, "sample-007": 2, "sample-009": 1}),

    Resume("q03", "frontend", "Self-taught frontend learner, commerce degree, no framework", _r("""
Summary
Commerce graduate switching to web development after a frontend bootcamp.
Skills
HTML, CSS, JavaScript, Bootstrap, Figma
Projects
Portfolio Website
- Responsive personal portfolio built with HTML, CSS and JavaScript, hosted on GitHub Pages.
Bakery Landing Page
- Landing page for a fictional bakery designed in Figma and built with Bootstrap.
Certifications
Frontend Web Development Bootcamp, Fictional Online Academy
Education
B.Com, Fictional Commerce College, 2023
"""), {"sample-007": 3, "sample-006": 2, "sample-008": 1, "sample-009": 1}),

    # ---------------- Backend ----------------
    Resume("q04", "backend", "Node.js backend developer with one year of experience", _r("""
Summary
Backend developer building Node.js services for an e-commerce startup.
Skills
Node.js, Express.js, JavaScript, MongoDB, Redis, Docker, REST APIs, Git
Experience
Software Developer | Fictional Cart Pvt Ltd | Jun 2024 - Present
- Built order and inventory REST APIs with Node.js, Express.js and MongoDB.
- Added Redis caching and packaged services with Docker.
Education
B.Tech in Computer Science, Fictional Institute of Technology, 2024
"""), {"sample-003": 3, "sample-009": 2, "sample-001": 1, "sample-005": 1, "sample-007": 1, "sample-018": 1}),

    Resume("q05", "backend", "Java and Spring Boot fresher with an MCA", _r("""
Summary
MCA graduate interested in backend development with Java.
Skills
Java, Spring Boot, Hibernate, MySQL, SQL, Object-Oriented Programming, Data Structures and Algorithms, JUnit, Git
Projects
Hostel Management System
- Spring Boot REST service with Hibernate and MySQL for room allocation.
- Wrote JUnit tests for the booking rules.
Education
MCA, Fictional University, 2025
BCA, Fictional College of Computing, 2023
"""), {"sample-004": 3, "sample-011": 3, "sample-012": 3, "sample-001": 1, "sample-005": 1, "sample-015": 1}),

    Resume("q06", "backend", "Go backend developer: no Go job exists in the catalogue", _r("""
Summary
Backend developer who writes Go microservices.
Skills
Go, PostgreSQL, Docker, REST APIs, Linux, Git
Experience
Backend Developer | Fictional Logistics Tech | Aug 2024 - Present
- Built shipment-tracking microservices in Golang with PostgreSQL.
- Deployed services in Docker containers on Linux servers.
Education
B.Tech in Computer Science, Fictional Institute of Technology, 2024
"""), {"sample-001": 2, "sample-003": 2, "sample-004": 2, "sample-005": 2, "sample-011": 1, "sample-012": 1,
       "sample-015": 1, "sample-018": 1, "sample-019": 1}),

    # ---------------- Full stack ----------------
    Resume("q07", "fullstack", "MERN developer who writes skills with alternate spellings", _r("""
Summary
Full-stack developer who ships MERN apps.
Skills
ReactJS, NodeJS, ExpressJS, Mongo, JS, HTML5, CSS3, Git
Projects
Event Booking App
- Full-stack app with a NodeJS and ExpressJS API, a Mongo database and a ReactJS client.
Education
BCA, Fictional College of Computing, 2025
"""), {"sample-009": 3, "sample-003": 3, "sample-006": 2, "sample-007": 2, "sample-008": 1, "sample-010": 1}),

    Resume("q08", "fullstack", "Django and React developer whose frameworks are only in prose", _r("""
Summary
Full-stack developer at a health-tech startup.
Skills
Python, JavaScript
Experience
Full Stack Developer | Fictional Clinic Software | Jan 2024 - Present
- Built appointment APIs using the Django REST Framework and a PostgreSQL database.
- Developed the patient portal in React and packaged both apps with Docker.
Education
B.Tech in Information Technology, Fictional Engineering College, 2023
"""), {"sample-010": 3, "sample-005": 3, "sample-001": 2, "sample-006": 1, "sample-009": 1, "sample-015": 1,
       "sample-002": 1}),

    # ---------------- Data analysis ----------------
    Resume("q09", "data_analyst", "Accountant moving into data analysis (B.Com, certificate)", _r("""
Summary
Accounts executive moving into data analysis after a data analytics certificate.
Skills
Excel, SQL, Power BI, Data Analysis, Tally
Experience
Accounts Executive | Fictional Traders | Apr 2022 - Mar 2025
- Built monthly sales and expense reports in Excel with pivot tables.
- Created a Power BI dashboard for branch revenue.
Certifications
Data Analytics Professional Certificate, Fictional Online Academy
Education
B.Com, Fictional Commerce College, 2022
"""), {"sample-013": 3, "sample-014": 3, "sample-015": 1}),

    Resume("q10", "data_analyst", "Statistics graduate between data analysis and ML", _r("""
Summary
Statistics graduate who enjoys exploratory analysis and visual storytelling.
Skills
Python, Pandas, NumPy, Matplotlib, Tableau, SQL, R, Data Analysis
Projects
Rainfall Trends
- Analysed 30 years of rainfall data with Pandas and built Tableau dashboards.
Churn Prediction
- Course project: logistic regression with scikit-learn to predict customer churn.
Education
B.Sc in Statistics, Fictional Science College, 2025
"""), {"sample-014": 3, "sample-013": 2, "sample-016": 2, "sample-002": 2, "sample-015": 1, "sample-017": 1}),

    # ---------------- Machine learning ----------------
    Resume("q11", "ml", "Computer-vision graduate (TensorFlow, not scikit-learn/PyTorch)", _r("""
Summary
Graduate focused on deep learning for computer vision.
Skills
Python, TensorFlow, Keras, OpenCV, Deep Learning, NumPy, Matplotlib
Projects
Crop Disease Detection
- Trained a convolutional neural network in TensorFlow and Keras to classify leaf images.
Traffic Sign Recognition
- Image preprocessing with OpenCV and a Keras classifier.
Education
B.Tech in Electronics and Communication, Fictional Institute of Technology, 2025
"""), {"sample-016": 3, "sample-017": 2, "sample-002": 1}),

    Resume("q12", "ml", "NLP postgraduate with PyTorch and research experience", _r("""
Summary
M.Tech student researching text classification with transformer models.
Skills
Python, PyTorch, Natural Language Processing, Machine Learning, scikit-learn, Pandas, NumPy, Hugging Face Transformers
Experience
Research Intern | Fictional AI Research Lab | May 2024 - Jul 2024
- Fine-tuned transformer models for Hindi news classification in PyTorch.
- Built baselines with scikit-learn and wrote up results.
Education
M.Tech in Artificial Intelligence, Fictional University, 2025
"""), {"sample-017": 3, "sample-016": 3, "sample-002": 1, "sample-014": 1}),

    # ---------------- DevOps / cloud / infrastructure ----------------
    Resume("q13", "devops", "DevOps graduate whose pipelines are Jenkins/GitHub Actions (no literal 'CI/CD')", _r("""
Summary
Graduate who automates infrastructure and deployments.
Skills
AWS, Terraform, Kubernetes, Docker, Jenkins, GitHub Actions, Linux, Bash, Python, Git
Experience
DevOps Intern | Fictional SaaS Company | Jan 2025 - Jun 2025
- Wrote Jenkins and GitHub Actions pipelines that build and deploy Docker images to Kubernetes.
- Provisioned AWS resources with Terraform.
Certifications
AWS Certified Cloud Practitioner
Education
B.Tech in Computer Science, Fictional Institute of Technology, 2025
"""), {"sample-018": 3, "sample-019": 3, "sample-020": 1, "sample-015": 1}),

    Resume("q14", "devops", "System administrator / network support (CCNA)", _r("""
Summary
IT support engineer looking for an infrastructure or security operations role.
Skills
Linux, Computer Networks, Bash, Windows Server, Active Directory, Troubleshooting
Experience
IT Support Engineer | Fictional Hospital Group | Jun 2023 - Present
- Administered Linux and Windows servers and user accounts in Active Directory.
- Diagnosed network outages and maintained firewall rules.
Certifications
CCNA
Education
B.Sc in Information Technology, Fictional Science College, 2023
"""), {"sample-020": 3, "sample-019": 2, "sample-018": 1}),

    # ---------------- Out of catalogue / edge cases ----------------
    Resume("q15", "out_of_catalogue", "Android (Kotlin) developer: no mobile jobs in the catalogue", _r("""
Summary
Android developer building consumer apps in Kotlin.
Skills
Kotlin, Android, Java, Firebase, REST APIs, Git
Projects
Expense Tracker App
- Android app in Kotlin with Firebase sync and offline storage.
Education
B.Tech in Computer Science, Fictional Institute of Technology, 2025
"""), {"sample-012": 2, "sample-011": 1, "sample-004": 1, "sample-005": 1}),

    Resume("q16", "out_of_catalogue", "Manual/automation QA tester: no QA jobs in the catalogue", _r("""
Summary
QA engineer who writes test cases and Selenium automation.
Skills
Selenium, Java, Manual Testing, Postman, SQL, Jira, Agile
Experience
QA Engineer | Fictional Insurance Tech | Jul 2023 - Present
- Wrote and executed test cases for policy workflows; automated regression suites with Selenium and Java.
- Tested REST endpoints with Postman and logged defects in Jira.
Education
B.Sc in Computer Science, Fictional Science College, 2023
"""), {"sample-012": 2, "sample-011": 1, "sample-004": 1}),

    Resume("q17", "sparse", "Very sparse fresher resume (three skills, nothing else)", _r("""
Skills
Python, C, HTML
Education
B.Sc in Computer Science, Fictional Science College, 2025
"""), {"sample-002": 2, "sample-001": 1, "sample-005": 1, "sample-007": 1}),

    Resume("q18", "keyword_stuffed", "Padded skills list; the only real work is frontend", _r("""
Skills
Python, Java, JavaScript, React, Node.js, Django, Spring Boot, AWS, Docker, Kubernetes, Machine Learning, TensorFlow, Power BI, SQL, Excel, Linux, HTML, CSS, Git
Projects
Weather Dashboard
- React app showing forecasts from a public weather API.
Todo App
- React and CSS todo list with local storage.
Education
B.Tech in Computer Science, Fictional Institute of Technology, 2025
"""), {"sample-006": 3, "sample-007": 3, "sample-009": 2, "sample-001": 1, "sample-003": 1, "sample-008": 1,
       "sample-010": 1, "sample-013": 1, "sample-016": 1, "sample-018": 1}),
]
