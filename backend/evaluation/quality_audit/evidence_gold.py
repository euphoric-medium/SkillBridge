"""Golden set "evidence-gold-1": which resume line an explanation should quote for a matched skill.

Hand-written from the qa-eval resume text (candidates.py, NOT REAL PEOPLE) BEFORE
the evidence-selection code for explanation-3 exists. Each case names one skill
the candidate has, and the line and strength an explanation should show for it.

Strength, best first:
    work       a description line of an experience or project entry that the
               resume itself contains (extracted, not edited by the candidate).
               Experience before projects, then document order.
    mentioned  another non-Skills line, e.g. the summary or a certification.
    listed     only the Skills section names it.
    none       no resume line: the skill was added by the candidate.

"Names the skill" means a catalogue alias of it (skill_catalog.SKILLS), with one
narrowing for ambiguous skills: outside the Skills section only a safe alias or
the exact canonical spelling counts ("Excel", "Android"), and one- or two-letter
names (C, R, Go) never count in prose. Nothing else is stretched: "unit tests"
is not Unit Testing, "analysed data" is not Data Analysis, and a Spring Boot
project is not evidence of Java.

A case may set up the profile first:
    accept_inferred   every inferred suggestion is accepted by the candidate
    candidate_added   the candidate adds the skill and a project naming it
    edited_entry      the candidate rewrites the entry that held the work line
    related           the skill is matched through a related job skill

Fields: expected line without its bullet mark; entry is the explanation's entry
label (title at organisation, or project name). For accept_inferred and related
cases, the line is the source skill's line.
"""

from dataclasses import dataclass

GOLD_VERSION = "evidence-gold-1"


@dataclass(frozen=True)
class GoldCase:
    id: str
    candidate: str
    skill: str                 # the job skill being explained
    strength: str              # work / mentioned / listed / none
    section: str | None        # experience / projects / summary / certifications / skills / None
    line: str | None
    entry: str | None = None   # for work evidence
    setup: str | None = None
    source: str | None = None  # the candidate's skill, when it differs from `skill`
    note: str = ""


def _c(*args, **kwargs) -> GoldCase:
    return GoldCase(*args, **kwargs)


CASES: list[GoldCase] = [
    # q01 React fresher
    _c("G01", "q01", "React", "work", "experience", "Built reusable React components for a booking dashboard.",
       "Frontend Intern at Fictional Web Studio"),
    _c("G02", "q01", "TypeScript", "work", "projects",
       "Single-page app in React and TypeScript that searches recipes from a public API.", "Recipe Finder",
       note="no experience line names it, so the project line"),
    _c("G03", "q01", "Figma", "listed", "skills", "React, JavaScript, TypeScript, HTML, CSS, Git, Figma"),
    _c("G04", "q01", "Git", "listed", "skills", "React, JavaScript, TypeScript, HTML, CSS, Git, Figma"),
    # q02 Angular
    _c("G05", "q02", "Angular", "work", "experience",
       "Developed Angular screens for loan applications using TypeScript and RxJS.",
       "Associate Software Engineer at Fictional Banking Software Pvt Ltd",
       note="explanation-2 quotes the summary instead"),
    _c("G06", "q02", "REST APIs", "work", "experience",
       "Wrote unit tests with Jasmine and integrated REST APIs from the backend team.",
       "Associate Software Engineer at Fictional Banking Software Pvt Ltd"),
    _c("G07", "q02", "Unit Testing", "listed", "skills",
       "Angular, TypeScript, RxJS, HTML, CSS, REST APIs, Unit Testing, Git",
       note='"unit tests" is not an alias, so not stretched'),
    # q03 bootcamp frontend
    _c("G08", "q03", "Figma", "work", "projects",
       "Landing page for a fictional bakery designed in Figma and built with Bootstrap.", "Bakery Landing Page"),
    _c("G09", "q03", "JavaScript", "work", "projects",
       "Responsive personal portfolio built with HTML, CSS and JavaScript, hosted on GitHub Pages.",
       "Portfolio Website"),
    # q04 Node backend
    _c("G10", "q04", "Node.js", "work", "experience",
       "Built order and inventory REST APIs with Node.js, Express.js and MongoDB.",
       "Software Developer at Fictional Cart Pvt Ltd", note="explanation-2 quotes the summary instead"),
    _c("G11", "q04", "Redis", "work", "experience", "Added Redis caching and packaged services with Docker.",
       "Software Developer at Fictional Cart Pvt Ltd"),
    _c("G12", "q04", "Node.js", "mentioned", "summary",
       "Backend developer building Node.js services for an e-commerce startup.", setup="edited_entry",
       note="the rewritten entry is cited as edited by the candidate, never quoted as resume text"),
    # q05 Java/Spring
    _c("G13", "q05", "Java", "mentioned", "summary", "MCA graduate interested in backend development with Java.",
       note="no work line names Java; the Spring Boot project is not stretched into Java"),
    _c("G14", "q05", "Spring Boot", "work", "projects",
       "Spring Boot REST service with Hibernate and MySQL for room allocation.", "Hostel Management System"),
    _c("G15", "q05", "Unit Testing", "work", "projects", "Wrote JUnit tests for the booking rules.",
       "Hostel Management System", note="JUnit is an alias of Unit Testing"),
    _c("G16", "q05", "Data Structures and Algorithms", "listed", "skills",
       "Java, Spring Boot, Hibernate, MySQL, SQL, Object-Oriented Programming, Data Structures and Algorithms, "
       "JUnit, Git"),
    # q06 Go backend
    _c("G17", "q06", "Go", "work", "experience", "Built shipment-tracking microservices in Golang with PostgreSQL.",
       "Backend Developer at Fictional Logistics Tech", note='"Golang" is a safe alias; bare "Go" never is'),
    _c("G18", "q06", "Linux", "work", "experience", "Deployed services in Docker containers on Linux servers.",
       "Backend Developer at Fictional Logistics Tech"),
    _c("G19", "q06", "REST APIs", "listed", "skills", "Go, PostgreSQL, Docker, REST APIs, Linux, Git",
       note='"microservices" is not REST APIs'),
    _c("G20", "q06", "Kubernetes", "none", None, None, setup="candidate_added",
       note="added by the candidate with a project they wrote; that project is cited as theirs, never as resume text"),
    # q07 MERN, alternate spellings
    _c("G21", "q07", "React", "work", "projects",
       "Full-stack app with a NodeJS and ExpressJS API, a Mongo database and a ReactJS client.", "Event Booking App"),
    _c("G22", "q07", "MongoDB", "work", "projects",
       "Full-stack app with a NodeJS and ExpressJS API, a Mongo database and a ReactJS client.", "Event Booking App"),
    _c("G23", "q07", "JavaScript", "listed", "skills", "ReactJS, NodeJS, ExpressJS, Mongo, JS, HTML5, CSS3, Git",
       note='"JS" counts only in the Skills section'),
    # q08 Django + React in prose
    _c("G24", "q08", "Django", "work", "experience",
       "Built appointment APIs using the Django REST Framework and a PostgreSQL database.",
       "Full Stack Developer at Fictional Clinic Software"),
    _c("G25", "q08", "React", "work", "experience",
       "Developed the patient portal in React and packaged both apps with Docker.",
       "Full Stack Developer at Fictional Clinic Software"),
    _c("G26", "q08", "Python", "listed", "skills", "Python, JavaScript"),
    _c("G27", "q08", "SQL", "work", "experience",
       "Built appointment APIs using the Django REST Framework and a PostgreSQL database.",
       "Full Stack Developer at Fictional Clinic Software", setup="accept_inferred", source="PostgreSQL",
       note="accepted suggestion: the quote is PostgreSQL's line, and SQL is never called written in the resume"),
    # q09 accountant to analyst
    _c("G28", "q09", "Excel", "work", "experience", "Built monthly sales and expense reports in Excel with pivot tables.",
       "Accounts Executive at Fictional Traders", note="needs the exact-spelling lookup; the parser misses it"),
    _c("G29", "q09", "Power BI", "work", "experience", "Created a Power BI dashboard for branch revenue.",
       "Accounts Executive at Fictional Traders"),
    _c("G30", "q09", "Data Analysis", "mentioned", "summary",
       "Accounts executive moving into data analysis after a data analytics certificate."),
    _c("G31", "q09", "SQL", "listed", "skills", "Excel, SQL, Power BI, Data Analysis, Tally"),
    # q10 statistics graduate
    _c("G32", "q10", "Pandas", "work", "projects",
       "Analysed 30 years of rainfall data with Pandas and built Tableau dashboards.", "Rainfall Trends"),
    _c("G33", "q10", "scikit-learn", "work", "projects",
       "Course project: logistic regression with scikit-learn to predict customer churn.", "Churn Prediction"),
    _c("G34", "q10", "R", "listed", "skills", "Python, Pandas, NumPy, Matplotlib, Tableau, SQL, R, Data Analysis",
       note="one-letter name: never looked up in prose"),
    _c("G35", "q10", "Data Analysis", "listed", "skills",
       "Python, Pandas, NumPy, Matplotlib, Tableau, SQL, R, Data Analysis",
       note='"Analysed ... data" is not the skill name'),
    # q11 computer vision
    _c("G36", "q11", "Computer Vision", "work", "projects", "Image preprocessing with OpenCV and a Keras classifier.",
       "Traffic Sign Recognition", note="OpenCV is an alias; beats the summary line"),
    _c("G37", "q11", "TensorFlow", "work", "projects",
       "Trained a convolutional neural network in TensorFlow and Keras to classify leaf images.",
       "Crop Disease Detection"),
    _c("G38", "q11", "Deep Learning", "mentioned", "summary", "Graduate focused on deep learning for computer vision."),
    # q12 NLP
    _c("G39", "q12", "PyTorch", "work", "experience",
       "Fine-tuned transformer models for Hindi news classification in PyTorch.",
       "Research Intern at Fictional AI Research Lab"),
    _c("G40", "q12", "Natural Language Processing", "listed", "skills",
       "Python, PyTorch, Natural Language Processing, Machine Learning, scikit-learn, Pandas, NumPy, "
       "Hugging Face Transformers"),
    # q13 DevOps
    _c("G41", "q13", "AWS", "work", "experience", "Provisioned AWS resources with Terraform.",
       "DevOps Intern at Fictional SaaS Company", note="experience beats the certification line"),
    _c("G42", "q13", "CI/CD", "work", "experience",
       "Wrote Jenkins and GitHub Actions pipelines that build and deploy Docker images to Kubernetes.",
       "DevOps Intern at Fictional SaaS Company", setup="related", source="Jenkins",
       note="related match: the quote names Jenkins, not CI/CD"),
    _c("G43", "q13", "Bash", "listed", "skills",
       "AWS, Terraform, Kubernetes, Docker, Jenkins, GitHub Actions, Linux, Bash, Python, Git"),
    # q14 sysadmin
    _c("G44", "q14", "Linux", "work", "experience",
       "Administered Linux and Windows servers and user accounts in Active Directory.",
       "IT Support Engineer at Fictional Hospital Group"),
    _c("G45", "q14", "Computer Networks", "listed", "skills",
       "Linux, Computer Networks, Bash, Windows Server, Active Directory, Troubleshooting",
       note='"network outages" is not the skill name'),
    # q15 Android
    _c("G46", "q15", "Kotlin", "work", "projects", "Android app in Kotlin with Firebase sync and offline storage.",
       "Expense Tracker App", note="explanation-2 quotes the summary instead"),
    _c("G47", "q15", "Android", "work", "projects", "Android app in Kotlin with Firebase sync and offline storage.",
       "Expense Tracker App", note="needs the exact-spelling lookup; the parser misses it"),
    # q16 QA
    _c("G48", "q16", "Postman", "work", "experience", "Tested REST endpoints with Postman and logged defects in Jira.",
       "QA Engineer at Fictional Insurance Tech"),
    _c("G49", "q16", "Java", "work", "experience",
       "Wrote and executed test cases for policy workflows; automated regression suites with Selenium and Java.",
       "QA Engineer at Fictional Insurance Tech"),
    _c("G50", "q16", "Agile", "listed", "skills", "Selenium, Java, Manual Testing, Postman, SQL, Jira, Agile"),
    # q17 sparse
    _c("G51", "q17", "C", "listed", "skills", "Python, C, HTML"),
    # q18 padded skills
    _c("G52", "q18", "HTML", "listed", "skills",
       "Python, Java, JavaScript, React, Node.js, Django, Spring Boot, AWS, Docker, Kubernetes, Machine Learning, "
       "TensorFlow, Power BI, SQL, Excel, Linux, HTML, CSS, Git", note="padded list: said plainly, not dressed up"),
    _c("G53", "q18", "CSS", "work", "projects", "React and CSS todo list with local storage.", "Todo App"),
    _c("G54", "q18", "AWS", "listed", "skills",
       "Python, Java, JavaScript, React, Node.js, Django, Spring Boot, AWS, Docker, Kubernetes, Machine Learning, "
       "TensorFlow, Power BI, SQL, Excel, Linux, HTML, CSS, Git"),
]
