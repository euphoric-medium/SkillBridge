"""SAMPLE job listings for development and demos. NOT real vacancies.

Every company is fictional and labelled "(Sample)", every description starts
with a sample notice, and links point to example.com (a domain reserved for
examples). These rows are stored with is_sample = true and are hidden when
APP_ENV=production.
"""

NOTICE = "[Sample listing - not a real vacancy] "
URL = "https://example.com/skillbridge-sample-jobs/{}"


def _job(external_id, title, company, location, category, employment_type, experience_level,
         description, required, preferred, days_ago, remote=False):
    return {
        "external_id": external_id,
        "title": title,
        "company_name": f"{company} (Sample)",
        "description": NOTICE + description,
        "location": location,
        "is_remote": remote,
        "category": category,
        "employment_type": employment_type,
        "experience_level": experience_level,
        "application_url": URL.format(external_id),
        "skills": [{"name": s, "importance": "required"} for s in required]
                  + [{"name": s, "importance": "preferred"} for s in preferred],
        "posted_days_ago": days_ago,
    }


SAMPLE_JOBS = [
    _job("sample-001", "Python Developer", "Kaveri Software Labs", "Bengaluru, Karnataka",
         "backend_development", "full_time", "fresher",
         "Join our platform team to build and maintain Python services that power an online invoicing "
         "product used by small businesses. You will write REST APIs, add unit tests, fix bugs reported "
         "by customers and take part in code reviews. Mentoring is provided for the first three months.",
         ["Python", "REST APIs", "SQL", "Git"], ["FastAPI", "PostgreSQL", "Docker"], 2),
    _job("sample-002", "Python Developer Intern", "Nimbus Analytics", None,
         "software_development", "internship", "internship",
         "A six-month remote internship for students in their final year. You will automate data-cleaning "
         "scripts, write small internal tools in Python and document them. Open to candidates anywhere in "
         "India; a stipend is offered and a full-time offer is possible on completion.",
         ["Python", "Git"], ["Pandas", "Linux"], 5, remote=True),
    _job("sample-003", "Backend Developer (Node.js)", "Monsoon Commerce", "Pune, Maharashtra",
         "backend_development", "full_time", "entry_level",
         "Build the order and payments APIs for a growing e-commerce marketplace. You will design endpoints, "
         "write database queries, add monitoring and work with the frontend team on new features. Suitable "
         "for graduates with up to two years of experience, including internships.",
         ["Node.js", "Express.js", "JavaScript", "MongoDB"], ["TypeScript", "Redis", "Docker"], 1),
    _job("sample-004", "Backend Developer (Java, Spring Boot)", "Granite Payments", "Hyderabad, Telangana",
         "backend_development", "full_time", "fresher",
         "Work on the services that process UPI and card payments for merchants. You will implement features "
         "in Java with Spring Boot, write integration tests and learn how high-reliability systems are run. "
         "Strong fundamentals in data structures and object-oriented programming are expected.",
         ["Java", "Spring Boot", "SQL", "Object-Oriented Programming"], ["Hibernate", "Kafka", "Unit Testing"], 3),
    _job("sample-005", "Backend Engineering Intern", "Deccan Cloudworks", "Hyderabad, Telangana",
         "backend_development", "internship", "internship",
         "A three-month on-site internship in our API team. You will help migrate internal services to a "
         "new framework, write tests and improve documentation. Ideal for pre-final and final-year students "
         "who have built at least one backend project.",
         ["Python", "REST APIs"], ["Django", "PostgreSQL", "Git"], 9),
    _job("sample-006", "Frontend Developer (React)", "Coral Learning", "Bengaluru, Karnataka",
         "frontend_development", "full_time", "fresher",
         "Build accessible, responsive pages for an online learning platform used by school students. You "
         "will turn designs into React components, connect them to APIs and improve page performance. We "
         "value clean HTML and CSS and care about users on slow mobile networks.",
         ["React", "JavaScript", "HTML", "CSS"], ["TypeScript", "Redux", "Figma"], 4),
    _job("sample-007", "Frontend Developer Intern", "Saffron Retail Tech", None,
         "frontend_development", "internship", "internship",
         "A remote internship building internal dashboards for store managers. You will create forms, "
         "tables and charts, fix layout bugs across browsers and write simple tests. Open to students "
         "across India with a portfolio or GitHub profile.",
         ["HTML", "CSS", "JavaScript"], ["React", "Git"], 6, remote=True),
    _job("sample-008", "UI Developer (Angular)", "Sahyadri Fintech", "Mumbai, Maharashtra",
         "frontend_development", "full_time", "entry_level",
         "Develop screens for a personal-finance web application, from onboarding to investment reports. "
         "You will work in Angular with TypeScript, follow our design system and pair with backend "
         "developers on API contracts. Up to two years of experience is welcome.",
         ["Angular", "TypeScript", "HTML", "CSS"], ["REST APIs", "Unit Testing"], 12),
    _job("sample-009", "Full Stack Developer (MERN)", "Lotus Edtech", "Noida, Uttar Pradesh",
         "software_development", "full_time", "entry_level",
         "Own features end to end on our course-booking product: database schema, Node.js APIs and React "
         "screens. You will ship small improvements every week, monitor errors after release and talk "
         "directly with the product team about what users need.",
         ["MongoDB", "Express.js", "React", "Node.js"], ["AWS", "Docker", "TypeScript"], 2),
    _job("sample-010", "Full Stack Developer (Django, React)", "Banyan Health Tech", "Chennai, Tamil Nadu",
         "software_development", "full_time", "fresher",
         "Help build appointment and patient-record tools for small clinics. You will write Django APIs and "
         "React pages, handle forms and validation, and follow strict rules for handling health data. "
         "Fresh graduates with strong project work are encouraged to apply.",
         ["Python", "Django", "React", "PostgreSQL"], ["Docker", "REST APIs", "Git"], 7),
    _job("sample-011", "Java Developer", "Granite Payments", "Pune, Maharashtra",
         "software_development", "full_time", "fresher",
         "Join the merchant-settlement team to build batch jobs and reporting services in Java. You will "
         "write SQL queries, improve test coverage and learn production support practices. A structured "
         "training programme runs for the first six weeks.",
         ["Java", "SQL", "Data Structures and Algorithms"], ["Spring Boot", "Linux", "Git"], 10),
    _job("sample-012", "Graduate Trainee - Java (12-month contract)", "Arcadia Logistics Tech",
         "Chennai, Tamil Nadu", "software_development", "contract", "fresher",
         "A twelve-month graduate contract working on shipment-tracking software. You will rotate between "
         "the backend and testing teams, write Java code under supervision and attend weekly training "
         "sessions. Conversion to a permanent role is possible based on performance.",
         ["Java", "Object-Oriented Programming", "SQL"], ["Spring", "Unit Testing"], 15),
    _job("sample-013", "Data Analyst", "Saffron Retail Tech", "Gurugram, Haryana",
         "data_analytics_engineering", "full_time", "fresher",
         "Analyse sales and inventory data to help store teams make better stocking decisions. You will write "
         "SQL queries, build Power BI dashboards and present findings to business managers every week. "
         "Comfort with numbers and clear communication matter more than years of experience.",
         ["SQL", "Excel", "Power BI"], ["Python", "Pandas", "Data Analysis"], 3),
    _job("sample-014", "Data Analyst Intern", "Tidewater Data Co", None,
         "data_analytics_engineering", "internship", "internship",
         "A remote internship supporting our analytics team. You will clean datasets, prepare weekly "
         "reports and build simple charts for internal stakeholders. Open to students across India who "
         "have completed a statistics or data course.",
         ["Excel", "SQL"], ["Python", "Tableau"], 8, remote=True),
    _job("sample-015", "Junior Data Engineer", "Nimbus Analytics", "Bengaluru, Karnataka",
         "data_analytics_engineering", "full_time", "entry_level",
         "Build and maintain the pipelines that move data from our product databases into the analytics "
         "warehouse. You will write Python and SQL, schedule jobs, check data quality and fix failed runs. "
         "Up to two years of experience with data or backend work is ideal.",
         ["Python", "SQL", "PostgreSQL"], ["Apache Airflow", "Docker", "AWS"], 5),
    _job("sample-016", "Machine Learning Engineer", "Peepal AI Labs", "Bengaluru, Karnataka",
         "ai_ml", "full_time", "entry_level",
         "Train and deploy models that classify customer-support tickets for our clients. You will prepare "
         "datasets, run experiments, evaluate models honestly and package them as APIs. A degree project or "
         "internship in machine learning is expected.",
         ["Python", "Machine Learning", "scikit-learn", "Pandas"], ["PyTorch", "Docker", "FastAPI"], 1),
    _job("sample-017", "Machine Learning Intern (NLP)", "Peepal AI Labs", None,
         "ai_ml", "internship", "internship",
         "A remote research-oriented internship on text classification and search. You will reproduce "
         "baseline models, label small datasets and write up results clearly. Open to students across "
         "India with coursework in machine learning or natural language processing.",
         ["Python", "Machine Learning"], ["Natural Language Processing", "PyTorch", "NumPy"], 11, remote=True),
    _job("sample-018", "DevOps Engineer", "Deccan Cloudworks", "Hyderabad, Telangana",
         "cloud_devops", "full_time", "entry_level",
         "Keep our build and deployment pipelines fast and reliable. You will maintain CI/CD workflows, "
         "write infrastructure scripts, manage Docker images and respond to alerts with the on-call team. "
         "Suitable for engineers with up to two years of Linux and scripting experience.",
         ["Linux", "Docker", "CI/CD", "Git"], ["Kubernetes", "AWS", "Terraform", "Bash"], 6),
    _job("sample-019", "Cloud Support Associate (AWS)", "Velocity Mobility", "Kochi, Kerala",
         "cloud_devops", "full_time", "fresher",
         "Support the teams that run our ride-booking services on AWS. You will monitor systems, follow "
         "runbooks during incidents, help developers with access and costs, and learn infrastructure "
         "automation. An AWS foundational certification is a plus.",
         ["AWS", "Linux"], ["Bash", "Docker", "Python"], 13),
    _job("sample-020", "Junior Security Analyst (Part-time)", "Banyan Health Tech", "Gurugram, Haryana",
         "cybersecurity", "part_time", "entry_level",
         "A part-time role (20 hours a week) in our security operations team. You will review security "
         "alerts, check systems against our hardening checklist and help write incident reports. Suitable "
         "for recent graduates studying for a security certification.",
         ["Linux", "Computer Networks"], ["Python", "Bash"], 4),
]
