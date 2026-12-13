import json
import re
from pathlib import Path

EMPTY_SKILL_VALUES = {"", "na", "n/a", "n.a.", "none", "nil", "-", "--", "not applicable"}

NORMALIZATION_MAP = {
    # React & Modern Frontend
    "react": "React",
    "react.js": "React",
    "react js": "React",
    "reactjs": "React",
    "react native": "React Native",
    "redux": "Redux",
    "redux toolkit": "Redux Toolkit",
    "zustand": "Zustand",
    "mobx": "MobX",
    "rxjs": "RxJS",
    "next": "Next.js",
    "next.js": "Next.js",
    "nextjs": "Next.js",
    "next js": "Next.js",
    "storybook": "Storybook",
    "vite": "Vite",
    "vite.js": "Vite",
    "webpack": "Webpack",
    "babel": "Babel",

    # JavaScript / TypeScript / Web Standard
    "javascript": "JavaScript",
    "js": "JavaScript",
    "ecmascript": "JavaScript",
    "es6": "JavaScript",
    "es6+": "JavaScript",
    "typescript": "TypeScript",
    "ts": "TypeScript",
    "html": "HTML",
    "html5": "HTML",
    "css": "CSS",
    "css3": "CSS",
    "scss": "SCSS",
    "sass": "Sass",
    "less": "Less",
    "tailwind": "Tailwind CSS",
    "tailwind css": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "bootstrap": "Bootstrap",
    "material ui": "Material UI",
    "mui": "Material UI",
    "chakra ui": "Chakra UI",
    "shadcn": "Shadcn UI",
    "shadcn ui": "Shadcn UI",
    "vue": "Vue.js",
    "vue.js": "Vue.js",
    "vuejs": "Vue.js",
    "vue 3": "Vue.js",
    "angular": "Angular",
    "angularjs": "Angular",
    "angular 2+": "Angular",
    "svelte": "Svelte",
    "sveltekit": "SvelteKit",
    "jquery": "jQuery",
    "frontend development": "Frontend Development",
    "front-end development": "Frontend Development",
    "front end development": "Frontend Development",
    "backend development": "Backend Development",
    "back-end development": "Backend Development",
    "back end development": "Backend Development",
    "full stack development": "Full-Stack Development",
    "fullstack development": "Full-Stack Development",
    "full-stack development": "Full-Stack Development",
    "web development": "Web Development",
    "responsive design": "Responsive Web Design",
    "responsive web design": "Responsive Web Design",
    "dom manipulation": "DOM Manipulation",

    # Node / Backend Languages & Frameworks
    "node": "Node.js",
    "node.js": "Node.js",
    "nodejs": "Node.js",
    "node js": "Node.js",
    "express": "Express.js",
    "express.js": "Express.js",
    "expressjs": "Express.js",
    "nestjs": "NestJS",
    "nest.js": "NestJS",
    "koa": "Koa.js",
    "fastify": "Fastify",
    "python": "Python",
    "python3": "Python",
    "django": "Django",
    "django rest framework": "Django REST Framework",
    "drf": "Django REST Framework",
    "flask": "Flask",
    "fastapi": "FastAPI",
    "java": "Java",
    "java 8": "Java",
    "java 11": "Java",
    "java 17": "Java",
    "java 21": "Java",
    "spring": "Spring Boot",
    "spring boot": "Spring Boot",
    "springboot": "Spring Boot",
    "spring mvc": "Spring MVC",
    "hibernate": "Hibernate",
    "c++": "C++",
    "cpp": "C++",
    "c#": "C#",
    "csharp": "C#",
    ".net": ".NET",
    ".net core": ".NET Core",
    "dotnet": ".NET",
    "asp.net": "ASP.NET",
    "asp.net core": "ASP.NET Core",
    "golang": "Go",
    "go": "Go",
    "rust": "Rust",
    "php": "PHP",
    "laravel": "Laravel",
    "symfony": "Symfony",
    "ruby": "Ruby",
    "rails": "Ruby on Rails",
    "ruby on rails": "Ruby on Rails",
    "kotlin": "Kotlin",
    "swift": "Swift",
    "scala": "Scala",
    "r": "R",
    "dart": "Dart",
    "flutter": "Flutter",
    "perl": "Perl",
    "bash": "Bash",
    "shell scripting": "Shell Scripting",

    # APIs, Protocols & Architectures
    "rest": "RESTful APIs",
    "rest api": "RESTful APIs",
    "rest apis": "RESTful APIs",
    "restful": "RESTful APIs",
    "restful api": "RESTful APIs",
    "restful apis": "RESTful APIs",
    "rest-api": "RESTful APIs",
    "rest-apis": "RESTful APIs",
    "graphql": "GraphQL",
    "grpc": "gRPC",
    "websockets": "WebSockets",
    "websocket": "WebSockets",
    "socket.io": "Socket.io",
    "microservices": "Microservices",
    "microservice architecture": "Microservices",
    "system design": "System Design",
    "distributed systems": "Distributed Systems",
    "headless cms": "Headless CMS",
    "headless": "Headless CMS",
    "api integration": "API Integration",
    "api integrations": "API Integration",
    "event-driven architecture": "Event-Driven Architecture",
    "oauth": "OAuth 2.0",
    "oauth2": "OAuth 2.0",
    "oauth 2.0": "OAuth 2.0",
    "jwt": "JWT",

    # Databases & Caching
    "sql": "SQL",
    "mysql": "MySQL",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mongodb": "MongoDB",
    "mongo": "MongoDB",
    "mongo db": "MongoDB",
    "redis": "Redis",
    "sqlite": "SQLite",
    "oracle": "Oracle DB",
    "oracle db": "Oracle DB",
    "cassandra": "Cassandra",
    "dynamodb": "DynamoDB",
    "elasticsearch": "Elasticsearch",
    "mariadb": "MariaDB",
    "couchdb": "CouchDB",
    "neo4j": "Neo4j",
    "supabase": "Supabase",
    "firebase": "Firebase",
    "firestore": "Firestore",
    "prisma": "Prisma ORM",
    "typeorm": "TypeORM",
    "mongoose": "Mongoose",
    "sqlalchemy": "SQLAlchemy",
    "nosql": "NoSQL",

    # Cloud, DevOps & Infrastructure
    "aws": "AWS",
    "amazon web services": "AWS",
    "aws lambda": "AWS Lambda",
    "ec2": "AWS EC2",
    "s3": "AWS S3",
    "ecs": "AWS ECS",
    "eks": "AWS EKS",
    "azure": "Azure",
    "gcp": "Google Cloud Platform",
    "google cloud": "Google Cloud Platform",
    "google cloud platform": "Google Cloud Platform",
    "docker": "Docker",
    "docker compose": "Docker Compose",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "ci/cd": "CI/CD",
    "cicd": "CI/CD",
    "ci / cd": "CI/CD",
    "jenkins": "Jenkins",
    "github actions": "GitHub Actions",
    "gitlab ci": "GitLab CI",
    "circleci": "CircleCI",
    "terraform": "Terraform",
    "ansible": "Ansible",
    "linux": "Linux",
    "unix": "Unix",
    "nginx": "Nginx",
    "apache": "Apache",
    "serverless": "Serverless",
    "git": "Git",
    "github": "GitHub",
    "gitlab": "GitLab",
    "bitbucket": "Bitbucket",

    # Testing & QA
    "unit testing": "Unit Testing",
    "unit test": "Unit Testing",
    "unit tests": "Unit Testing",
    "integration testing": "Integration Testing",
    "e2e testing": "E2E Testing",
    "end-to-end testing": "E2E Testing",
    "jest": "Jest",
    "cypress": "Cypress",
    "playwright": "Playwright",
    "selenium": "Selenium",
    "puppeteer": "Puppeteer",
    "mocha": "Mocha",
    "chai": "Chai",
    "pytest": "PyTest",
    "junit": "JUnit",
    "tdd": "Test-Driven Development",
    "test-driven development": "Test-Driven Development",
    "bdd": "Behavior-Driven Development",

    # Tools, Package Managers & Data
    "npm": "NPM",
    "yarn": "Yarn",
    "pnpm": "PNPM",
    "postman": "Postman",
    "swagger": "Swagger",
    "openapi": "OpenAPI",
    "figma": "Figma",
    "jira": "Jira",
    "confluence": "Confluence",
    "kafka": "Apache Kafka",
    "apache kafka": "Apache Kafka",
    "rabbitmq": "RabbitMQ",
    "celery": "Celery",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "scikit-learn": "Scikit-Learn",
    "tensorflow": "TensorFlow",
    "pytorch": "PyTorch",
    "keras": "Keras",
    "spark": "Apache Spark",
    "apache spark": "Apache Spark",
    "hadoop": "Hadoop",
    "airflow": "Apache Airflow",
    "etl": "ETL",
    "snowflake": "Snowflake",
    "databricks": "Databricks",
    "tableau": "Tableau",
    "power bi": "Power BI",

    # Principles, Methodologies & Soft Skills
    "oop": "Object-Oriented Programming (OOP)",
    "object-oriented programming": "Object-Oriented Programming (OOP)",
    "dsa": "Data Structures & Algorithms",
    "data structures": "Data Structures & Algorithms",
    "algorithms": "Data Structures & Algorithms",
    "data structures and algorithms": "Data Structures & Algorithms",
    "clean architecture": "Clean Architecture",
    "solid principles": "SOLID Principles",
    "design patterns": "Design Patterns",
    "agile": "Agile Methodologies",
    "agile methodologies": "Agile Methodologies",
    "agile methodology": "Agile Methodologies",
    "scrum": "Scrum",
    "kanban": "Kanban",
    "problem solving": "Problem Solving",
    "problem-solving": "Problem Solving",
    "communication": "Communication",
    "communication skills": "Communication",
    "teamwork": "Teamwork",
    "collaboration": "Teamwork",
    "leadership": "Leadership",
    "code review": "Code Reviews",
    "code reviews": "Code Reviews",
    "ui/ux": "UI/UX Design",
    "ux": "UI/UX Design",
    "ui design": "UI/UX Design",
}

NON_SKILL_WORDS = {
    "india", "kerala", "kochi", "bhopal", "bengaluru", "bangalore", "hyderabad",
    "pune", "chennai", "mumbai", "delhi", "noida", "gurgaon", "gurugram", "indore",
    "calicut", "trivandrum", "united states", "usa", "uk", "london", "canada", "australia",
    "off", "in india", "off in india", "chart", "a points", "00:00", "2026", "interactive chart",
    "end of interactive chart", "applicant", "applicants", "applicant education level",
    "applicant seniority level", "education", "education level", "seniority", "seniority level",
    "job summary", "summary", "roles", "role", "job", "career", "work", "experience",
    "years", "year", "month", "months", "salary", "compensation", "benefits", "perks",
    "qualifications", "qualification", "requirements", "requirement", "responsibilities",
    "responsibility", "overview", "description", "opportunity", "easy apply", "apply",
    "save", "follow", "message", "promoted", "actively hiring", "actively reviewing",
    "show more", "see more", "show match details", "set alert", "similar jobs", "hiring insights",
    "employee growth", "askeva", "chartchart", "points", "clean", "fast", "scalable",
    "reusable", "maintainable", "high-quality", "established", "develop", "deliver",
    "support", "collaborate", "following", "translate", "write", "participate", "apply",
    "testing", "tooling", "development", "scalability", "responsiveness", "quality practices",
    "ci integration", "wireframes", "user workflows", "coding standards", "support the design",
    "deliver clean", "you will build fast", "user-focused web applications", "product teams",
    "optimization of headless", "api-first e-commerce platforms", "following established",
    "coding standards with comm", "user workflows into high-quality", "maintainable code",
    "quality practices (linting", "apply them in delivery", "experience: 2", "off",
    "experience: storybook (next.js", "experience: storybook", "storybook (next.js",
    "clean code", "code", "clean", "standards", "responsiveness", "scalability",
    "none detected on this page", "null", "undefined", "none", "na", "n/a",
}

VERB_ACTION_RE = re.compile(
    r"^(?:build|deliver|support|collaborate|write|participate|apply|following|translate|"
    r"develop|ensure|maintain|manage|work|lead|create|design|review|test|deploy|optimize|"
    r"scale|implement|conduct|assist|help|troubleshoot|debug|scale|following established|"
    r"apply them in delivery|participate in code reviews|write clean|support the design|"
    r"translate ui|translate wireframes|deliver clean|following|established|apply|translate|"
    r"you will|we are|we will)\b",
    re.I
)

METADATA_JUNK_RE = re.compile(
    r"(?i)\b(chart|points|00:00|\d{2,}:\d{2,}|interactive|applicant|seniority|education|level|"
    r"kochi|kerala|india|bangalore|hyderabad|pune|mumbai|delhi|on-site|hybrid|remote|"
    r"job summary|roles?|responsibilit\w*|qualifications?|requirements?|overview|summary|"
    r"experience:\s*\d|off\b|in india|end of|interactive chart)\b"
)

BOILERPLATE_PATTERNS = [
    re.compile(r"(?i)\b(?:\d+\s+(?:minute|hour|day|week|month)s?\s+ago|\d+\s+applicants|Promoted by hirer|Company review time is typically [^.\n]+|Your profile and resume match some required qualifications\s*Show match details|Show match details|Easy Apply|Over \d+ applicants|Actively reviewing)\b"),
    re.compile(r"(?i)(?:Set alert for similar jobs|Set alert|similar jobs|Unlock hiring insights(?: on [A-Za-z0-9]+)?|hiring insights|\d+%\s*employee growth|employee growth|ChartChart with \d+ dat|Chart with \d+ dat|ChartChart|AskEVA)"),
    re.compile(r"(?i)\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+month\b"),
    re.compile(r"(?i)^.*?\b\d+\s+applicants.*$", re.M),
]

EXPERIENCE_LINE = re.compile(
    r"(?i)\bminimum\s+(\d+(?:\.\d+)?)\s*year\(s\)?\s+of\s+experience|"
    r"\b(\d+(?:\.\d+)?)\+?\s*years?\s+of\s+(?:proven\s+)?experience|"
    r"\bminimum\s+of\s+(\d+(?:\.\d+)?)\s+years?"
)
EDUCATION_LINE = re.compile(
    r"(?im)educational\s+qualification\s*[:\-]\s*(.+)$|"
    r"(\d+)\s+years?\s+(?:of\s+)?full\s+time\s+education"
)
EMPLOYMENT_LINE = re.compile(r"(?i)\b(full[- ]time|part[- ]time|contract|internship|temporary)\b")

_SKILLS_CACHE = None


def normalize_skill(name: str) -> str:
    cleaned = re.sub(r"[()\[\]]", "", name or "").strip()
    low = cleaned.lower()
    if low in NORMALIZATION_MAP:
        return NORMALIZATION_MAP[low]
    no_dots = low.replace(".", "")
    if no_dots in NORMALIZATION_MAP:
        return NORMALIZATION_MAP[no_dots]
    return cleaned


def clean_jd_boilerplate(text: str) -> str:
    if not text:
        return ""
    cleaned = text
    for pat in BOILERPLATE_PATTERNS:
        cleaned = pat.sub(" ", cleaned)
    cleaned = re.sub(
        r"(?i)(?:Promoted by hirer|Company review time is typically [^.\n]+|Your profile and resume match some required qualifications\s*Show match details|Show match details|Set alert for similar jobs|Set alert|Unlock hiring insights[^.\n]*|\d+%\s*employee growth|employee growth|ChartChart with \d+ dat|Chart with \d+ dat|ChartChart|AskEVA)",
        " ",
        cleaned
    )
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
    return "\n".join(lines)


_SKILLS_CACHE = None
_VALID_SKILL_TERMS = None
_NORMALIZED_VALUES_SET = {k.lower() for k in NORMALIZATION_MAP.values()}


def _load_skills_config():
    global _SKILLS_CACHE, _VALID_SKILL_TERMS
    if _SKILLS_CACHE is not None:
        return _SKILLS_CACHE

    config_path = Path(__file__).resolve().parent.parent / "data" / "skills.json"
    data = {"skills": []}
    if config_path.exists():
        try:
            with open(config_path, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass

    GENERIC_ALIAS_BLOCKLIST = {
        "agile", "scrum", "testing", "performance", "optimization", "speed",
        "js", "ts", "css", "ui", "ux", "ai", "ml", "ci", "cd", "rest", "spring",
        "go", "r", "c", "core", "web", "app", "cloud", "security", "design",
        "development", "management", "analysis", "support", "communication",
        "off", "roles", "summary", "point", "chart", "lead", "apply", "clean code",
        "quality", "practices", "standards", "tools", "tooling", "delivery", "fast",
        "scalable", "scalability", "reusable", "maintainable", "documentation",
        "experience", "code", "clean"
    }

    entries = []
    # Add mapped items from NORMALIZATION_MAP
    for raw_k, canon in NORMALIZATION_MAP.items():
        entries.append({
            "canonical": canon,
            "terms": [raw_k.lower(), canon.lower()]
        })

    for item in data.get("skills", []):
        canonical = item["name"]
        names = [canonical] + [
            a for a in item.get("aliases", [])
            if a.lower() not in GENERIC_ALIAS_BLOCKLIST and len(a.strip()) >= 2
        ]
        terms = sorted({n.lower() for n in names if n}, key=len, reverse=True)
        entries.append({"canonical": canonical, "terms": terms or [canonical.lower()]})

    by_canonical = {}
    for e in entries:
        c = e["canonical"]
        if c not in by_canonical:
            by_canonical[c] = set()
        by_canonical[c].update(e["terms"])

    final_entries = []
    valid_terms = set()
    for c, terms in by_canonical.items():
        term_list = sorted(list(terms), key=len, reverse=True)
        valid_terms.add(c.lower())
        compiled_patterns = []
        for t in term_list:
            t_clean = t.strip()
            if not t_clean:
                continue
            valid_terms.add(t_clean.lower())
            escaped = re.escape(t_clean).replace(r"\ ", r"\s+")
            pattern = r"(?:^|(?<=[\s,;:()/\\\[\]\-•*►▸\t\"']))" + escaped + r"(?=$|[\s,;:()/\\\[\]\-•*►▸\t\"'.!?])"
            compiled_patterns.append((t_clean, re.compile(pattern, re.I)))

        final_entries.append({
            "canonical": c,
            "terms": term_list,
            "patterns": compiled_patterns,
        })

    final_entries.sort(key=lambda e: max((len(t) for t in e["terms"]), default=0), reverse=True)
    _SKILLS_CACHE = final_entries
    _VALID_SKILL_TERMS = valid_terms
    return final_entries


def is_valid_skill(name: str) -> bool:
    """Strictly validates if a phrase is a legitimate skill, rejecting prose, sentences, locations, and chart noise."""
    if not name or not isinstance(name, str):
        return False
    cleaned = re.sub(r"^[ \t\-•*►▸\d.)]+|[()\[\]]", "", name).strip(" \t:;,.()")
    if len(cleaned) < 2 or len(cleaned) > 35:
        return False
    words = cleaned.split()
    if len(words) > 4:
        return False
    low = cleaned.lower()

    if low in NON_SKILL_WORDS:
        return False
    if VERB_ACTION_RE.search(low):
        return False
    if METADATA_JUNK_RE.search(low):
        return False
    if re.search(r"[\n\r;]|(?:\d{2,}:\d{2,})|00:00|\b(?:years?|degree|bachelor|master|apply now)\b", low):
        return False

    norm = normalize_skill(cleaned)
    if norm.lower() in _NORMALIZED_VALUES_SET:
        return True

    _load_skills_config()
    return low in _VALID_SKILL_TERMS


def _extract_experience(jd_text: str) -> dict:
    years = None
    skill_focus = None
    edu = None
    for match in EXPERIENCE_LINE.finditer(jd_text or ""):
        years = next((g for g in match.groups() if g), years)
    edu_match = EDUCATION_LINE.search(jd_text or "")
    if edu_match:
        edu = re.sub(r"\s+", " ", next((g for g in edu_match.groups() if g), "") or edu_match.group(0)).strip()
    focus = re.search(r"(?i)experience in ([A-Za-z0-9 .+\-]+?)(?:\.|$)", jd_text or "")
    if focus:
        skill_focus = re.sub(r"\s+", " ", focus.group(1)).strip()

    level = None
    if re.search(r"\bsenior|sr\b|lead|principal|l5|l6", jd_text or "", re.I):
        level = "Senior"
    elif re.search(r"\bintern|junior|jr|fresh|entry|l3", jd_text or "", re.I):
        level = "Entry Level"
    elif re.search(r"\bmid[- ]level|mid\b", jd_text or "", re.I):
        level = "Mid-Level"

    relocation = "Yes" if re.search(r"relocat|relocation", jd_text or "", re.I) else None
    emp_match = EMPLOYMENT_LINE.search(jd_text or "")
    employment_type = emp_match.group(1) if emp_match else None

    return {
        "minimum_years": float(years) if years and "." in years else (int(years) if years else None),
        "focus_skill": skill_focus,
        "education": edu,
        "employment_type": employment_type,
        "level": level,
        "relocation": relocation,
    }


def _find_term_in_text(term: str, text_lower: str) -> bool:
    """Exact word-boundary search that handles symbols like C++, C#, .NET, CI/CD, React.js, Next.js."""
    if not term or len(term.strip()) == 0:
        return False
    if term.lower() not in text_lower:
        return False
    escaped = re.escape(term.strip()).replace(r"\ ", r"\s+")
    # Check delimiters before and after term
    pattern = r"(?:^|(?<=[\s,;:()/\\\[\]\-•*►▸\t\"']))" + escaped + r"(?=$|[\s,;:()/\\\[\]\-•*►▸\t\"'.!?])"
    return bool(re.search(pattern, text_lower, re.I))


def _find_skills_in_text(text: str, skills_config: list = None) -> list:
    """Find all matching canonical skills in text."""
    if not text:
        return []
    if skills_config is None:
        skills_config = _load_skills_config()
    text_lower = text.lower()
    found = []
    seen = set()
    for entry in skills_config:
        canonical = entry["canonical"]
        if canonical.lower() in seen:
            continue
        patterns = entry.get("patterns")
        if patterns:
            matched = False
            for term, pat in patterns:
                if term in text_lower and pat.search(text_lower):
                    matched = True
                    break
            if matched:
                found.append(canonical)
                seen.add(canonical.lower())
        else:
            for term in entry["terms"]:
                if len(term.strip()) == 0:
                    continue
                if _find_term_in_text(term, text_lower):
                    found.append(canonical)
                    seen.add(canonical.lower())
                    break
    return found


REQ_INDICATORS = re.compile(
    r"(?i)\b(must[- ]have|must possess|should have|should possess|required|mandatory|"
    r"minimum qualifications?|basic qualifications?|key skills?|experience with|proficien\w*|"
    r"strong knowledge of|in-depth knowledge|hands-on experience in|expertise in)\b"
)
PREF_INDICATORS = re.compile(
    r"(?i)\b(nice[- ]to[- ]have|good[- ]to[- ]have|preferred|optional|bonus|plus point|"
    r"a plus|advantage|exposure to|familiarity with|interest in|would be beneficial)\b"
)
_SECTION_STOP = re.compile(
    r"(?i)^(about (?:the )?(?:company|role|us|this job)|benefits|what we offer|equal opportunity|"
    r"how to apply|additional information|perks|compensation)\b"
)


def parse_jd(jd_text: str, page_skills: list | None = None) -> dict:
    """Extract strictly genuine technical and professional skills from the JD text and DOM chips."""
    raw_text = jd_text or ""
    text = clean_jd_boilerplate(raw_text)
    skills_config = _load_skills_config()

    raw_sentences = re.split(r"\n+|(?<=[a-zA-Z0-9])\.\s+(?=[A-Z0-9\n\-\*•])|[;!]\s*", text)
    sentences = [s.strip() for s in raw_sentences if s and len(s.strip()) > 3]

    mandatory_skills = []
    nice_to_have_skills = []
    seen_skills = {}

    def add_skill(canonical_name: str, priority: str, evidence: str):
        norm = normalize_skill(canonical_name)
        if not is_valid_skill(norm):
            return
        key = norm.lower()
        clean_ev = re.sub(r"\s+", " ", clean_jd_boilerplate(evidence)).strip()
        if len(clean_ev) > 160:
            clean_ev = clean_ev[:160] + "..."

        skill_obj = {
            "name": norm,
            "original_phrase": norm,
            "priority": priority,
            "evidence_text": clean_ev or norm,
            "duration": None,
            "confidence": "high",
        }

        if key in seen_skills:
            if priority == "required" and seen_skills[key].get("priority") != "required":
                seen_skills[key]["priority"] = "required"
            return

        seen_skills[key] = skill_obj
        if priority == "required":
            mandatory_skills.append(skill_obj)
        else:
            nice_to_have_skills.append(skill_obj)

    # 1. Process DOM/JSON-LD page skill chips if present
    for raw in page_skills or []:
        cleaned_raw = re.sub(r"^[\s\-•*►▸\d.)]+|[()\[\]]", "", str(raw or "")).strip()
        parts = re.split(r"[,/|;]|\band\b", cleaned_raw, flags=re.I)
        for part in parts:
            part = part.strip()
            if is_valid_skill(part):
                add_skill(part, "required", part)

    # 2. Section and Sentence Pass: Scan text for canonical skill matches
    in_required_section = False
    in_preferred_section = False

    for sent in sentences:
        sent_lower = sent.lower()

        if _SECTION_STOP.search(sent_lower):
            in_required_section = False
            in_preferred_section = False
            continue

        if re.search(r"(?i)\b(must[- ]have|required|mandatory|minimum qualification|technical skills?|key skills?|qualifications?)\b", sent_lower):
            in_required_section = True
            in_preferred_section = False
        elif re.search(r"(?i)\b(preferred|nice[- ]to[- ]have|good[- ]to[- ]have|plus|bonus)\b", sent_lower):
            in_preferred_section = True
            in_required_section = False

        is_req = in_required_section or bool(REQ_INDICATORS.search(sent))
        is_pref = in_preferred_section or bool(PREF_INDICATORS.search(sent))
        priority = "required" if is_req and not is_pref else ("preferred" if is_pref else "preferred")

        for entry in skills_config:
            canonical = entry["canonical"]
            patterns = entry.get("patterns")
            if patterns:
                # Fast check: skip if none of the terms are in sent_lower
                if not any(term in sent_lower for term, _ in patterns):
                    continue
                matched = False
                for term, pat in patterns:
                    if term in sent_lower and pat.search(sent_lower):
                        matched = True
                        break
                if matched:
                    add_skill(canonical, priority, sent)
            else:
                matched = False
                for term in entry["terms"]:
                    if len(term.strip()) == 0:
                        continue
                    if _find_term_in_text(term, sent_lower):
                        matched = True
                        break
                if matched:
                    add_skill(canonical, priority, sent)

    clean_mandatory = [seen_skills[k] for k in seen_skills if seen_skills[k]["priority"] == "required"]
    clean_preferred = [seen_skills[k] for k in seen_skills if seen_skills[k]["priority"] != "required"]
    all_skills = clean_mandatory + clean_preferred

    experience = _extract_experience(text)
    if experience.get("minimum_years") and clean_mandatory:
        focus = (experience.get("focus_skill") or "").lower()
        for item in clean_mandatory:
            if not focus or item["name"].lower() in focus or focus in item["name"].lower():
                item["duration"] = f"{experience['minimum_years']}+ years"

    warning = ""
    if not all_skills:
        warning = "No skills could be extracted from the job description."

    return {
        "mandatory_skills": clean_mandatory,
        "nice_to_have_skills": clean_preferred,
        "skills": all_skills,
        "experience": experience,
        "source": "page_text",
        "warning": warning,
    }
