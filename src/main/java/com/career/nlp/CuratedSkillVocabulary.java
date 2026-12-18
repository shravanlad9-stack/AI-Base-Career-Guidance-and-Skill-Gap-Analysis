package com.career.nlp;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Java copy of the curated vocabulary and categories in ml/skills_data.py. */
public final class CuratedSkillVocabulary {
    private static final List<Entry> ENTRIES = build();
    private static final Map<String, Entry> BY_NAME = index();

    private CuratedSkillVocabulary() { }

    public static List<Entry> all() { return ENTRIES; }

    public static Entry find(String name) {
        return name == null ? null : BY_NAME.get(fold(name));
    }

    private static List<Entry> build() {
        List<Entry> terms = new ArrayList<>();
        add(terms, "Programming Languages", "Python", "Java", "C++", "C#", "C", "JavaScript", "TypeScript", "PHP",
                "Ruby", "Go", "Rust", "Swift", "Kotlin", "Scala", "R", "Dart", "MATLAB", "Perl", "Shell Scripting",
                "Bash", "PowerShell", "SQL", "HTML5/CSS3", "HTML", "CSS");
        add(terms, "Frameworks & Libraries", "Spring Boot", "Spring", "Django", "Flask", "FastAPI", "React", "React Native",
                "Angular", "Vue.js", "Next.js", "Node.js", "Express.js", "Express", "ASP.NET", ".NET Core", ".NET", "Laravel",
                "Ruby on Rails", "Bootstrap", "Tailwind CSS", "jQuery", "Redux", "GraphQL", "PyTorch", "TensorFlow", "Keras",
                "Scikit-learn", "Pandas", "NumPy", "SciPy", "Matplotlib", "Seaborn", "OpenCV", "HuggingFace", "NLTK", "spaCy",
                "Hibernate", "Entity Framework");
        add(terms, "Databases & Storage", "MySQL", "PostgreSQL", "MongoDB", "SQLite", "Oracle", "Microsoft SQL Server",
                "Redis", "Cassandra", "DynamoDB", "Elasticsearch", "Neo4j", "Firebase", "MariaDB");
        add(terms, "Cloud & DevOps", "AWS", "Amazon Web Services", "Microsoft Azure", "Azure", "Google Cloud", "GCP", "Docker",
                "Kubernetes", "Jenkins", "GitLab CI", "GitHub Actions", "CI/CD", "Terraform", "Ansible", "Linux", "Unix", "Nginx",
                "Apache", "Kafka", "RabbitMQ");
        add(terms, "AI & Data Science", "Machine Learning", "Deep Learning", "Natural Language Processing", "Computer Vision",
                "Data Analysis", "Data Science", "Artificial Intelligence", "Big Data", "Data Visualization", "Feature Engineering",
                "Data Mining", "Time Series Analysis", "Reinforcement Learning", "Generative AI", "LLMs", "Statistics", "Excel",
                "Power BI", "Tableau");
        add(terms, "Software Engineering & Tools", "Git", "GitHub", "GitLab", "Bitbucket", "REST API", "RESTful APIs", "REST",
                "Microservices", "Design Patterns", "OOP", "Agile", "Scrum", "Jira", "Postman", "Unit Testing", "PyTest", "JUnit",
                "Selenium", "Software Testing", "Cybersecurity", "Network Security", "TCP/IP");
        add(terms, "Soft Skill", "Communication", "Teamwork", "Leadership", "Problem Solving", "Critical Thinking", "Time Management",
                "Adaptability", "Collaboration", "Project Management", "Analytical Skills", "Decision Making", "Creativity", "Mentoring",
                "Negotiation", "Conflict Resolution", "Presentation Skills");
        return List.copyOf(terms);
    }

    private static void add(List<Entry> terms, String category, String... names) {
        String type = "Soft Skill".equals(category) ? "Professional" : "Technical";
        for (String name : names) terms.add(new Entry(name, category, type));
    }

    private static Map<String, Entry> index() {
        Map<String, Entry> result = new LinkedHashMap<>();
        for (Entry entry : ENTRIES) result.putIfAbsent(fold(entry.name()), entry);
        return Map.copyOf(result);
    }

    private static String fold(String value) {
        return value.trim().replaceAll("\\s+", " ").toLowerCase(Locale.ROOT);
    }

    public record Entry(String name, String category, String type) { }
}
