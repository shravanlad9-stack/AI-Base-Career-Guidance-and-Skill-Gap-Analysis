package com.career.nlp;

import com.career.repository.SqlAccess;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.mock;

class SkillNormalizerTest {
    @Test void resolvesAliasesAndDeduplicatesExtractedSkills() {
        SkillNormalizer normalizer = new SkillNormalizer(mock(SqlAccess.class));
        assertEquals("JavaScript", normalizer.normalizeSkill("JS"));
        assertEquals("React", normalizer.normalizeSkill("ReactJS"));
        assertEquals("MySQL", normalizer.normalizeSkill("My SQL"));
        assertEquals("Spring Boot", normalizer.normalizeSkill("Springboot"));
        assertEquals("Java", normalizer.normalizeSkill("Java 17"));
        List<Map<String,Object>> input = List.of(
                Map.of("skill_name", "JS", "occurrences", 2, "category", "Web Development"),
                Map.of("skill_name", "JavaScript", "occurrences", 1, "category", "Programming"),
                Map.of("skill_name", "Java 17", "occurrences", 1)
        );
        List<Map<String,Object>> result = normalizer.normalizeExtractedSkills(input);
        var javascript = result.stream().filter(row -> "JavaScript".equals(row.get("canonical_name"))).findFirst().orElseThrow();
        assertEquals(2, result.size());
        assertEquals(3, javascript.get("occurrences"));
        assertEquals(List.of("JS", "JavaScript"), javascript.get("raw_mentions"));
        var java = result.stream().filter(row -> "Java".equals(row.get("canonical_name"))).findFirst().orElseThrow();
        assertEquals(List.of("17"), java.get("versions"));
    }
}
