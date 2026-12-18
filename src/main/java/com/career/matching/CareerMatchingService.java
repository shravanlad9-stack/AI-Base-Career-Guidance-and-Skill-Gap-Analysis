package com.career.matching;

import com.career.config.CareerAiProperties;
import com.career.nlp.SkillNormalizer;
import com.career.repository.SqlAccess;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;

@Service
public class CareerMatchingService {
    private final SqlAccess sql;
    private final SkillNormalizer normalizer;
    private final OnnxSbertService sbert;
    private final CareerAiProperties properties;

    public CareerMatchingService(SqlAccess sql, SkillNormalizer normalizer, OnnxSbertService sbert,
                                 CareerAiProperties properties) {
        this.sql = sql; this.normalizer = normalizer; this.sbert = sbert; this.properties = properties;
    }

    public List<Map<String, Object>> listCareers(String search, String category, String demand) {
        return listCareers(search, category, demand, null, null);
    }

    public List<Map<String, Object>> listCareers(String search, String category, String demand, String growth, String skill) {
        StringBuilder query = new StringBuilder("SELECT c.*,(SELECT COUNT(*) FROM career_skills cs WHERE cs.career_id=c.id AND cs.is_required=1) AS required_skill_count,(SELECT COUNT(*) FROM career_skills cs WHERE cs.career_id=c.id AND cs.is_required=0) AS preferred_skill_count FROM careers c WHERE c.is_active=1");
        List<Object> args = new ArrayList<>();
        if (search != null && !search.isBlank()) {
            query.append(" AND (LOWER(c.career_name) LIKE ? OR LOWER(c.short_description) LIKE ? OR LOWER(c.category) LIKE ?)");
            String value = "%" + search.trim().toLowerCase(Locale.ROOT) + "%";
            args.add(value); args.add(value); args.add(value);
        }
        if (category != null && !category.isBlank() && !category.equalsIgnoreCase("All")) { query.append(" AND c.category=?"); args.add(category); }
        if (demand != null && !demand.isBlank() && !demand.equalsIgnoreCase("All")) { query.append(" AND c.demand_level=?"); args.add(demand); }
        if (growth != null && !growth.isBlank() && !growth.equalsIgnoreCase("All")) { query.append(" AND c.growth_level=?"); args.add(growth); }
        if (skill != null && !skill.isBlank()) { query.append(" AND EXISTS (SELECT 1 FROM career_skills cs JOIN skills s ON s.id=cs.skill_id WHERE cs.career_id=c.id AND LOWER(s.name) LIKE ?)"); args.add("%" + skill.trim().toLowerCase(Locale.ROOT) + "%"); }
        query.append(" ORDER BY c.career_name");
        return sql.list(query.toString(), args.toArray());
    }

    public Map<String, Object> getCareer(long careerId) {
        Map<String, Object> career = sql.one("SELECT * FROM careers WHERE id=? AND is_active=1", careerId);
        if (career == null) return null;
        List<Map<String, Object>> skills = sql.list("SELECT cs.*,s.name AS skill_name,s.category AS skill_category FROM career_skills cs JOIN skills s ON s.id=cs.skill_id WHERE cs.career_id=? ORDER BY cs.is_required DESC,cs.importance DESC,s.name", careerId);
        career.put("skills", skills);
        career.put("required_skills", skills.stream().filter(s -> number(s.get("is_required"), 1) == 1).toList());
        career.put("preferred_skills", skills.stream().filter(s -> number(s.get("is_required"), 1) == 0).toList());
        return career;
    }

    public List<Map<String, Object>> careerSkills(long careerId) {
        return sql.list("SELECT cs.*,s.name AS skill_name,s.category AS skill_category FROM career_skills cs JOIN skills s ON s.id=cs.skill_id WHERE cs.career_id=? ORDER BY cs.is_required DESC,cs.importance DESC,s.name", careerId);
    }

    public Map<String, Object> evaluate(long userId, int topK, boolean forceRecalculate) {
        return evaluate(userId, topK, forceRecalculate, true);
    }

    /** Dashboard rule-only path avoids running the transformer for every page view. */
    public Map<String, Object> evaluate(long userId, int topK, boolean forceRecalculate, boolean semanticEnabled) {
        List<Map<String, Object>> userSkills = sql.list("SELECT s.name AS skill_name,us.skill_level,us.source,us.years_experience FROM user_skills us JOIN skills s ON s.id=us.skill_id WHERE us.user_id=? ORDER BY s.name", userId);
        Set<String> candidate = new TreeSet<>(String.CASE_INSENSITIVE_ORDER);
        for (Map<String, Object> item : userSkills) {
            String name = normalizer.normalizeSkill(Objects.toString(item.get("skill_name"), ""));
            if (!name.isBlank()) candidate.add(name);
        }
        if (candidate.isEmpty()) {
            return Map.of("success", false, "blocked_reason", "EMPTY_PROFILE",
                    "message", "No sufficient skill data available. Complete your profile or upload a resume to generate career matches.",
                    "recommendations", List.of(), "matches", List.of(), "semantic_available", semanticEnabled && sbert.isAvailable(), "semantic_status", semanticEnabled ? sbert.getStatus() : "skipped for dashboard");
        }

        Map<String, Object> profile = sql.one("SELECT p.* FROM profiles p WHERE p.user_id=?", userId);
        Map<String, Object> resume = sql.one("SELECT extracted_text FROM resumes WHERE user_id=? ORDER BY uploaded_at DESC,id DESC LIMIT 1", userId);
        String userText = buildUserText(userSkills, profile, resume == null ? null : Objects.toString(resume.get("extracted_text"), ""));
        float[] userEmbedding = semanticEnabled && sbert.isAvailable() ? sbert.embed(userText) : null;
        List<Map<String, Object>> careers = sql.list("SELECT * FROM careers WHERE is_active=1 ORDER BY career_name");
        Map<Long, List<Map<String, Object>>> skillsByCareer = allActiveCareerSkills();
        double ruleWeight = normalizedRuleWeight();
        double semanticWeight = normalizedSemanticWeight();
        List<Map<String, Object>> recommendations = new ArrayList<>(careers.size());

        for (Map<String, Object> career : careers) {
            long careerId = number(career.get("id"), 0);
            List<Map<String, Object>> requirements = skillsByCareer.getOrDefault(careerId, List.of());
            List<Map<String, Object>> required = new ArrayList<>(), preferred = new ArrayList<>();
            for (Map<String, Object> requirement : requirements) {
                if (number(requirement.get("is_required"), 1) == 1) required.add(requirement);
                else preferred.add(requirement);
            }
            Score score = score(candidate, required, preferred);
            String careerText = buildCareerText(career, requirements);
            float[] careerEmbedding = userEmbedding == null ? null : sbert.embed(careerText);
            double rawSimilarity = userEmbedding != null && careerEmbedding != null ? sbert.cosineSimilarity(userEmbedding, careerEmbedding) : Double.NaN;
            double combined = Double.isNaN(rawSimilarity) ? score.matchScore()
                    : round(score.matchScore() * ruleWeight + rawSimilarity * 100.0 * semanticWeight, 1);
            Map<String, Object> rec = recommendation(career, score, combined, rawSimilarity, requirements);
            if (!semanticEnabled && sbert.isAvailable()) rec.put("semantic_status", "skipped for dashboard");
            recommendations.add(rec);
        }
        recommendations.sort(Comparator.<Map<String, Object>>comparingDouble(m -> number(m.get("match_score"), 0)).reversed()
                .thenComparing(Comparator.comparingDouble((Map<String, Object> m) -> number(m.get("required_skill_match"), 0)).reversed())
                .thenComparing(m -> Objects.toString(m.get("career_name"), "")));
        for (int i = 0; i < recommendations.size(); i++) recommendations.get(i).put("rank", i + 1);
        if (semanticEnabled || !sbert.isAvailable()) persist(userId, recommendations, userText, topK);
        List<Map<String, Object>> top = recommendations.stream().limit(Math.max(1, topK)).toList();
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("success", true);
        result.put("user_id", userId);
        result.put("candidate_skills", new ArrayList<>(candidate));
        result.put("skills_count", candidate.size());
        result.put("recommendations", top);
        result.put("all_matches", recommendations);
        result.put("matches", top);
        result.put("semantic_available", semanticEnabled && sbert.isAvailable());
        result.put("semantic_status", semanticEnabled ? sbert.getStatus() : "skipped for dashboard");
        result.put("model_name", sbert.getModelName());
        result.put("model_version", "career-matcher-v1.0");
        result.put("matching_weights", Map.of("rule_based_weight", userEmbedding == null ? 1.0 : normalizedRuleWeight(), "semantic_weight", userEmbedding == null ? 0.0 : normalizedSemanticWeight()));
        return result;
    }

    public Map<String, Object> scoreSkills(List<String> candidateSkills, Map<String, Object> career) {
        Set<String> candidate = new TreeSet<>(String.CASE_INSENSITIVE_ORDER);
        for (String skill : candidateSkills == null ? List.<String>of() : candidateSkills) {
            String normalized = normalizer.normalizeSkill(skill);
            if (!normalized.isBlank()) candidate.add(normalized);
        }
        long id = number(career.getOrDefault("id", career.getOrDefault("career_id", 0)), 0);
        List<Map<String, Object>> requirements = careerSkills(id);
        List<Map<String, Object>> required = requirements.stream().filter(r -> number(r.get("is_required"), 1) == 1).toList();
        List<Map<String, Object>> preferred = requirements.stream().filter(r -> number(r.get("is_required"), 1) == 0).toList();
        Score score = score(candidate, required, preferred);
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("career_id", id); result.put("career_name", career.get("career_name"));
        result.put("match_score", score.matchScore()); result.put("final_score", round(score.matchScore() / 100.0, 4));
        result.put("required_skill_match", score.requiredPercent()); result.put("preferred_skill_match", score.preferredPercent());
        result.put("matched_required_skills", score.matchedRequired()); result.put("missing_required_skills", score.missingRequired());
        result.put("matched_preferred_skills", score.matchedPreferred()); result.put("missing_preferred_skills", score.missingPreferred());
        result.put("matched_skills", score.matched()); result.put("missing_skills", score.missing());
        result.put("matched_skills_count", score.matched().size()); result.put("missing_skills_count", score.missing().size());
        result.put("rule_based_score", score.matchScore()); result.put("semantic_available", sbert.isAvailable());
        return result;
    }

    private Score score(Set<String> candidate, List<Map<String, Object>> required, List<Map<String, Object>> preferred) {
        List<Map<String, Object>> matchedReq = new ArrayList<>(), missingReq = new ArrayList<>();
        List<Map<String, Object>> matchedPref = new ArrayList<>(), missingPref = new ArrayList<>();
        classify(candidate, required, matchedReq, missingReq);
        classify(candidate, preferred, matchedPref, missingPref);
        double requiredPercent = required.isEmpty() ? 0 : round((double) matchedReq.size() / required.size() * 100, 1);
        double preferredPercent = preferred.isEmpty() ? 0 : round((double) matchedPref.size() / preferred.size() * 100, 1);
        double score = weightedCoverage(requiredPercent, preferredPercent, !required.isEmpty(), !preferred.isEmpty());
        List<Map<String, Object>> matched = new ArrayList<>(matchedReq); matched.addAll(matchedPref);
        List<Map<String, Object>> missing = new ArrayList<>(missingReq); missing.addAll(missingPref);
        return new Score(round(Math.max(0, Math.min(100, score)), 1), requiredPercent, preferredPercent,
                names(matchedReq), names(missingReq), names(matchedPref), names(missingPref), matched, missing);
    }

    static double weightedCoverage(double requiredPercent, double preferredPercent, boolean hasRequired, boolean hasPreferred) {
        if (hasRequired && hasPreferred) return requiredPercent * 0.80 + preferredPercent * 0.20;
        if (hasRequired) return requiredPercent;
        if (hasPreferred) return preferredPercent;
        return 0.0;
    }

    private void classify(Set<String> candidate, List<Map<String, Object>> requirements,
                          List<Map<String, Object>> matched, List<Map<String, Object>> missing) {
        for (Map<String, Object> requirement : requirements) {
            String name = normalizer.normalizeSkill(Objects.toString(requirement.get("skill_name"), ""));
            if (candidate.contains(name)) matched.add(requirement); else missing.add(requirement);
        }
    }

    private Map<String, Object> recommendation(Map<String, Object> career, Score score, double combined,
                                               double rawSimilarity, List<Map<String, Object>> requirements) {
        Map<String, Object> rec = new LinkedHashMap<>();
        rec.put("career_id", career.get("id")); rec.put("career_name", career.get("career_name"));
        rec.put("category", career.get("category")); rec.put("short_description", career.get("short_description"));
        rec.put("demand_level", career.get("demand_level")); rec.put("growth_level", career.get("growth_level"));
        rec.put("match_score", round(combined, 1)); rec.put("combined_score", round(combined, 1));
        rec.put("compatibility_score", round(combined, 1)); rec.put("final_score", round(combined / 100.0, 4));
        rec.put("rule_based_score", score.matchScore()); rec.put("weighted_skill_score", score.matchScore());
        rec.put("required_skill_match", score.requiredPercent()); rec.put("preferred_skill_match", score.preferredPercent());
        rec.put("matched_required_skills", score.matchedRequired()); rec.put("missing_required_skills", score.missingRequired());
        rec.put("matched_preferred_skills", score.matchedPreferred()); rec.put("missing_preferred_skills", score.missingPreferred());
        rec.put("matched_skills", score.matched()); rec.put("missing_skills", score.missing());
        rec.put("matched_skills_count", score.matched().size()); rec.put("missing_skills_count", score.missing().size());
        rec.put("semantic_available", !Double.isNaN(rawSimilarity));
        if (Double.isNaN(rawSimilarity)) {
            rec.put("semantic_score", null); rec.put("sbert_similarity", null); rec.put("raw_semantic_similarity", null);
            rec.put("tfidf_similarity", 0.0); rec.put("semantic_status", sbert.getStatus());
        } else {
            rec.put("semantic_score", round(rawSimilarity * 100, 1)); rec.put("sbert_similarity", round(rawSimilarity, 4));
            rec.put("raw_semantic_similarity", round(rawSimilarity, 4)); rec.put("tfidf_similarity", 0.0);
        }
        rec.put("match_label", matchLabel(combined));
        rec.put("explanation", Map.of("match_label", matchLabel(combined), "summary", explanation(combined, score)));
        rec.put("required_skills", requirements.stream().filter(s -> number(s.get("is_required"), 1) == 1).toList());
        rec.put("preferred_skills", requirements.stream().filter(s -> number(s.get("is_required"), 1) == 0).toList());
        return rec;
    }

    private Map<Long, List<Map<String, Object>>> allActiveCareerSkills() {
        List<Map<String, Object>> rows = sql.list(
                "SELECT cs.*,s.name AS skill_name,s.category AS skill_category FROM career_skills cs "
                        + "JOIN skills s ON s.id=cs.skill_id JOIN careers c ON c.id=cs.career_id "
                        + "WHERE c.is_active=1 ORDER BY cs.career_id,cs.is_required DESC,cs.importance DESC,s.name");
        Map<Long, List<Map<String, Object>>> grouped = new HashMap<>();
        for (Map<String, Object> row : rows) {
            long careerId = number(row.get("career_id"), 0);
            grouped.computeIfAbsent(careerId, k -> new ArrayList<>()).add(row);
        }
        return grouped;
    }

    private void persist(long userId, List<Map<String, Object>> recommendations, String profileText, int topK) {
        if (recommendations == null || recommendations.isEmpty()) {
            return;
        }
        String hash = sha256(profileText);
        List<Object[]> batch = new ArrayList<>(recommendations.size());
        for (Map<String, Object> rec : recommendations) {
            boolean semantic = Boolean.TRUE.equals(rec.get("semantic_available"));
            batch.add(new Object[]{
                    userId, rec.get("career_id"), rec.get("match_score"), rec.get("weighted_skill_score"),
                    semantic ? rec.get("sbert_similarity") : 0.0, rec.get("tfidf_similarity"),
                    rec.get("matched_skills_count"), rec.get("missing_skills_count"),
                    rec.get("rank"), hash, "career-matcher-v1.0"
            });
        }
        sql.batchUpdate(
                "INSERT INTO recommendations (user_id,career_id,match_score,weighted_skill_score,sbert_similarity,tfidf_similarity,matched_skills_count,missing_skills_count,recommendation_rank,input_profile_hash,model_version) VALUES (?,?,?,?,?,?,?,?,?,?,?) "
                        + "ON DUPLICATE KEY UPDATE match_score=VALUES(match_score),weighted_skill_score=VALUES(weighted_skill_score),sbert_similarity=VALUES(sbert_similarity),tfidf_similarity=VALUES(tfidf_similarity),matched_skills_count=VALUES(matched_skills_count),missing_skills_count=VALUES(missing_skills_count),recommendation_rank=VALUES(recommendation_rank),input_profile_hash=VALUES(input_profile_hash),model_version=VALUES(model_version),created_at=CURRENT_TIMESTAMP",
                batch);
    }

    private String buildUserText(List<Map<String, Object>> skills, Map<String, Object> profile, String resume) {
        List<String> parts = new ArrayList<>();
        if (resume != null && !resume.isBlank()) {
            String sanitized = sanitizePii(resume);
            parts.add(sanitized.substring(0, Math.min(1500, sanitized.length())));
        }
        if (profile != null) {
            add(parts, "Career Objective", profile.get("career_goal")); add(parts, "Education", profile.get("degree"));
            add(parts, "Professional Experience", profile.get("experience_years") == null ? null : profile.get("experience_years") + " years");
            add(parts, "Professional Summary", sanitizePii(Objects.toString(profile.get("bio"), "")));
        }
        List<String> names = skills.stream().map(s -> normalizer.normalizeSkill(Objects.toString(s.get("skill_name"), ""))).distinct().sorted().toList();
        if (!names.isEmpty()) parts.add("Competencies and Verified Skills: " + String.join(", ", names) + ".");
        return String.join(" ", parts).trim();
    }

    private String buildCareerText(Map<String, Object> career, List<Map<String, Object>> requirements) {
        List<String> parts = new ArrayList<>();
        parts.add("Career Role: " + career.get("career_name") + ".");
        add(parts, "Field", career.get("category"));
        String shortDesc = Objects.toString(career.get("short_description"), "");
        if (!shortDesc.isBlank()) parts.add(shortDesc.replaceAll("\\.$", ""));
        String detailed = Objects.toString(career.get("detailed_description"), "");
        if (!detailed.isBlank() && !detailed.equals(shortDesc)) parts.add("Responsibilities: " + detailed.substring(0, Math.min(600, detailed.length())).replaceAll("\\.$", "") + ".");
        List<String> required = requirements.stream().filter(s -> number(s.get("is_required"), 1) == 1).map(s -> Objects.toString(s.get("skill_name"), "")).toList();
        List<String> preferred = requirements.stream().filter(s -> number(s.get("is_required"), 1) == 0).map(s -> Objects.toString(s.get("skill_name"), "")).toList();
        if (!required.isEmpty()) parts.add("Required Technical Skills: " + String.join(", ", required) + ".");
        if (!preferred.isEmpty()) parts.add("Preferred Skills: " + String.join(", ", preferred) + ".");
        add(parts, "Education Requirement", career.get("education_requirement"));
        add(parts, "Experience Requirement", career.get("experience_requirement"));
        return String.join(" ", parts);
    }

    private void add(List<String> values, String label, Object value) {
        if (value != null && !Objects.toString(value, "").isBlank()) values.add(label + ": " + value + ".");
    }

    private String sanitizePii(String value) {
        return value.replaceAll("[\\w.+-]+@[\\w.-]+\\.[A-Za-z]{2,}", "")
                .replaceAll("(\\+?\\d{1,3}[-.\\s]?)?\\(?\\d{3}\\)?[-.\\s]?\\d{3}[-.\\s]?\\d{4}", "")
                .replaceAll("\\s+", " ").trim();
    }

    private List<String> names(List<Map<String, Object>> items) { return items.stream().map(s -> Objects.toString(s.get("skill_name"), "")).toList(); }
    private int number(Object value, int fallback) { if (value instanceof Boolean b) return b ? 1 : 0; if (value instanceof Number n) return n.intValue(); try { return Integer.parseInt(Objects.toString(value)); } catch (RuntimeException e) { return fallback; } }
    private double normalizedRuleWeight() { double sum = properties.getMatching().getRuleWeight() + properties.getMatching().getSemanticWeight(); return sum <= 0 ? 0.70 : properties.getMatching().getRuleWeight() / sum; }
    private double normalizedSemanticWeight() { double sum = properties.getMatching().getRuleWeight() + properties.getMatching().getSemanticWeight(); return sum <= 0 ? 0.30 : properties.getMatching().getSemanticWeight() / sum; }
    private double round(double value, int places) { double scale = Math.pow(10, places); return Math.round(value * scale) / scale; }
    private String matchLabel(double value) { return value >= 80 ? "Excellent Match" : value >= 65 ? "Strong Match" : value >= 45 ? "Moderate Match" : "Emerging Match"; }
    private String explanation(double score, Score s) { return String.format(Locale.ROOT, "%.1f%% compatibility with %d matching and %d missing career skills.", score, s.matched().size(), s.missing().size()); }
    private String sha256(String value) {
        try { return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8))); }
        catch (Exception e) { return ""; }
    }

    private record Score(double matchScore, double requiredPercent, double preferredPercent,
                         List<String> matchedRequired, List<String> missingRequired,
                         List<String> matchedPreferred, List<String> missingPreferred,
                         List<Map<String, Object>> matched, List<Map<String, Object>> missing) { }
}
