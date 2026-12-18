package com.career.matching;

import com.career.nlp.SkillNormalizer;
import com.career.repository.SqlAccess;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.*;

@Service
public class SkillGapService {
    private static final Map<String, Integer> LEVELS = Map.of("none", 0, "beginner", 1, "intermediate", 2, "advanced", 3, "expert", 4);
    private static final Map<Integer, String> LEVEL_NAMES = Map.of(0, "None", 1, "Beginner", 2, "Intermediate", 3, "Advanced", 4, "Expert");
    private static final Map<String, Double> SEVERITY_MULTIPLIER = Map.of("CRITICAL", 2.5, "HIGH", 2.0, "MEDIUM", 1.5, "LOW", 1.0);
    private final SqlAccess sql;
    private final SkillNormalizer normalizer;

    public SkillGapService(SqlAccess sql, SkillNormalizer normalizer) { this.sql = sql; this.normalizer = normalizer; }

    @Transactional
    public Map<String, Object> analyze(long userId, long careerId) {
        Map<String, Object> career = sql.one("SELECT id,career_name,category,short_description FROM careers WHERE id=?", careerId);
        if (career == null) return Map.of("error", "Career role not found", "career_name", "Unknown Career", "skill_coverage", 0.0, "gap_percentage", 100.0, "total_required_skills", 0);
        Map<String, Integer> candidateLevels = getCandidateLevels(userId);
        List<Map<String, Object>> requirements = sql.list("SELECT cs.skill_id,cs.importance,cs.minimum_level,cs.skill_type,cs.is_required,s.name AS skill_name,s.category AS skill_category FROM career_skills cs JOIN skills s ON s.id=cs.skill_id WHERE cs.career_id=? ORDER BY cs.is_required DESC,cs.importance DESC,s.name", careerId);
        if (requirements.isEmpty()) {
            Map<String, Object> empty = new LinkedHashMap<>();
            empty.putAll(career); empty.put("skill_coverage", candidateLevels.isEmpty() ? 0.0 : 100.0);
            empty.put("gap_percentage", candidateLevels.isEmpty() ? 100.0 : 0.0);
            empty.put("matched_count", 0); empty.put("partial_count", 0); empty.put("missing_count", 0);
            empty.put("total_required_skills", 0); empty.put("matched_skills", List.of()); empty.put("partial_skills", List.of());
            empty.put("missing_skills", List.of()); empty.put("priority_gaps", List.of());
            empty.put("notice", "This career has no defined skill requirements.");
            return empty;
        }

        double totalWeight = 0, matchedWeight = 0;
        List<Map<String, Object>> matched = new ArrayList<>(), partial = new ArrayList<>(), missing = new ArrayList<>(), gaps = new ArrayList<>();
        List<Map<String, Object>> persistenceRows = new ArrayList<>();
        for (Map<String, Object> req : requirements) {
            long skillId = number(req.get("skill_id"), 0);
            String skillName = Objects.toString(req.get("skill_name"), "");
            int importance = number(req.get("importance"), 3);
            int requiredLevel = level(req.get("minimum_level"));
            int userLevel = candidateLevels.getOrDefault(normalizer.fold(skillName), 0);
            double proficiency;
            String state;
            if (userLevel >= requiredLevel) { proficiency = 1.0; state = "Matched"; }
            else if (userLevel > 0) { proficiency = (double) userLevel / Math.max(1, requiredLevel); state = "Partial"; }
            else { proficiency = 0.0; state = "Missing"; }
            double proficiencyGap = round(1.0 - proficiency, 2);
            totalWeight += importance;
            matchedWeight += importance * proficiency;
            String severity = severity(state, importance);
            double priority = round(importance * proficiencyGap * SEVERITY_MULTIPLIER.getOrDefault(severity, 1.0), 2);
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("skill_id", skillId); item.put("skill_name", skillName); item.put("skill_category", req.get("skill_category"));
            item.put("skill_type", req.get("skill_type")); item.put("importance", importance); item.put("user_level", LEVEL_NAMES.get(userLevel));
            item.put("required_level", LEVEL_NAMES.get(requiredLevel)); item.put("user_num_level", userLevel); item.put("req_num_level", requiredLevel);
            item.put("proficiency_match", round(proficiency * 100, 1)); item.put("proficiency_gap", round(proficiencyGap * 100, 1));
            item.put("status", state); item.put("severity", severity); item.put("priority_score", priority);
            if ("Partial".equals(state)) item.put("advice", "Improve " + skillName + " proficiency from " + LEVEL_NAMES.get(userLevel) + " to " + LEVEL_NAMES.get(requiredLevel) + ".");
            if ("Missing".equals(state)) item.put("reason", severity.substring(0, 1) + severity.substring(1).toLowerCase(Locale.ROOT) + " skill required for " + career.get("career_name") + " currently missing from candidate profile.");
            if ("Matched".equals(state)) matched.add(item);
            else if ("Partial".equals(state)) { partial.add(item); gaps.add(item); }
            else { missing.add(item); gaps.add(item); }
            Map<String, Object> stored = new LinkedHashMap<>();
            stored.put("skill_id", skillId); stored.put("status", state); stored.put("user_level", LEVEL_NAMES.get(userLevel));
            stored.put("required_level", LEVEL_NAMES.get(requiredLevel)); stored.put("importance", importance);
            stored.put("proficiency_gap", round(proficiencyGap * 100, 2)); stored.put("priority_score", priority); stored.put("severity", severity);
            persistenceRows.add(stored);
        }
        gaps.sort(priorityOrder()); missing.sort(priorityOrder()); partial.sort(priorityOrder());
        double coverage = round(totalWeight <= 0 ? 0 : matchedWeight / totalWeight * 100, 2);
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("career_id", careerId); result.put("career_name", career.get("career_name")); result.put("category", career.get("category"));
        result.put("short_description", career.get("short_description")); result.put("skill_coverage", coverage);
        result.put("overall_readiness_score", coverage); result.put("readiness_label", coverage >= 75 ? "High Readiness" : coverage >= 50 ? "Moderate Readiness" : "Low Readiness");
        result.put("gap_percentage", round(Math.max(0, 100 - coverage), 2)); result.put("matched_count", matched.size());
        result.put("partial_count", partial.size()); result.put("missing_count", missing.size());
        result.put("total_required_skills", requirements.size()); result.put("matched_skills", matched);
        result.put("partial_skills", partial); result.put("missing_skills", missing); result.put("priority_gaps", gaps);
        save(userId, careerId, result, persistenceRows);
        return result;
    }

    public Map<String, Integer> getCandidateLevels(long userId) {
        Map<String, Integer> levels = new HashMap<>();
        for (Map<String, Object> row : sql.list("SELECT s.name AS skill_name,us.skill_level FROM user_skills us JOIN skills s ON s.id=us.skill_id WHERE us.user_id=?", userId)) {
            String key = normalizer.fold(normalizer.normalizeSkill(Objects.toString(row.get("skill_name"), "")));
            if (!key.isBlank()) levels.merge(key, level(row.get("skill_level")), Math::max);
        }
        return levels;
    }

    public List<Map<String, Object>> history(long userId) {
        return sql.list("SELECT a.*,c.career_name,c.category FROM skill_gap_analysis a JOIN careers c ON c.id=a.career_id WHERE a.user_id=? ORDER BY a.analyzed_at DESC", userId);
    }

    private void save(long userId, long careerId, Map<String, Object> result, List<Map<String, Object>> details) {
        sql.update("INSERT INTO skill_gap_analysis (user_id,career_id,skill_coverage,gap_percentage,matched_count,partial_count,missing_count,total_required_skills) VALUES (?,?,?,?,?,?,?,?) "
                        + "ON DUPLICATE KEY UPDATE skill_coverage=VALUES(skill_coverage),gap_percentage=VALUES(gap_percentage),matched_count=VALUES(matched_count),partial_count=VALUES(partial_count),missing_count=VALUES(missing_count),total_required_skills=VALUES(total_required_skills),analyzed_at=CURRENT_TIMESTAMP",
                userId, careerId, result.get("skill_coverage"), result.get("gap_percentage"), result.get("matched_count"), result.get("partial_count"), result.get("missing_count"), result.get("total_required_skills"));
        Map<String, Object> row = sql.one("SELECT id FROM skill_gap_analysis WHERE user_id=? AND career_id=?", userId, careerId);
        if (row == null) return;
        long analysisId = number(row.get("id"), 0);
        sql.update("DELETE FROM skill_gaps WHERE analysis_id=?", analysisId);
        for (Map<String, Object> detail : details) {
            sql.update("INSERT INTO skill_gaps (analysis_id,user_id,career_id,skill_id,status,user_level,required_level,importance,proficiency_gap,priority_score,severity) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    analysisId, userId, careerId, detail.get("skill_id"), detail.get("status"), detail.get("user_level"), detail.get("required_level"),
                    detail.get("importance"), detail.get("proficiency_gap"), detail.get("priority_score"), detail.get("severity"));
        }
    }

    private String severity(String status, int importance) {
        if ("Missing".equals(status)) return importance >= 5 ? "CRITICAL" : importance >= 4 ? "HIGH" : importance == 3 ? "MEDIUM" : "LOW";
        if ("Partial".equals(status)) return importance >= 4 ? "HIGH" : importance == 3 ? "MEDIUM" : "LOW";
        return "LOW";
    }
    private int level(Object value) { return LEVELS.getOrDefault(Objects.toString(value, "Intermediate").trim().toLowerCase(Locale.ROOT), 2); }
    private int number(Object value, int fallback) { if (value instanceof Boolean b) return b ? 1 : 0; if (value instanceof Number n) return n.intValue(); try { return Integer.parseInt(Objects.toString(value)); } catch (RuntimeException e) { return fallback; } }
    private double round(double value, int places) { double scale = Math.pow(10, places); return Math.round(value * scale) / scale; }
    private Comparator<Map<String, Object>> priorityOrder() { return Comparator.<Map<String, Object>>comparingDouble(row -> number(row.get("priority_score"), 0)).reversed(); }
}
