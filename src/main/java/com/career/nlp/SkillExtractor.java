package com.career.nlp;

import com.career.repository.SqlAccess;
import org.springframework.stereotype.Component;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** High precision regex extractor corresponding to ml/skill_extractor.py. */
@Component
public class SkillExtractor {
    private static final List<SpecialAlias> SPECIAL_ALIASES = List.of(
            new SpecialAlias(Pattern.compile("(?<![a-zA-Z0-9_\\+#])\\bAI\\b(?![a-zA-Z0-9_\\+#])"), "Artificial Intelligence", "AI & Data Science", "Technical"),
            new SpecialAlias(Pattern.compile("(?<![a-zA-Z0-9_\\+#])\\bML\\b(?![a-zA-Z0-9_\\+#])"), "Machine Learning", "AI & Data Science", "Technical"),
            new SpecialAlias(Pattern.compile("(?<![a-zA-Z0-9_\\+#])\\bNLP\\b(?![a-zA-Z0-9_\\+#])"), "Natural Language Processing", "AI & Data Science", "Technical"),
            new SpecialAlias(Pattern.compile("(?<![a-zA-Z0-9_\\+#])\\bAWS\\b(?![a-zA-Z0-9_\\+#])"), "AWS", "Cloud & DevOps", "Technical"),
            new SpecialAlias(Pattern.compile("(?<![a-zA-Z0-9_\\+#])\\bK8s\\b(?![a-zA-Z0-9_\\+#])"), "Kubernetes", "Cloud & DevOps", "Technical"),
            new SpecialAlias(Pattern.compile("(?<![a-zA-Z0-9_\\+#])\\bCI\\/CD\\b(?![a-zA-Z0-9_\\+#])"), "CI/CD", "Cloud & DevOps", "Technical")
    );
    private static final Map<String, Pattern> PATTERN_CACHE = new ConcurrentHashMap<>();

    private final SqlAccess sql;
    private final SkillNormalizer normalizer;

    public SkillExtractor(SqlAccess sql, SkillNormalizer normalizer) {
        this.sql = sql;
        this.normalizer = normalizer;
    }

    public List<Map<String, Object>> extractSkillsStructured(String text) {
        if (text == null || text.isBlank()) return List.of();
        Map<String, SkillTerm> vocabulary = loadVocabulary();
        Map<String, Map<String, Object>> matched = new LinkedHashMap<>();

        for (SkillTerm term : vocabulary.values()) {
            Matcher matcher = buildPattern(term.name()).matcher(text);
            List<String> mentions = new ArrayList<>();
            boolean explicitCasing = false;
            while (matcher.find()) {
                mentions.add(matcher.group());
                if (!matcher.group().isEmpty() && Character.isUpperCase(matcher.group().charAt(0))) explicitCasing = true;
            }
            int count = mentions.size();
            if (count == 0) continue;

            CuratedSkillVocabulary.Entry known = CuratedSkillVocabulary.find(term.name());
            String name = known == null ? term.name() : known.name();
            String category = known == null ? term.category() : known.category();
            String type = known == null ? ("Soft Skill".equalsIgnoreCase(category) ? "Professional" : "Technical") : known.type();
            String key = name.toLowerCase(Locale.ROOT);
            Map<String, Object> current = matched.get(key);
            if (current == null) {
                current = new LinkedHashMap<>();
                current.put("skill_name", name);
                current.put("category", category);
                current.put("skill_type", type);
                current.put("occurrences", count);
                current.put("confidence", count > 1 || explicitCasing ? "High" : "Medium");
                matched.put(key, current);
            } else {
                current.put("occurrences", ((Number) current.get("occurrences")).intValue() + count);
            }
        }

        // These uppercase abbreviations are an explicit second pass in the Flask implementation.
        for (SpecialAlias alias : SPECIAL_ALIASES) {
            int count = count(alias.pattern(), text);
            if (count == 0) continue;
            String key = alias.name().toLowerCase(Locale.ROOT);
            Map<String, Object> current = matched.get(key);
            if (current == null) {
                current = new LinkedHashMap<>();
                current.put("skill_name", alias.name());
                current.put("category", alias.category());
                current.put("skill_type", alias.type());
                current.put("occurrences", count);
                current.put("confidence", "High");
                matched.put(key, current);
            } else {
                current.put("occurrences", ((Number) current.get("occurrences")).intValue() + count);
            }
        }
        return matched.values().stream()
                .sorted(Comparator.<Map<String, Object>>comparingInt(row -> -((Number) row.get("occurrences")).intValue())
                        .thenComparing(row -> Objects.toString(row.get("skill_name"), "")))
                .toList();
    }

    public List<String> extractSkills(String text) {
        return extractSkillsStructured(text).stream().map(row -> Objects.toString(row.get("skill_name"), "")).toList();
    }

    private Map<String, SkillTerm> loadVocabulary() {
        Map<String, SkillTerm> terms = new HashMap<>();
        for (CuratedSkillVocabulary.Entry entry : CuratedSkillVocabulary.all()) {
            terms.put(entry.name(), new SkillTerm(entry.name(), entry.category()));
        }
        try {
            for (Map<String, Object> row : sql.list("SELECT name, category FROM skills")) {
                String name = Objects.toString(row.get("name"), "").trim();
                if (name.isBlank()) continue;
                terms.putIfAbsent(name, new SkillTerm(name, Objects.toString(row.get("category"), "Technical")));
            }
        } catch (RuntimeException ignored) {
            // Match the Flask fallback: the curated vocabulary remains available when MySQL is unavailable.
        }
        return terms.values().stream()
                .sorted(Comparator.<SkillTerm>comparingInt(term -> -wordCount(term.name()))
                        .thenComparingInt(term -> -term.name().length())
                        .thenComparing(SkillTerm::name))
                .collect(LinkedHashMap::new, (map, term) -> map.put(term.name(), term), LinkedHashMap::putAll);
    }

    private Pattern buildPattern(String skill) {
        String clean = skill.trim();
        return PATTERN_CACHE.computeIfAbsent(clean, this::compileSkillPattern);
    }

    private Pattern compileSkillPattern(String clean) {
        String lower = clean.toLowerCase(Locale.ROOT);
        String left = "(?<![a-zA-Z0-9_\\+#])";
        String right = "\\b(?![a-zA-Z0-9_\\+#])";
        String regex;
        if (lower.equals("c")) regex = "(?<![a-zA-Z0-9_\\+#])\\b[cC]\\b(?![a-zA-Z0-9_\\+#\\./])";
        else if (lower.equals("r")) regex = "(?<![a-zA-Z0-9_\\+#])\\b[rR]\\b(?![a-zA-Z0-9_\\+#\\./])";
        else if (lower.equals("c++")) regex = "(?<![a-zA-Z0-9_\\+#])C\\+\\+(?![a-zA-Z0-9_\\+#])";
        else if (lower.equals("c#")) regex = "(?<![a-zA-Z0-9_\\+#])C\\#(?![a-zA-Z0-9_\\+#])";
        else if (Set.of(".net", ".net core", "asp.net").contains(lower)) regex = "(?<![a-zA-Z0-9_\\+#])(?:\\.NET(?:\\s*Core)?|ASP\\.NET)\\b";
        else if (Set.of("node.js", "node", "nodejs").contains(lower)) regex = "(?<![a-zA-Z0-9_\\+#])\\bNode(?:\\.js|js)?\\b";
        else if (Set.of("express.js", "express", "expressjs").contains(lower)) regex = "(?<![a-zA-Z0-9_\\+#])\\bExpress(?:\\.js|js)?\\b";
        else if (Set.of("vue.js", "vue", "vuejs").contains(lower)) regex = "(?<![a-zA-Z0-9_\\+#])\\bVue(?:\\.js|js)?\\b";
        else if (Set.of("next.js", "next", "nextjs").contains(lower)) regex = "(?<![a-zA-Z0-9_\\+#])\\bNext(?:\\.js|js)?\\b";
        else if (lower.equals("react native")) regex = "(?<![a-zA-Z0-9_\\+#])\\bReact\\s+Native\\b";
        else if (Set.of("react", "react.js", "reactjs").contains(lower)) regex = "(?<![a-zA-Z0-9_\\+#])\\bReact(?:\\.js|js)?\\b(?!\\s+Native)";
        else if (lower.equals("spring boot")) regex = "(?<![a-zA-Z0-9_\\+#])\\bSpring\\s+Boot\\b";
        else if (lower.equals("spring")) regex = "(?<![a-zA-Z0-9_\\+#])\\bSpring\\b(?!\\s+Boot)";
        else if (lower.equals("java")) regex = "(?<![a-zA-Z0-9_\\+#])\\b[jJ]ava\\b(?![sS]cript|[a-zA-Z0-9_\\+#])";
        else if (Set.of("javascript", "js").contains(lower)) regex = "(?<![a-zA-Z0-9_\\+#])\\b(?:JavaScript|JS)\\b";
        else if (Set.of("typescript", "ts").contains(lower)) regex = "(?<![a-zA-Z0-9_\\+#])\\b(?:TypeScript|TS)\\b";
        else if (Set.of("rest api", "rest apis", "rest", "restful api", "restful apis").contains(lower)) {
            regex = "(?<![a-zA-Z0-9_\\+#])\\bREST(?:ful)?(?:\\s*APIs?|\\s*Services?)?\\b";
        } else if (Set.of("html5/css3", "html/css", "html5", "html", "css", "css3").contains(lower)) {
            regex = lower.equals("html5/css3")
                    ? "(?<![a-zA-Z0-9_\\+#])\\b(?:HTML5?/CSS3?|HTML\\s*(?:and|&)\\s*CSS)\\b"
                    : "(?<![a-zA-Z0-9_\\+#])\\b" + Pattern.quote(clean) + "\\b(?![a-zA-Z0-9_\\+#])";
        } else {
            regex = left + "\\b" + Pattern.quote(clean) + right;
        }
        return Pattern.compile(regex, Pattern.CASE_INSENSITIVE);
    }

    private int count(Pattern pattern, String text) {
        Matcher matcher = pattern.matcher(text);
        int count = 0;
        while (matcher.find()) count++;
        return count;
    }

    private static int wordCount(String skill) { return skill.split("\\s+").length; }

    private record SkillTerm(String name, String category) { }
    private record SpecialAlias(Pattern pattern, String name, String category, String type) { }
}
