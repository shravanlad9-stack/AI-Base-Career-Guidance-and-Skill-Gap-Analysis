import re
import logging
from ml.skills_data import (
    TECHNICAL_SKILLS, PROFESSIONAL_SKILLS,
    get_all_skills_flat, get_skill_category_map
)

logger = logging.getLogger(__name__)


class SkillNormalizer:
    """
    Skill Normalization Engine for CareerAI.
    Standardizes raw extracted skills, acronyms, casing variations, version numbers,
    and punctuation into canonical ontology skills with domain categories.
    """

    # Comprehensive curated alias-to-canonical mapping
    SKILL_ALIASES = {
        # Programming Languages
        "js": "JavaScript",
        "javascript": "JavaScript",
        "java script": "JavaScript",
        "vanilla js": "JavaScript",
        "ecmascript": "JavaScript",
        "es6": "JavaScript",
        "es6+": "JavaScript",
        "ts": "TypeScript",
        "typescript": "TypeScript",
        "type script": "TypeScript",
        "py": "Python",
        "python": "Python",
        "python3": "Python",
        "python 3": "Python",
        "python 2": "Python",
        "java": "Java",
        "core java": "Java",
        "advanced java": "Java",
        "j2ee": "Java",
        "jee": "Java",
        "c++": "C++",
        "cpp": "C++",
        "c plus plus": "C++",
        "c#": "C#",
        "csharp": "C#",
        "c sharp": "C#",
        "c": "C",
        "c language": "C",
        "r": "R",
        "r language": "R",
        "golang": "Go",
        "go": "Go",
        "php": "PHP",
        "ruby": "Ruby",
        "rust": "Rust",
        "kotlin": "Kotlin",
        "swift": "Swift",
        "scala": "Scala",
        "sql": "SQL",
        "structured query language": "SQL",
        "ansi sql": "SQL",
        "html": "HTML5/CSS3",
        "html5": "HTML5/CSS3",
        "css": "HTML5/CSS3",
        "css3": "HTML5/CSS3",
        "html/css": "HTML5/CSS3",
        "html & css": "HTML5/CSS3",
        "html5/css3": "HTML5/CSS3",

        # Frameworks & Libraries
        "node": "Node.js",
        "nodejs": "Node.js",
        "node.js": "Node.js",
        "node js": "Node.js",
        "express": "Express.js",
        "expressjs": "Express.js",
        "express.js": "Express.js",
        "express js": "Express.js",
        "react": "React",
        "reactjs": "React",
        "react.js": "React",
        "react js": "React",
        "react-native": "React Native",
        "react native": "React Native",
        "vue": "Vue.js",
        "vuejs": "Vue.js",
        "vue.js": "Vue.js",
        "vue js": "Vue.js",
        "next": "Next.js",
        "nextjs": "Next.js",
        "next.js": "Next.js",
        "next js": "Next.js",
        "spring boot": "Spring Boot",
        "spring-boot": "Spring Boot",
        "springboot": "Spring Boot",
        "spring": "Spring",
        "spring framework": "Spring",
        "spring mvc": "Spring",
        "django": "Django",
        "flask": "Flask",
        "fastapi": "FastAPI",
        "fast api": "FastAPI",
        "angular": "Angular",
        "angularjs": "Angular",
        "angular.js": "Angular",
        "bootstrap": "Bootstrap",
        "tailwind": "Tailwind CSS",
        "tailwindcss": "Tailwind CSS",
        "tailwind css": "Tailwind CSS",
        "jquery": "jQuery",
        "redux": "Redux",
        "graphql": "GraphQL",
        "asp.net": "ASP.NET",
        ".net": ".NET",
        ".net core": ".NET Core",
        "dotnet": ".NET",
        "dotnet core": ".NET Core",

        # Databases & Storage
        "mysql": "MySQL",
        "my sql": "MySQL",
        "my-sql": "MySQL",
        "postgres": "PostgreSQL",
        "postgresql": "PostgreSQL",
        "postgre sql": "PostgreSQL",
        "psql": "PostgreSQL",
        "mongodb": "MongoDB",
        "mongo db": "MongoDB",
        "mongo-db": "MongoDB",
        "mongo": "MongoDB",
        "sqlite": "SQLite",
        "sqlite3": "SQLite",
        "oracle": "Oracle",
        "oracle db": "Oracle",
        "mssql": "Microsoft SQL Server",
        "ms sql": "Microsoft SQL Server",
        "ms sql server": "Microsoft SQL Server",
        "sql server": "Microsoft SQL Server",
        "microsoft sql server": "Microsoft SQL Server",
        "redis": "Redis",
        "cassandra": "Cassandra",
        "dynamodb": "DynamoDB",
        "elasticsearch": "Elasticsearch",
        "elastic search": "Elasticsearch",
        "firebase": "Firebase",
        "mariadb": "MariaDB",

        # AI & Data Science
        "ml": "Machine Learning",
        "machine learning": "Machine Learning",
        "machine-learning": "Machine Learning",
        "dl": "Deep Learning",
        "deep learning": "Deep Learning",
        "deep-learning": "Deep Learning",
        "nlp": "Natural Language Processing",
        "natural language processing": "Natural Language Processing",
        "natural-language-processing": "Natural Language Processing",
        "ai": "Artificial Intelligence",
        "artificial intelligence": "Artificial Intelligence",
        "artificial-intelligence": "Artificial Intelligence",
        "cv": "Computer Vision",
        "computer vision": "Computer Vision",
        "computer-vision": "Computer Vision",
        "data analysis": "Data Analysis",
        "data analytics": "Data Analysis",
        "data-analysis": "Data Analysis",
        "data science": "Data Science",
        "data-science": "Data Science",
        "scikit-learn": "Scikit-learn",
        "scikit learn": "Scikit-learn",
        "sklearn": "Scikit-learn",
        "tensorflow": "TensorFlow",
        "tensor flow": "TensorFlow",
        "tf": "TensorFlow",
        "pytorch": "PyTorch",
        "py torch": "PyTorch",
        "keras": "Keras",
        "pandas": "Pandas",
        "numpy": "NumPy",
        "opencv": "OpenCV",

        # Cloud & DevOps
        "aws": "AWS",
        "amazon web services": "AWS",
        "aws cloud": "AWS",
        "azure": "Microsoft Azure",
        "ms azure": "Microsoft Azure",
        "microsoft azure": "Microsoft Azure",
        "gcp": "Google Cloud",
        "google cloud": "Google Cloud",
        "google cloud platform": "Google Cloud",
        "docker": "Docker",
        "docker container": "Docker",
        "dockerization": "Docker",
        "k8s": "Kubernetes",
        "kubernetes": "Kubernetes",
        "kube": "Kubernetes",
        "git": "Git",
        "github": "Git",
        "gitlab": "Git",
        "bitbucket": "Bitbucket",
        "ci/cd": "CI/CD",
        "ci cd": "CI/CD",
        "ci/cd pipeline": "CI/CD",
        "continuous integration": "CI/CD",
        "continuous deployment": "CI/CD",
        "jenkins": "Jenkins",
        "linux": "Linux",
        "unix": "Unix",
        "terraform": "Terraform",
        "ansible": "Ansible",

        # Software Engineering & Protocols
        "rest": "REST API",
        "rest api": "REST API",
        "rest apis": "REST API",
        "restful api": "REST API",
        "restful apis": "REST API",
        "restful web services": "REST API",
        "microservices": "Microservices",
        "micro services": "Microservices",
        "oop": "OOP",
        "object oriented programming": "OOP",
        "object-oriented programming": "OOP",
        "object oriented": "OOP",
        "agile": "Agile",
        "scrum": "Scrum",
        "jira": "Jira",
        "postman": "Postman",
        "unit testing": "Unit Testing",
        "unit tests": "Unit Testing",
        "software testing": "Software Testing",
        "qa testing": "Software Testing",
        "testing": "Software Testing",
        "cybersecurity": "Cybersecurity",
        "cyber security": "Cybersecurity",
        "information security": "Cybersecurity",
        "network security": "Network Security",
        "tcp/ip": "TCP/IP",

        # Analytics & BI
        "excel": "Excel",
        "ms excel": "Excel",
        "microsoft excel": "Excel",
        "statistics": "Statistics",
        "statistical analysis": "Statistics",
        "stats": "Statistics",
        "power bi": "Power BI",
        "powerbi": "Power BI",
        "ms power bi": "Power BI",
        "tableau": "Tableau",
        "data visualization": "Data Visualization",
        "data-visualization": "Data Visualization",


        # Professional Skills
        "communication": "Communication",
        "written communication": "Communication",
        "verbal communication": "Communication",
        "communication skills": "Communication",
        "problem solving": "Problem Solving",
        "problem-solving": "Problem Solving",
        "troubleshooting": "Problem Solving",
        "leadership": "Leadership",
        "team leadership": "Leadership",
        "teamwork": "Teamwork",
        "team player": "Teamwork",
        "collaboration": "Collaboration",
        "team collaboration": "Collaboration",
        "time management": "Time Management",
        "time-management": "Time Management",
        "adaptability": "Adaptability",
        "critical thinking": "Critical Thinking",
        "project management": "Project Management"
    }

    # Version extraction pattern (e.g., "Java 17", "Python 3.11", "PostgreSQL 15")
    VERSION_REGEX = re.compile(
        r'^(?P<name>[a-zA-Z\.\+\#\s\-]+?)\s+v?(?P<ver>\d+(?:\.\d+)*)$',
        re.IGNORECASE
    )

    @classmethod
    def _strip_and_extract_version(cls, raw_skill):
        """
        Extracts base technology name and trailing version string if present.
        Example: 'Python 3.11' -> ('Python', '3.11')
                 'Java 17'     -> ('Java', '17')
                 'MySQL'       -> ('MySQL', None)
        """
        raw_clean = raw_skill.strip()
        m = cls.VERSION_REGEX.match(raw_clean)
        if m:
            base_name = m.group('name').strip()
            version_str = m.group('ver').strip()
            return base_name, version_str
        return raw_clean, None

    @classmethod
    def normalize_skill(cls, skill_name):
        """
        Maps a single raw skill token to its canonical ontology name.
        Handles version stripping, alias mapping, casing, and punctuation.
        Preserves unknown skills as clean title-case rather than dropping them.

        :param skill_name: Raw skill string (e.g., 'JS', 'NodeJS', 'Python 3.11')
        :return: Canonical skill string (e.g., 'JavaScript', 'Node.js', 'Python')
        """
        if not skill_name or not isinstance(skill_name, str):
            return ""

        raw_str = skill_name.strip()
        if not raw_str:
            return ""

        # Step 1: Strip version numbers
        base_name, _ = cls._strip_and_extract_version(raw_str)
        cleaned_key = base_name.lower()

        # Step 2: Direct lookup in alias dictionary
        if cleaned_key in cls.SKILL_ALIASES:
            return cls.SKILL_ALIASES[cleaned_key]

        # Step 3: Punctuation normalization (e.g., 'Spring-Boot' -> 'Spring Boot')
        # Skip special symbols (C++, C#, .NET, Node.js, Vue.js, Next.js, CI/CD)
        if cleaned_key not in ('c++', 'c#', '.net', 'node.js', 'vue.js', 'next.js', 'ci/cd', 'tcp/ip'):
            hyphen_clean = cleaned_key.replace('-', ' ')
            hyphen_clean = re.sub(r'\s+', ' ', hyphen_clean).strip()
            if hyphen_clean in cls.SKILL_ALIASES:
                return cls.SKILL_ALIASES[hyphen_clean]

        # Step 4: Fallback for unknown / unmapped skills: return cleanly formatted original
        # Preserve original capitalizations like 'C++', 'C#', or PascalCase terms
        return raw_str

    @classmethod
    def normalize_skill_item(cls, skill_item):
        """
        Normalizes a raw skill string or structured dict into a rich canonical skill object.
        """
        if isinstance(skill_item, dict):
            raw_name = skill_item.get('skill_name', skill_item.get('name', ''))
            occurrences = skill_item.get('occurrences', 1)
            confidence = skill_item.get('confidence', 'High')
        else:
            raw_name = str(skill_item)
            occurrences = 1
            confidence = "High"

        base_name, version = cls._strip_and_extract_version(raw_name)
        canonical = cls.normalize_skill(raw_name)

        # Retrieve category mapping
        cat_map = get_skill_category_map()
        cat_info = cat_map.get(canonical.lower())

        if cat_info:
            category = cat_info["category"]
            skill_type = cat_info["type"]
            is_verified = True
        else:
            category = "Other / Specialized"
            skill_type = "Technical"
            is_verified = False

        return {
            "raw_skill": raw_name,
            "canonical_name": canonical,
            "category": category,
            "skill_type": skill_type,
            "version": version,
            "occurrences": occurrences,
            "confidence": confidence,
            "is_verified": is_verified
        }

    @classmethod
    def normalize_skill_list(cls, skills_list):
        """
        Normalizes a list of skill strings and eliminates duplicate canonical representations
        while maintaining alphabetical order.

        :param skills_list: List of raw skill strings
        :return: Sorted list of unique canonical skill names
        """
        if not skills_list:
            return []

        canonical_set = set()
        for s in skills_list:
            norm = cls.normalize_skill(s)
            if norm:
                canonical_set.add(norm)

        return sorted(list(canonical_set))

    @classmethod
    def normalize_extracted_skills(cls, extracted_skills):
        """
        Normalizes a list of extracted skill items (dicts or strings), deduplicating
        synonyms and case variants, aggregating occurrences, and preserving raw evidence.

        :param extracted_skills: List of dicts or strings
        :return: List of deduplicated structured canonical skill objects
        """
        if not extracted_skills:
            return []

        merged = {}

        for item in extracted_skills:
            norm_item = cls.normalize_skill_item(item)
            c_name = norm_item["canonical_name"]
            key = c_name.lower()

            if key not in merged:
                merged[key] = {
                    "skill_name": c_name,
                    "canonical_name": c_name,
                    "category": norm_item["category"],
                    "skill_type": norm_item["skill_type"],
                    "occurrences": norm_item["occurrences"],
                    "confidence": norm_item["confidence"],
                    "is_verified": norm_item["is_verified"],
                    "raw_mentions": [norm_item["raw_skill"]],
                    "versions": [norm_item["version"]] if norm_item["version"] else []
                }
            else:
                merged[key]["occurrences"] += norm_item["occurrences"]
                if norm_item["raw_skill"] not in merged[key]["raw_mentions"]:
                    merged[key]["raw_mentions"].append(norm_item["raw_skill"])
                if norm_item["version"] and norm_item["version"] not in merged[key]["versions"]:
                    merged[key]["versions"].append(norm_item["version"])

        # Sort canonical skills by occurrence count (descending) and name (ascending)
        return sorted(
            list(merged.values()),
            key=lambda s: (-s["occurrences"], s["canonical_name"])
        )
