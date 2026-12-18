package com.career.nlp;

import com.career.repository.SqlAccess;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class SkillExtractorTest {
    @Test void extractsBuiltInMultiwordTechnologyTerms() {
        SqlAccess database = mock(SqlAccess.class);
        SkillExtractor extractor = new SkillExtractor(database, new SkillNormalizer(database));
        var skills = extractor.extractSkillsStructured("Built services with Spring Boot and Node.js.");
        assertTrue(skills.stream().anyMatch(skill -> "Spring Boot".equals(skill.get("skill_name"))));
        assertTrue(skills.stream().anyMatch(skill -> "Node.js".equals(skill.get("skill_name"))));
    }

    @Test void extractsTechnologyCategoriesWithoutMatchingSubstrings() {
        SqlAccess database = mock(SqlAccess.class);
        SkillExtractor extractor = new SkillExtractor(database, new SkillNormalizer(database));
        var skills = extractor.extractSkillsStructured("Used Java, JavaScript, React Native, MySQL, and C++. Pythonista is unrelated.");

        assertTrue(skills.stream().anyMatch(skill -> "Java".equals(skill.get("skill_name"))));
        assertTrue(skills.stream().anyMatch(skill -> "JavaScript".equals(skill.get("skill_name"))));
        assertTrue(skills.stream().anyMatch(skill -> "React Native".equals(skill.get("skill_name"))));
        assertTrue(skills.stream().anyMatch(skill -> "MySQL".equals(skill.get("skill_name"))));
        assertTrue(skills.stream().anyMatch(skill -> "C++".equals(skill.get("skill_name"))));
        assertFalse(skills.stream().anyMatch(skill -> "Python".equals(skill.get("skill_name"))));
        assertEquals("Databases & Storage", skills.stream().filter(skill -> "MySQL".equals(skill.get("skill_name"))).findFirst().orElseThrow().get("category"));
    }

    @Test void mergesCaseVariantsAndCountsUppercaseSpecialAliases() {
        SqlAccess database = mock(SqlAccess.class);
        SkillExtractor extractor = new SkillExtractor(database, new SkillNormalizer(database));
        var skills = extractor.extractSkillsStructured("Java java JAVA AI AI K8s");

        var java = skills.stream().filter(skill -> "Java".equals(skill.get("skill_name"))).findFirst().orElseThrow();
        assertEquals(3, java.get("occurrences"));
        assertEquals("High", java.get("confidence"));
        assertTrue(skills.stream().anyMatch(skill -> "Artificial Intelligence".equals(skill.get("skill_name"))));
        assertTrue(skills.stream().anyMatch(skill -> "Kubernetes".equals(skill.get("skill_name"))));
    }

    @Test void emptyTextProducesNoSkills() {
        SqlAccess database = mock(SqlAccess.class);
        assertTrue(new SkillExtractor(database, new SkillNormalizer(database)).extractSkillsStructured("  ").isEmpty());
    }

    @Test void loadsAdditionalSkillNamesFromTheDatabaseVocabulary() {
        SqlAccess database = mock(SqlAccess.class);
        when(database.list("SELECT name, category FROM skills")).thenReturn(java.util.List.of(
                java.util.Map.of("name", "Apache Spark", "category", "Data Tools")));

        var skills = new SkillExtractor(database, new SkillNormalizer(database))
                .extractSkillsStructured("Processed streaming data with Apache Spark.");

        var spark = skills.stream().filter(skill -> "Apache Spark".equals(skill.get("skill_name"))).findFirst().orElseThrow();
        assertEquals("Data Tools", spark.get("category"));
        assertEquals("Technical", spark.get("skill_type"));
    }
}
