package com.career.nlp;

import com.career.repository.SqlAccess;
import org.springframework.stereotype.Component;

import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Port of ml/skill_normalizer.py, including its curated aliases and output shape. */
@Component
public class SkillNormalizer {
    private static final Pattern VERSION = Pattern.compile("^([a-zA-Z.+#\\s-]+?)\\s+v?(\\d+(?:\\.\\d+)*)$", Pattern.CASE_INSENSITIVE);
    private static final Set<String> SPECIAL_KEYS = Set.of("c++", "c#", ".net", "node.js", "vue.js", "next.js", "ci/cd", "tcp/ip");
    private static final Map<String, String> ALIASES = aliases();

    /** SqlAccess remains in the signature for the existing Spring wiring; aliases are the Python static ontology. */
    public SkillNormalizer(SqlAccess ignored) { }

    public String normalizeSkill(String skillName) {
        if (skillName == null || skillName.isBlank()) return "";
        String raw = skillName.trim();
        String key = stripVersion(raw).name().toLowerCase(Locale.ROOT);
        String direct = ALIASES.get(key);
        if (direct != null) return direct;
        if (!SPECIAL_KEYS.contains(key)) {
            String folded = key.replace('-', ' ').replaceAll("\\s+", " ").trim();
            String mapped = ALIASES.get(folded);
            if (mapped != null) return mapped;
        }
        return raw;
    }

    public String fold(String value) {
        return value == null ? "" : value.trim().replaceAll("\\s+", " ").toLowerCase(Locale.ROOT);
    }

    public List<String> normalizeSkillList(List<String> skills) {
        if (skills == null || skills.isEmpty()) return List.of();
        return skills.stream().map(this::normalizeSkill).filter(s -> !s.isBlank()).distinct()
                .sorted().toList();
    }

    public List<Map<String, Object>> normalizeExtractedSkills(List<Map<String, Object>> skills) {
        if (skills == null || skills.isEmpty()) return List.of();
        Map<String, Map<String, Object>> merged = new LinkedHashMap<>();
        for (Map<String, Object> item : skills) {
            if (item == null) continue;
            Object rawValue = item.getOrDefault("skill_name", item.getOrDefault("name", ""));
            String raw = rawValue == null ? "" : String.valueOf(rawValue);
            StripResult stripped = stripVersion(raw);
            String canonical = normalizeSkill(raw);
            if (canonical.isBlank()) continue;
            int occurrences = number(item.get("occurrences"), 1);
            String confidence = Objects.toString(item.getOrDefault("confidence", "High"), "High");
            CuratedSkillVocabulary.Entry known = CuratedSkillVocabulary.find(canonical);
            String category = known == null ? "Other / Specialized" : known.category();
            String type = known == null ? "Technical" : known.type();
            String key = canonical.toLowerCase(Locale.ROOT);
            Map<String, Object> result = merged.get(key);
            if (result == null) {
                result = new LinkedHashMap<>();
                result.put("skill_name", canonical);
                result.put("canonical_name", canonical);
                result.put("category", category);
                result.put("skill_type", type);
                result.put("occurrences", occurrences);
                result.put("confidence", confidence);
                result.put("is_verified", known != null);
                result.put("raw_mentions", new ArrayList<>(List.of(raw)));
                result.put("versions", stripped.version() == null ? new ArrayList<>() : new ArrayList<>(List.of(stripped.version())));
                merged.put(key, result);
            } else {
                result.put("occurrences", number(result.get("occurrences"), 0) + occurrences);
                @SuppressWarnings("unchecked") List<String> mentions = (List<String>) result.get("raw_mentions");
                if (!mentions.contains(raw)) mentions.add(raw);
                @SuppressWarnings("unchecked") List<String> versions = (List<String>) result.get("versions");
                if (stripped.version() != null && !versions.contains(stripped.version())) versions.add(stripped.version());
            }
        }
        return merged.values().stream()
                .sorted(Comparator.<Map<String, Object>>comparingInt(row -> -number(row.get("occurrences"), 0))
                        .thenComparing(row -> Objects.toString(row.get("canonical_name"), "")))
                .toList();
    }

    public Map<String, String> aliasMappings() { return ALIASES; }

    private static int number(Object value, int fallback) {
        return value instanceof Number n ? n.intValue() : fallback;
    }

    private static StripResult stripVersion(String value) {
        String clean = value == null ? "" : value.trim();
        Matcher matcher = VERSION.matcher(clean);
        return matcher.matches() ? new StripResult(matcher.group(1).trim(), matcher.group(2).trim()) : new StripResult(clean, null);
    }

    private record StripResult(String name, String version) { }

    private static Map<String, String> aliases() {
        Map<String, String> map = new LinkedHashMap<>();
        add(map, "JavaScript", "js|javascript|java script|vanilla js|ecmascript|es6|es6+");
        add(map, "TypeScript", "ts|typescript|type script");
        add(map, "Python", "py|python|python3|python 3|python 2");
        add(map, "Java", "java|core java|advanced java|j2ee|jee");
        add(map, "C++", "c++|cpp|c plus plus");
        add(map, "C#", "c#|csharp|c sharp");
        add(map, "C", "c|c language"); add(map, "R", "r|r language");
        add(map, "Go", "golang|go");
        for (String name : List.of("PHP", "Ruby", "Rust", "Kotlin", "Swift", "Scala")) add(map, name, name.toLowerCase(Locale.ROOT));
        add(map, "SQL", "sql|structured query language|ansi sql");
        add(map, "HTML5/CSS3", "html|html5|css|css3|html/css|html & css|html5/css3");
        add(map, "Node.js", "node|nodejs|node.js|node js");
        add(map, "Express.js", "express|expressjs|express.js|express js");
        add(map, "React", "react|reactjs|react.js|react js");
        add(map, "React Native", "react-native|react native");
        add(map, "Vue.js", "vue|vuejs|vue.js|vue js");
        add(map, "Next.js", "next|nextjs|next.js|next js");
        add(map, "Spring Boot", "spring boot|spring-boot|springboot");
        add(map, "Spring", "spring|spring framework|spring mvc");
        add(map, "Django", "django"); add(map, "Flask", "flask"); add(map, "FastAPI", "fastapi|fast api");
        add(map, "Angular", "angular|angularjs|angular.js"); add(map, "Bootstrap", "bootstrap");
        add(map, "Tailwind CSS", "tailwind|tailwindcss|tailwind css"); add(map, "jQuery", "jquery");
        add(map, "Redux", "redux"); add(map, "GraphQL", "graphql");
        add(map, "ASP.NET", "asp.net"); add(map, ".NET", ".net|dotnet"); add(map, ".NET Core", ".net core|dotnet core");
        add(map, "MySQL", "mysql|my sql|my-sql"); add(map, "PostgreSQL", "postgres|postgresql|postgre sql|psql");
        add(map, "MongoDB", "mongodb|mongo db|mongo-db|mongo"); add(map, "SQLite", "sqlite|sqlite3");
        add(map, "Oracle", "oracle|oracle db");
        add(map, "Microsoft SQL Server", "mssql|ms sql|ms sql server|sql server|microsoft sql server");
        add(map, "Redis", "redis"); add(map, "Cassandra", "cassandra"); add(map, "DynamoDB", "dynamodb");
        add(map, "Elasticsearch", "elasticsearch|elastic search"); add(map, "Firebase", "firebase"); add(map, "MariaDB", "mariadb");
        add(map, "Machine Learning", "ml|machine learning|machine-learning");
        add(map, "Deep Learning", "dl|deep learning|deep-learning");
        add(map, "Natural Language Processing", "nlp|natural language processing|natural-language-processing");
        add(map, "Artificial Intelligence", "ai|artificial intelligence|artificial-intelligence");
        add(map, "Computer Vision", "cv|computer vision|computer-vision");
        add(map, "Data Analysis", "data analysis|data analytics|data-analysis"); add(map, "Data Science", "data science|data-science");
        add(map, "Scikit-learn", "scikit-learn|scikit learn|sklearn"); add(map, "TensorFlow", "tensorflow|tensor flow|tf");
        add(map, "PyTorch", "pytorch|py torch");
        for (String name : List.of("Keras", "Pandas", "OpenCV")) add(map, name, name.toLowerCase(Locale.ROOT));
        add(map, "NumPy", "numpy");
        add(map, "AWS", "aws|amazon web services|aws cloud");
        add(map, "Microsoft Azure", "azure|ms azure|microsoft azure"); add(map, "Google Cloud", "gcp|google cloud|google cloud platform");
        add(map, "Docker", "docker|docker container|dockerization"); add(map, "Kubernetes", "k8s|kubernetes|kube");
        add(map, "Git", "git|github|gitlab"); add(map, "Bitbucket", "bitbucket");
        add(map, "CI/CD", "ci/cd|ci cd|ci/cd pipeline|continuous integration|continuous deployment");
        for (String name : List.of("Jenkins", "Linux", "Unix", "Terraform", "Ansible")) add(map, name, name.toLowerCase(Locale.ROOT));
        add(map, "REST API", "rest|rest api|rest apis|restful api|restful apis|restful web services");
        add(map, "Microservices", "microservices|micro services");
        add(map, "OOP", "oop|object oriented programming|object-oriented programming|object oriented");
        for (String name : List.of("Agile", "Scrum", "Jira", "Postman")) add(map, name, name.toLowerCase(Locale.ROOT));
        add(map, "Unit Testing", "unit testing|unit tests"); add(map, "Software Testing", "software testing|qa testing|testing");
        add(map, "Cybersecurity", "cybersecurity|cyber security|information security"); add(map, "Network Security", "network security");
        add(map, "TCP/IP", "tcp/ip"); add(map, "Excel", "excel|ms excel|microsoft excel");
        add(map, "Statistics", "statistics|statistical analysis|stats"); add(map, "Power BI", "power bi|powerbi|ms power bi");
        add(map, "Tableau", "tableau"); add(map, "Data Visualization", "data visualization|data-visualization");
        add(map, "Communication", "communication|written communication|verbal communication|communication skills");
        add(map, "Problem Solving", "problem solving|problem-solving|troubleshooting"); add(map, "Leadership", "leadership|team leadership");
        add(map, "Teamwork", "teamwork|team player"); add(map, "Collaboration", "collaboration|team collaboration");
        add(map, "Time Management", "time management|time-management");
        for (String name : List.of("Adaptability", "Critical Thinking", "Project Management")) add(map, name, name.toLowerCase(Locale.ROOT));
        return Collections.unmodifiableMap(map);
    }

    private static void add(Map<String, String> map, String canonical, String terms) {
        for (String term : terms.split("\\|", -1)) map.put(term.toLowerCase(Locale.ROOT), canonical);
    }
}
