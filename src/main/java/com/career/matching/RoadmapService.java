package com.career.matching;

import com.career.nlp.SkillNormalizer;
import com.career.repository.SqlAccess;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.io.InputStream;
import java.util.*;

@Service
public class RoadmapService {
    private static final List<Stage> STAGES = List.of(
            new Stage(1, "STAGE 1 — FOUNDATIONS & PREREQUISITES", "Foundations & Prerequisites", List.of("Foundations", "Programming", "Core Programming", "Database", "Tools", "Networking", "Professional Skills", "Quality Assurance")),
            new Stage(2, "STAGE 2 — FRAMEWORKS & CORE TECHNOLOGIES", "Frameworks & Core Technologies", List.of("Core Technologies & Frameworks", "Framework", "Web Development", "Mobile Development", "AI & Data Science", "Business Intelligence")),
            new Stage(3, "STAGE 3 — ADVANCED ARCHITECTURE, APIS & SPECIALIZATION", "Advanced Architecture & APIs", List.of("Advanced Development & APIs", "API Development", "Architecture", "Security", "Data Science")),
            new Stage(4, "STAGE 4 — DEPLOYMENT, DEVOPS & CLOUD", "Deployment, DevOps & Cloud", List.of("Deployment & DevOps", "DevOps", "Cloud Computing"))
    );
    private final SqlAccess sql;
    private final SkillGapService gaps;
    private final SkillNormalizer normalizer;
    private final ObjectMapper objectMapper;
    private volatile Map<String, Map<String, Object>> knowledge = Map.of();

    public RoadmapService(SqlAccess sql, SkillGapService gaps, SkillNormalizer normalizer, ObjectMapper objectMapper) {
        this.sql = sql; this.gaps = gaps; this.normalizer = normalizer; this.objectMapper = objectMapper;
    }

    @Transactional
    public Map<String, Object> generate(long userId, long careerId) {
        Map<String, Object> career = sql.one("SELECT * FROM careers WHERE id=?", careerId);
        if (career == null) return error(careerId);
        String careerName = Objects.toString(career.get("career_name"), "Target Role");
        String title = "Personalized Learning Roadmap for " + careerName;
        Map<String, Integer> candidate = gaps.getCandidateLevels(userId);
        List<Map<String, Object>> requirements = sql.list("SELECT cs.*,s.name AS skill_name,s.category AS skill_category FROM career_skills cs JOIN skills s ON s.id=cs.skill_id WHERE cs.career_id=? ORDER BY cs.importance DESC,s.name", careerId);
        List<Map<String, Object>> items = new ArrayList<>();
        Set<String> seen = new HashSet<>();
        for (Map<String, Object> req : requirements) {
            String rawName = Objects.toString(req.get("skill_name"), "").trim();
            String normalized = normalizer.normalizeSkill(rawName);
            String key = normalizer.fold(normalized);
            if (key.isBlank() || !seen.add(key)) continue;
            int userLevel = candidate.getOrDefault(key, 0);
            int minLevel = level(req.get("minimum_level"));
            if (userLevel >= minLevel) continue;
            Map<String, Object> meta = metadata(rawName);
            Stage stage = determineStage(meta);
            List<String> prerequisites = strings(meta.get("prerequisites")).stream().map(normalizer::normalizeSkill).filter(s -> !s.isBlank()).toList();
            List<String> satisfied = prerequisites.stream().filter(p -> candidate.getOrDefault(normalizer.fold(p), 0) >= 1).toList();
            List<String> pending = prerequisites.stream().filter(p -> !satisfied.contains(p)).toList();
            boolean required = number(req.get("is_required"), 1) == 1;
            int importance = number(req.get("importance"), 3);
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("skill_id", req.get("skill_id")); item.put("skill_name", Objects.toString(meta.getOrDefault("skill_name", rawName)));
            item.put("normalized_name", key); item.put("skill_category", Objects.toString(meta.getOrDefault("category", req.get("skill_category"))));
            item.put("is_required", required); item.put("priority", required ? "HIGH" : "MEDIUM"); item.put("priority_badge", required ? "HIGH" : "MEDIUM");
            item.put("reason", (required ? "Required core skill for " : "Preferred/recommended skill for ") + careerName);
            item.put("importance", importance); item.put("target_level", Objects.toString(req.get("minimum_level"), "Intermediate"));
            item.put("user_num_level", userLevel); item.put("req_num_level", minLevel);
            item.put("status", userLevel > 0 ? "In Progress" : "Not Started");
            item.put("prerequisites", prerequisites); item.put("prerequisites_satisfied", satisfied); item.put("prerequisites_pending", pending);
            item.put("prerequisites_str", String.join(", ", prerequisites));
            item.put("stage_number", stage.number()); item.put("stage_name", stage.name()); item.put("phase_name", stage.name());
            item.put("estimated_effort", meta.getOrDefault("estimated_effort", "Self-paced"));
            item.put("estimated_hours", number(meta.get("estimated_hours"), 10));
            item.put("description", meta.getOrDefault("description", "Learning guidance for this skill is not yet available."));
            item.put("topics", meta.getOrDefault("topics", List.of())); item.put("practice", meta.getOrDefault("practice", ""));
            item.put("has_guidance", Boolean.TRUE.equals(meta.getOrDefault("has_guidance", false)));
            item.put("resources", resources(number(req.get("skill_id"), 0)));
            items.add(item);
        }
        if (items.isEmpty()) {
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("career_id", careerId);
            result.put("career_name", careerName);
            result.put("title", title);
            result.put("total_skills", 0);
            result.put("completed_skills", 0);
            result.put("completion_percentage", 100.0);
            result.put("estimated_duration_weeks", 0);
            result.put("phases", List.of());
            result.put("stages", List.of());
            result.put("nodes", List.of());
            result.put("notice", "You already possess all required and preferred skills for " + careerName + "! No further learning roadmap required.");
            return result;
        }
        List<Map<String, Object>> ordered = topologicalOrder(items);
        Long roadmapId = persist(userId, careerId, title, ordered);
        Map<Long, Map<String, Object>> stored = storedNodes(roadmapId);
        for (Map<String, Object> node : ordered) {
            Map<String, Object> saved = stored.get(number(node.get("skill_id"), 0));
            if (saved != null) { node.put("id", saved.get("id")); node.put("status", saved.get("status")); }
        }
        Map<Integer, List<Map<String, Object>>> grouped = new TreeMap<>();
        for (Map<String, Object> node : ordered) grouped.computeIfAbsent(number(node.get("stage_number"), 1), ignored -> new ArrayList<>()).add(node);
        List<Map<String, Object>> phases = new ArrayList<>();
        for (Stage stage : STAGES) {
            List<Map<String, Object>> stageNodes = grouped.getOrDefault(stage.number(), List.of());
            if (stageNodes.isEmpty()) continue;
            Map<String, Object> phase = new LinkedHashMap<>();
            phase.put("stage_number", stage.number()); phase.put("stage_name", stage.name()); phase.put("short_name", stage.shortName()); phase.put("nodes", stageNodes);
            phases.add(phase);
        }
        List<Map<String, Object>> allNodes = ordered;
        int completed = (int) allNodes.stream().filter(n -> "Completed".equals(n.get("status"))).count();
        int inProgress = (int) allNodes.stream().filter(n -> "In Progress".equals(n.get("status"))).count();
        double completion = allNodes.isEmpty() ? 100.0 : round((double) completed / allNodes.size() * 100, 2);
        int totalHours = allNodes.stream().mapToInt(n -> number(n.get("estimated_hours"), 0)).sum();
        int weeks = allNodes.isEmpty() ? 0 : Math.max(1, (int) Math.ceil(totalHours / 10.0));
        sql.update("UPDATE roadmaps SET total_skills=?,completed_skills=?,completion_percentage=?,estimated_duration_weeks=? WHERE id=?",
                allNodes.size(), completed, completion, weeks, roadmapId);

        Map<String, Object> result = new LinkedHashMap<>();
        result.put("roadmap_id", roadmapId); result.put("career_id", careerId); result.put("career_name", careerName); result.put("title", title);
        result.put("total_skills", allNodes.size()); result.put("completed_skills", completed); result.put("in_progress_skills", inProgress);
        result.put("completion_percentage", completion); result.put("estimated_duration_weeks", weeks); result.put("phases", phases); result.put("nodes", allNodes);
        return result;
    }

    @Transactional
    public boolean updateNodeStatus(long userId, long nodeId, String status) {
        if (!Set.of("Not Started", "In Progress", "Completed").contains(status)) return false;
        Map<String, Object> row = sql.one("SELECT n.id,n.roadmap_id FROM roadmap_nodes n JOIN roadmaps r ON r.id=n.roadmap_id WHERE n.id=? AND r.user_id=?", nodeId, userId);
        if (row == null) return false;
        long roadmapId = number(row.get("roadmap_id"), 0);
        sql.update("UPDATE roadmap_nodes SET status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?", status, nodeId);
        long total = sql.count("SELECT COUNT(*) FROM roadmap_nodes WHERE roadmap_id=?", roadmapId);
        long completed = sql.count("SELECT COUNT(*) FROM roadmap_nodes WHERE roadmap_id=? AND status='Completed'", roadmapId);
        double percentage = total == 0 ? 100 : round((double) completed / total * 100, 2);
        sql.update("UPDATE roadmaps SET total_skills=?,completed_skills=?,completion_percentage=?,updated_at=CURRENT_TIMESTAMP WHERE id=?", total, completed, percentage, roadmapId);
        return true;
    }

    public List<Map<String, Object>> history(long userId) {
        return sql.list("SELECT r.*,c.career_name,c.category FROM roadmaps r JOIN careers c ON c.id=r.career_id WHERE r.user_id=? ORDER BY r.updated_at DESC", userId);
    }

    private Long persist(long userId, long careerId, String title, List<Map<String, Object>> nodes) {
        sql.update("INSERT INTO roadmaps (user_id,career_id,title,total_skills,completed_skills,completion_percentage,estimated_duration_weeks) VALUES (?,?,?,0,0,0,4) "
                        + "ON DUPLICATE KEY UPDATE title=VALUES(title),updated_at=CURRENT_TIMESTAMP", userId, careerId, title);
        long roadmapId = number(sql.one("SELECT id FROM roadmaps WHERE user_id=? AND career_id=?", userId, careerId).get("id"), 0);
        Map<Long, Map<String, Object>> prior = storedNodes(roadmapId);
        sql.update("DELETE FROM roadmap_nodes WHERE roadmap_id=?", roadmapId);
        int step = 1;
        for (Map<String, Object> node : nodes) {
            long skillId = number(node.get("skill_id"), 0);
            Map<String, Object> old = prior.get(skillId);
            String status = old == null ? Objects.toString(node.get("status"), "Not Started") : Objects.toString(old.get("status"), "Not Started");
            sql.update("INSERT INTO roadmap_nodes (roadmap_id,skill_id,step_number,phase_name,target_level,estimated_hours,status,prerequisite_skill_ids) VALUES (?,?,?,?,?,?,?,?)",
                    roadmapId, skillId, step++, node.get("phase_name"), node.get("target_level"), node.get("estimated_hours"), status,
                    Objects.toString(node.get("prerequisites_str"), ""));
        }
        return roadmapId;
    }

    private Map<Long, Map<String, Object>> storedNodes(long roadmapId) {
        if (roadmapId <= 0) return Map.of();
        Map<Long, Map<String, Object>> result = new HashMap<>();
        for (Map<String, Object> row : sql.list("SELECT id,skill_id,status,step_number,phase_name FROM roadmap_nodes WHERE roadmap_id=?", roadmapId)) {
            result.put((long) number(row.get("skill_id"), 0), row);
        }
        return result;
    }

    private List<Map<String, Object>> topologicalOrder(List<Map<String, Object>> items) {
        Map<String, Map<String, Object>> byName = new HashMap<>();
        for (Map<String, Object> item : items) byName.put(Objects.toString(item.get("normalized_name")), item);
        Map<String, Integer> inDegree = new HashMap<>();
        Map<String, List<String>> edges = new HashMap<>();
        byName.keySet().forEach(name -> inDegree.put(name, 0));
        for (Map.Entry<String, Map<String, Object>> entry : byName.entrySet()) {
            for (String prerequisite : strings(entry.getValue().get("prerequisites"))) {
                String key = normalizer.fold(normalizer.normalizeSkill(prerequisite));
                if (byName.containsKey(key) && !key.equals(entry.getKey())) {
                    edges.computeIfAbsent(key, ignored -> new ArrayList<>()).add(entry.getKey());
                    inDegree.merge(entry.getKey(), 1, Integer::sum);
                }
            }
        }
        Comparator<String> priority = Comparator.comparingInt((String key) -> number(byName.get(key).get("stage_number"), 1))
                .thenComparingInt(key -> Boolean.TRUE.equals(byName.get(key).get("is_required")) ? 0 : 1)
                .thenComparingInt(key -> -number(byName.get(key).get("importance"), 3)).thenComparing(String::compareTo);
        PriorityQueue<String> ready = new PriorityQueue<>(priority);
        inDegree.forEach((name, degree) -> { if (degree == 0) ready.add(name); });
        List<Map<String, Object>> ordered = new ArrayList<>();
        Set<String> used = new HashSet<>();
        while (!ready.isEmpty()) {
            String current = ready.remove();
            ordered.add(byName.get(current)); used.add(current);
            for (String neighbor : edges.getOrDefault(current, List.of())) if (inDegree.merge(neighbor, -1, Integer::sum) == 0) ready.add(neighbor);
        }
        byName.keySet().stream().filter(key -> !used.contains(key)).sorted(priority).forEach(key -> ordered.add(byName.get(key)));
        return ordered;
    }

    private Stage determineStage(Map<String, Object> meta) {
        String stage = Objects.toString(meta.get("stage"), "").trim().toLowerCase(Locale.ROOT);
        String category = Objects.toString(meta.get("category"), "").trim().toLowerCase(Locale.ROOT);
        for (Stage def : STAGES) if (stage.contains(def.keywords().get(0).toLowerCase(Locale.ROOT)) || def.name().toLowerCase(Locale.ROOT).contains(stage)) return def;
        for (Stage def : STAGES) if (def.keywords().stream().anyMatch(k -> k.equalsIgnoreCase(category))) return def;
        return STAGES.get(0);
    }

    private Map<String, Object> metadata(String skill) {
        if (knowledge.isEmpty()) loadKnowledge();
        String key = normalizer.fold(normalizer.normalizeSkill(skill));
        Map<String, Object> metadata = knowledge.get(key);
        if (metadata != null) return metadata;
        Map<String, Object> fallback = new LinkedHashMap<>();
        fallback.put("skill_name", skill); fallback.put("category", "Technical"); fallback.put("prerequisites", List.of());
        fallback.put("stage", "Foundations"); fallback.put("estimated_effort", "Self-paced"); fallback.put("estimated_hours", 10);
        fallback.put("description", "Learning guidance for this skill is not yet available."); fallback.put("topics", List.of());
        fallback.put("practice", ""); fallback.put("has_guidance", false);
        return fallback;
    }

    private synchronized void loadKnowledge() {
        if (!knowledge.isEmpty()) return;
        try (InputStream input = new ClassPathResource("dataset/learning_knowledge_base.json").getInputStream()) {
            Map<String, Map<String, Object>> data = objectMapper.readValue(input, new TypeReference<>() { });
            Map<String, Map<String, Object>> normalized = new HashMap<>();
            data.forEach((key, value) -> normalized.put(normalizer.fold(key), value));
            knowledge = Map.copyOf(normalized);
        } catch (Exception e) {
            knowledge = Map.of();
        }
    }

    private List<Map<String, Object>> resources(long skillId) {
        return sql.list("SELECT id,title,resource_type,url,platform,difficulty,estimated_hours FROM learning_resources WHERE skill_id=? ORDER BY difficulty,title", skillId);
    }
    private Map<String, Object> error(long careerId) {
        Map<String, Object> result = new LinkedHashMap<>(); result.put("error", "Career role not found"); result.put("career_id", careerId);
        result.put("career_name", "Unknown Career"); result.put("total_skills", 0); result.put("completed_skills", 0);
        result.put("completion_percentage", 0.0); result.put("phases", List.of()); result.put("nodes", List.of()); return result;
    }
    private int level(Object value) { return switch (Objects.toString(value, "Intermediate").toLowerCase(Locale.ROOT)) { case "beginner" -> 1; case "intermediate" -> 2; case "advanced" -> 3; case "expert" -> 4; default -> 2; }; }
    private int number(Object value, int fallback) { if (value instanceof Boolean b) return b ? 1 : 0; if (value instanceof Number n) return n.intValue(); try { return Integer.parseInt(Objects.toString(value)); } catch (RuntimeException e) { return fallback; } }
    private double round(double value, int places) { double scale = Math.pow(10, places); return Math.round(value * scale) / scale; }
    private List<String> strings(Object value) {
        if (value instanceof List<?> list) return list.stream().map(Object::toString).toList();
        return List.of();
    }
    private record Stage(int number, String name, String shortName, List<String> keywords) { }
}
