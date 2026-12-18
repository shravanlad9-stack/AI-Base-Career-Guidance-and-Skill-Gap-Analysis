package com.career.matching;

import com.career.nlp.SkillNormalizer;
import com.career.repository.SqlAccess;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;
import java.util.Objects;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class RoadmapServiceTest {
    @Test void returnsPythonCompatibleNoticeWithoutPersistingWhenThereAreNoGaps() {
        SqlAccess sql = mock(SqlAccess.class);
        SkillGapService gaps = mock(SkillGapService.class);
        SkillNormalizer normalizer = new SkillNormalizer(mock(SqlAccess.class));
        when(sql.one("SELECT * FROM careers WHERE id=?", 5L)).thenReturn(Map.of(
                "id", 5L, "career_name", "Data Analyst", "category", "Analytics"));
        when(gaps.getCandidateLevels(12L)).thenReturn(Map.of("python", 3));
        when(sql.list(contains("FROM career_skills cs"), eq(5L))).thenReturn(List.of());

        Map<String, Object> result = new RoadmapService(sql, gaps, normalizer, new ObjectMapper()).generate(12L, 5L);

        assertEquals("Data Analyst", result.get("career_name"));
        assertEquals(100.0, result.get("completion_percentage"));
        assertEquals(0, result.get("total_skills"));
        assertTrue(Objects.toString(result.get("notice"), "").contains("already possess all required and preferred skills"));
        verify(sql, never()).update(startsWith("INSERT INTO roadmaps"));
    }
}
