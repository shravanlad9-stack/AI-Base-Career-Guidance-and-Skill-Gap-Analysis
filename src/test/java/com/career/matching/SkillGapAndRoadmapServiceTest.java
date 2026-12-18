package com.career.matching;

import com.career.nlp.SkillNormalizer;
import com.career.repository.SqlAccess;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

class SkillGapAndRoadmapServiceTest {
    @Test
    void skillGapHandlesUnknownCareerAndEmptyCandidateSkills() {
        SqlAccess sql = mock(SqlAccess.class);
        SkillNormalizer normalizer = new SkillNormalizer(mock(SqlAccess.class));
        SkillGapService service = new SkillGapService(sql, normalizer);

        when(sql.one("SELECT id,career_name,category,short_description FROM careers WHERE id=?", 999L)).thenReturn(null);
        Map<String, Object> missingCareer = service.analyze(1L, 999L);
        assertEquals("Career role not found", missingCareer.get("error"));
        assertEquals(100.0, missingCareer.get("gap_percentage"));

        when(sql.one("SELECT id,career_name,category,short_description FROM careers WHERE id=?", 2L))
                .thenReturn(Map.of("id", 2L, "career_name", "Backend Engineer", "category", "Engineering", "short_description", "APIs"));
        when(sql.list(contains("FROM user_skills"), eq(1L))).thenReturn(List.of());
        when(sql.list(contains("FROM career_skills"), eq(2L))).thenReturn(List.of());

        Map<String, Object> emptyReqs = service.analyze(1L, 2L);
        assertEquals(0.0, emptyReqs.get("skill_coverage"));
        assertEquals(100.0, emptyReqs.get("gap_percentage"));
    }

    @Test
    void roadmapBuildsOrderedStagesAndPersistsNodes() {
        SqlAccess sql = mock(SqlAccess.class);
        SkillGapService gaps = mock(SkillGapService.class);
        SkillNormalizer normalizer = new SkillNormalizer(mock(SqlAccess.class));

        when(sql.one("SELECT * FROM careers WHERE id=?", 3L))
                .thenReturn(Map.of("id", 3L, "career_name", "Backend Developer", "category", "Software"));
        when(gaps.getCandidateLevels(8L)).thenReturn(Map.of());
        when(sql.list(contains("FROM career_skills cs"), eq(3L))).thenReturn(List.of(
                Map.of("skill_id", 10L, "skill_name", "Java", "skill_category", "Programming", "importance", 5, "minimum_level", "Intermediate", "is_required", 1),
                Map.of("skill_id", 11L, "skill_name", "Spring Boot", "skill_category", "Framework", "importance", 5, "minimum_level", "Intermediate", "is_required", 1),
                Map.of("skill_id", 12L, "skill_name", "Docker", "skill_category", "DevOps", "importance", 4, "minimum_level", "Beginner", "is_required", 0)
        ));
        when(sql.list(contains("FROM learning_resources"), any())).thenReturn(List.of());
        when(sql.one("SELECT id FROM roadmaps WHERE user_id=? AND career_id=?", 8L, 3L)).thenReturn(Map.of("id", 55L));
        when(sql.list(startsWith("SELECT skill_id,status FROM roadmap_nodes"), eq(55L))).thenReturn(List.of());

        Map<String, Object> roadmap = new RoadmapService(sql, gaps, normalizer, new ObjectMapper()).generate(8L, 3L);

        assertEquals(3, roadmap.get("total_skills"));
        assertEquals(0.0, roadmap.get("completion_percentage"));
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> nodes = (List<Map<String, Object>>) roadmap.get("nodes");
        assertEquals(3, nodes.size());
        verify(sql, times(3)).update(startsWith("INSERT INTO roadmap_nodes"), eq(55L), any(), any(), any(), any(), any(), any(), any());
    }
}
