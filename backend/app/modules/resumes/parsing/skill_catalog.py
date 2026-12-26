"""A small technical-skill taxonomy for entry-level Indian tech resumes.

canonical name -> aliases (how people write it). Matching ignores letter case,
except for skills marked AMBIGUOUS, which are ordinary words too ("Go", "R",
"C", "Swift"...): those are matched only with exact capitalisation and only in
the Skills section, so "I want to go" never counts as the Go language.

The PRD's taxonomy source is still open (OD-10); this list is a starting point.
"""

SKILLS: dict[str, list[str]] = {
    # Programming languages
    "Python": ["python", "python3", "python 3"],
    "Java": ["java", "core java"],
    "JavaScript": ["javascript", "java script", "js", "es6"],
    "TypeScript": ["typescript", "ts"],
    "C": ["c"],
    "C++": ["c++", "cpp"],
    "C#": ["c#", "c sharp", "csharp"],
    "Go": ["go", "golang"],
    "Rust": ["rust"],
    "Kotlin": ["kotlin"],
    "Swift": ["swift"],
    "PHP": ["php"],
    "Ruby": ["ruby"],
    "R": ["r"],
    "Dart": ["dart"],
    "Scala": ["scala"],
    "MATLAB": ["matlab"],
    "SQL": ["sql"],
    "Bash": ["bash", "shell scripting", "shell script"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    # Frontend
    "React": ["react", "reactjs", "react.js", "react js"],
    "Next.js": ["next.js", "nextjs", "next js"],
    "Angular": ["angular", "angularjs", "angular.js"],
    "Vue.js": ["vue", "vue.js", "vuejs"],
    "Redux": ["redux"],
    "Tailwind CSS": ["tailwind", "tailwind css", "tailwindcss"],
    "Bootstrap": ["bootstrap"],
    "jQuery": ["jquery"],
    "Vite": ["vite"],
    # Backend
    "Node.js": ["node", "node.js", "nodejs", "node js"],
    "Express.js": ["express", "express.js", "expressjs"],
    "Django": ["django"],
    "Flask": ["flask"],
    "FastAPI": ["fastapi", "fast api"],
    "Spring Boot": ["spring boot", "springboot"],
    "Spring": ["spring", "spring framework", "spring mvc"],
    "Hibernate": ["hibernate"],
    ".NET": [".net", "dotnet", "asp.net", ".net core"],
    "Laravel": ["laravel"],
    "Ruby on Rails": ["ruby on rails", "rails", "ror"],
    "REST APIs": ["rest", "rest api", "rest apis", "restful", "restful api", "restful apis"],
    "GraphQL": ["graphql"],
    # Mobile
    "Android": ["android", "android development"],
    "Flutter": ["flutter"],
    "React Native": ["react native"],
    # Databases
    "PostgreSQL": ["postgresql", "postgres", "psql"],
    "MySQL": ["mysql"],
    "SQLite": ["sqlite"],
    "MongoDB": ["mongodb", "mongo db", "mongo"],
    "Redis": ["redis"],
    "Oracle Database": ["oracle", "oracle db", "oracle database", "pl/sql"],
    "Firebase": ["firebase"],
    # Data / ML
    "Machine Learning": ["machine learning", "ml"],
    "Deep Learning": ["deep learning", "dl"],
    "Natural Language Processing": ["natural language processing", "nlp"],
    "Computer Vision": ["computer vision", "opencv"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "TensorFlow": ["tensorflow", "tensor flow"],
    "PyTorch": ["pytorch", "torch"],
    "Keras": ["keras"],
    "Matplotlib": ["matplotlib"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Excel": ["excel", "ms excel", "microsoft excel"],
    "Data Analysis": ["data analysis", "data analytics"],
    "Data Structures and Algorithms": [
        "data structures and algorithms", "data structures & algorithms", "dsa",
        "data structures",
    ],
    # Cloud / DevOps
    "AWS": ["aws", "amazon web services"],
    "Microsoft Azure": ["azure", "microsoft azure"],
    "Google Cloud": ["gcp", "google cloud", "google cloud platform"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Linux": ["linux", "ubuntu"],
    "CI/CD": ["ci/cd", "ci cd", "continuous integration"],
    "GitHub Actions": ["github actions"],
    "Jenkins": ["jenkins"],
    "Terraform": ["terraform"],
    "Nginx": ["nginx"],
    # Tools / practices
    "Git": ["git"],
    "GitHub": ["github"],
    "Postman": ["postman"],
    "Jira": ["jira"],
    "Figma": ["figma"],
    "Agile": ["agile", "scrum"],
    "Unit Testing": ["unit testing", "pytest", "junit", "jest"],
    "Object-Oriented Programming": ["object oriented programming", "object-oriented programming", "oop", "oops"],
    "DBMS": ["dbms", "database management systems"],
    "Operating Systems": ["operating systems"],
    "Computer Networks": ["computer networks", "computer networking"],
}

# Ordinary English words or single letters: exact case, Skills section only.
AMBIGUOUS = {"C", "Go", "R", "Swift", "Rust", "Dart", "Ruby", "Spring", "Express.js",
             "Android", "Agile", "Excel", "Oracle Database", "Machine Learning",
             "Deep Learning", "TypeScript", "JavaScript", "Node.js", "Git", "Bash",
             "PyTorch", "Linux"}
# Aliases within AMBIGUOUS skills that are safe anywhere (unambiguous spellings).
SAFE_ALIASES = {"golang", "javascript", "java script", "typescript", "node.js", "nodejs",
                "machine learning", "deep learning", "pytorch", "ms excel", "microsoft excel",
                "spring framework", "spring mvc", "express.js", "expressjs", "oracle db",
                "oracle database", "pl/sql", "android development", "shell scripting",
                "shell script", "linux", "ubuntu", "git", "bash"}
# Capitalisation required for ambiguous aliases (how they appear in skill lists).
CASED_ALIASES = {"c": "C", "go": "Go", "r": "R", "swift": "Swift", "rust": "Rust",
                 "dart": "Dart", "ruby": "Ruby", "spring": "Spring", "express": "Express",
                 "android": "Android", "agile": "Agile", "scrum": "Scrum", "excel": "Excel",
                 "oracle": "Oracle", "ml": "ML", "dl": "DL", "ts": "TS", "js": "JS",
                 "es6": "ES6", "node": "Node", "node js": "Node JS", "torch": "Torch"}

# Inference rules: if any of the listed explicit skills is present and the
# target skill is NOT written in the resume, suggest the target as inferred.
INFERENCE_RULES: list[tuple[str, set[str], str]] = [
    ("Python", {"Django", "Flask", "FastAPI", "Pandas", "NumPy", "scikit-learn",
                "TensorFlow", "PyTorch", "Keras", "Matplotlib"},
     "These libraries and frameworks are used with Python."),
    ("JavaScript", {"React", "Angular", "Vue.js", "Node.js", "Express.js", "Next.js",
                    "jQuery", "Redux", "React Native"},
     "These frameworks are built on JavaScript."),
    ("React", {"Next.js", "Redux", "React Native"}, "These are part of the React ecosystem."),
    ("Node.js", {"Express.js"}, "Express runs on Node.js."),
    ("Java", {"Spring Boot", "Spring", "Hibernate"}, "These frameworks are used with Java."),
    ("C#", {".NET"}, ".NET applications are commonly written in C#."),
    ("PHP", {"Laravel"}, "Laravel is a PHP framework."),
    ("Ruby", {"Ruby on Rails"}, "Rails is a Ruby framework."),
    ("Dart", {"Flutter"}, "Flutter apps are written in Dart."),
    ("SQL", {"PostgreSQL", "MySQL", "SQLite", "Oracle Database"},
     "These relational databases are queried with SQL."),
    ("Git", {"GitHub", "GitHub Actions"}, "GitHub is built around Git."),
    ("Machine Learning", {"scikit-learn", "TensorFlow", "PyTorch", "Keras", "Deep Learning"},
     "These tools and topics are used for machine learning."),
    ("HTML", {"React", "Angular", "Vue.js", "Bootstrap", "Tailwind CSS"},
     "Web frontend frameworks are used to build HTML pages."),
    ("CSS", {"Bootstrap", "Tailwind CSS"}, "These are CSS frameworks."),
    ("Docker", {"Kubernetes"}, "Kubernetes runs containers such as Docker images."),
]

# Related skills for MATCHING (not parsing): a job skill on the right is partly
# covered when the candidate has the skill on the left. One direction only, from
# a specific skill to the general one it shows: PostgreSQL shows SQL, but SQL
# does not show PostgreSQL. Keep this list short and uncontroversial: each entry
# must be something you can't do without also doing the other (no "same
# ecosystem" guesses). Canonical names only; tests check every name and that
# there are no duplicates, self-relations or two-way pairs.
RELATED_SKILLS: dict[str, tuple[str, ...]] = {
    # job skill: candidate skills that count towards it
    "SQL": ("PostgreSQL", "MySQL"),
    "Spring": ("Spring Boot",),
    "CI/CD": ("Jenkins", "GitHub Actions"),
    "Machine Learning": ("Deep Learning", "TensorFlow", "Keras"),
    "JavaScript": ("TypeScript",),
}


# ---------- shared name normalisation (resumes, profiles and jobs) ----------

_CANONICAL = {
    alias.lower(): canonical for canonical, aliases in SKILLS.items() for alias in [canonical, *aliases]
}


def canonical_skill(name: str) -> str:
    """"reactjs" -> "React", "k8s" -> "Kubernetes"; unknown names are kept as typed (tidied)."""
    tidy = " ".join(name.split())
    return _CANONICAL.get(tidy.lower(), tidy)


def skill_key(name: str) -> str:
    """Comparison key for a skill: canonical name, lower-cased ("React" -> "react")."""
    return canonical_skill(name).lower()


_RELATED_BY_KEY = {skill_key(target): tuple(skill_key(s) for s in sources)
                   for target, sources in RELATED_SKILLS.items()}


def related_source_keys(job_skill: str) -> tuple[str, ...]:
    """Keys of candidate skills that count towards this job skill ("sql" -> ("postgresql", "mysql")).

    Empty for skills without relations. In RELATED_SKILLS order, which matching
    uses to choose between several sources.
    """
    return _RELATED_BY_KEY.get(skill_key(job_skill), ())
