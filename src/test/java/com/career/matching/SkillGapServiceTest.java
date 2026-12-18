package com.career.matching;

import com.career.nlp.SkillNormalizer;
import com.career.repository.SqlAccess;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.*;

class SkillGapServiceTest {
    private static final String CANDIDATE_QUERY = "SELECT s.name AS skill_name,us.skill_level FROM user_skills us JOIN skills s ON s.id=us.skill_id WHERE us.user_id=?";
    private static final String REQUIREMENTS_QUERY = "SELECT cs.skill_id,cs.importance,cs.minimum_level,cs.skill_type,cs.is_required,s.name AS skill_name,s.category AS skill_category FROM career_skills cs JOIN skills s ON s.id=cs.skill_id WHERE cs.career_id=? ORDER BY cs.is_required DESC,cs.importance DESC,s.name";

    @Test void classifiesMatchedPartialAndMissingSkillsUsingPythonLevelsAndWeights() {
        SqlAccess sql = mock(SqlAccess.class);
        SkillNormalizer normalizer = new SkillNormalizer(mock(SqlAccess.class));
        when(sql.one("SELECT id,career_name,category,short_description FROM careers WHERE id=?", 7L))
                .thenReturn(Map.of("id", 7L, "career_name", "Engineer", "category", "Technology", "short_description", "Role"));
        when(sql.list(CANDIDATE_QUERY, 11L)).thenReturn(List.of(
                Map.of("skill_name", "Core Java", "skill_level", "Beginner"),
                Map.of("skill_name", "Python", "skill_level", "Expert")));
        when(sql.list(REQUIREMENTS_QUERY, 7L)).thenReturn(List.of(
                requirement(1, "Java", 3, "Advanced"), requirement(2, "Python", 4, "Intermediate"), requirement(3, "SQL", 5, "Beginner")));
        when(sql.one("SELECT id FROM skill_gap_analysis WHERE user_id=? AND career_id=?", 11L, 7L)).thenReturn(null);

        Map<String, Object> result = new SkillGapService(sql, normalizer).analyze(11L, 7L);

        assertEquals(1, result.get("matched_count"));
        assertEquals(1, result.get("partial_count"));
        assertEquals(1, result.get("missing_count"));
        assertEquals(41.67, result.get("skill_coverage"));
        assertEquals("Low Readiness", result.get("readiness_label"));
        assertEquals("Java", ((Map<?, ?>) ((List<?>) result.get("partial_skills")).getFirst()).get("skill_name"));
        assertEquals("SQL", ((Map<?, ?>) ((List<?>) result.get("missing_skills")).getFirst()).get("skill_name"));
    }

    private Map<String, Object> requirement(long id, String name, int importance, String level) {
        return Map.of("skill_id", id, "skill_name", name, "importance", importance, "minimum_level", level,
                "skill_type", "Technical", "skill_category", "Programming", "is_required", true);
    }
}
