"""
ml/skills_data.py

Comprehensive Skill Knowledge Base and Taxonomy for CareerAI.
Maintains curated technical and professional skill vocabularies, categorized
by domain to ensure high-precision matching and zero false positives.
"""

# Technical Skills categorized by sub-domain
TECHNICAL_SKILLS = {
    "Programming Languages": [
        "Python", "Java", "C++", "C#", "C", "JavaScript", "TypeScript", "PHP",
        "Ruby", "Go", "Rust", "Swift", "Kotlin", "Scala", "R", "Dart", "MATLAB",
        "Perl", "Shell Scripting", "Bash", "PowerShell", "SQL", "HTML5/CSS3", "HTML", "CSS"
    ],
    "Frameworks & Libraries": [
        "Spring Boot", "Spring", "Django", "Flask", "FastAPI", "React", "React Native",
        "Angular", "Vue.js", "Next.js", "Node.js", "Express.js", "Express", "ASP.NET",
        ".NET Core", ".NET", "Laravel", "Ruby on Rails", "Bootstrap", "Tailwind CSS",
        "jQuery", "Redux", "GraphQL", "PyTorch", "TensorFlow", "Keras", "Scikit-learn",
        "Pandas", "NumPy", "SciPy", "Matplotlib", "Seaborn", "OpenCV", "HuggingFace",
        "NLTK", "spaCy", "Hibernate", "Entity Framework"
    ],
    "Databases & Storage": [
        "MySQL", "PostgreSQL", "MongoDB", "SQLite", "Oracle", "Microsoft SQL Server",
        "Redis", "Cassandra", "DynamoDB", "Elasticsearch", "Neo4j", "Firebase", "MariaDB"
    ],
    "Cloud & DevOps": [
        "AWS", "Amazon Web Services", "Microsoft Azure", "Azure", "Google Cloud", "GCP",
        "Docker", "Kubernetes", "Jenkins", "GitLab CI", "GitHub Actions", "CI/CD",
        "Terraform", "Ansible", "Linux", "Unix", "Nginx", "Apache", "Kafka", "RabbitMQ"
    ],
    "AI & Data Science": [
        "Machine Learning", "Deep Learning", "Natural Language Processing",
        "Computer Vision", "Data Analysis", "Data Science", "Artificial Intelligence",
        "Big Data", "Data Visualization", "Feature Engineering", "Data Mining",
        "Time Series Analysis", "Reinforcement Learning", "Generative AI", "LLMs",
        "Statistics", "Excel", "Power BI", "Tableau"
    ],
    "Software Engineering & Tools": [
        "Git", "GitHub", "GitLab", "Bitbucket", "REST API", "RESTful APIs", "REST",
        "Microservices", "Design Patterns", "OOP", "Agile", "Scrum", "Jira", "Postman",
        "Unit Testing", "PyTest", "JUnit", "Selenium", "Software Testing", "Cybersecurity",
        "Network Security", "TCP/IP"
    ]
}

# Professional / Soft Skills
PROFESSIONAL_SKILLS = {
    "Professional & Interpersonal": [
        "Communication", "Teamwork", "Leadership", "Problem Solving",
        "Critical Thinking", "Time Management", "Adaptability", "Collaboration",
        "Project Management", "Analytical Skills", "Decision Making", "Creativity",
        "Mentoring", "Negotiation", "Conflict Resolution", "Presentation Skills"
    ]
}

# Common words to exclude from standalone matching to prevent false positives
FALSE_POSITIVE_BLACKLIST = {
    "database", "project", "projects", "application", "applications",
    "system", "systems", "experience", "experiences", "development",
    "developer", "software", "hardware", "engineering", "engineer",
    "management", "manager", "support", "services", "service",
    "technology", "technologies", "work", "worked", "working",
    "skills", "skill", "tools", "tool", "using", "built", "created",
    "responsible", "team", "year", "years", "month", "months",
    "company", "education", "university", "college", "degree"
}


def get_all_skills_flat():
    """Returns a flat list of all unique curated skill names."""
    all_skills = set()
    for cat_dict in [TECHNICAL_SKILLS, PROFESSIONAL_SKILLS]:
        for category, skills in cat_dict.items():
            for s in skills:
                all_skills.add(s)
    return sorted(list(all_skills))


def get_skill_category_map():
    """Returns a mapping of skill name to its domain category and skill type."""
    cat_map = {}
    for category, skills in TECHNICAL_SKILLS.items():
        for s in skills:
            cat_map[s.lower()] = {
                "name": s,
                "category": category,
                "type": "Technical"
            }
    for category, skills in PROFESSIONAL_SKILLS.items():
        for s in skills:
            cat_map[s.lower()] = {
                "name": s,
                "category": "Soft Skill",
                "type": "Professional"
            }
    return cat_map
