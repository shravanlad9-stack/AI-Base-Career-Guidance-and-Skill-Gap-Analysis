package com.career.matching;

import com.career.config.CareerAiProperties;
import com.career.nlp.SkillNormalizer;
import com.career.repository.SqlAccess;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class CareerMatchingServiceTest {
    @Test void requiredAndPreferredCoverageUsesOriginalEightyTwentyWeights() {
        assertEquals(60.0, CareerMatchingService.weightedCoverage(50, 100, true, true), 0.0001);
        assertEquals(72.0, CareerMatchingService.weightedCoverage(90, 0, true, true), 0.0001);
    }

    @Test void aSingleRequirementGroupReceivesTheFullScore() {
        assertEquals(62.5, CareerMatchingService.weightedCoverage(62.5, 0, true, false), 0.0001);
        assertEquals(40.0, CareerMatchingService.weightedCoverage(0, 40, false, true), 0.0001);
        assertEquals(0.0, CareerMatchingService.weightedCoverage(0, 0, false, false), 0.0001);
    }

    @Test void getCareerSeparatesMysqlBooleanRequiredAndPreferredSkills() {
        SqlAccess sql = mock(SqlAccess.class);
        when(sql.one(anyString(), eq(1L))).thenReturn(new java.util.LinkedHashMap<>(Map.of("id", 1L, "career_name", "Software Developer")));
        when(sql.list(anyString(), eq(1L))).thenReturn(List.of(
                Map.of("skill_id", 1L, "skill_name", "Java", "is_required", Boolean.TRUE, "importance", 5),
                Map.of("skill_id", 2L, "skill_name", "Docker", "is_required", Boolean.FALSE, "importance", 3)
        ));
        CareerMatchingService service = new CareerMatchingService(sql, new SkillNormalizer(sql), mock(OnnxSbertService.class), new CareerAiProperties());
        Map<String, Object> career = service.getCareer(1L);
        assertEquals(1, ((List<?>) career.get("required_skills")).size());
        assertEquals(1, ((List<?>) career.get("preferred_skills")).size());
    }
}
