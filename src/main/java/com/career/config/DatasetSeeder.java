package com.career.config;

import com.career.nlp.SkillNormalizer;
import com.career.repository.SqlAccess;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.io.ClassPathResource;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Idempotently imports the repository's real career, skill, and requirements CSV data. */
@Component
@ConditionalOnProperty(prefix = "careerai.dataset-seeder", name = "enabled", havingValue = "true", matchIfMissing = true)
public class DatasetSeeder implements ApplicationRunner {
    private static final Logger log = LoggerFactory.getLogger(DatasetSeeder.class);
    private final SqlAccess sql;
    private final SkillNormalizer normalizer;

    public DatasetSeeder(SqlAccess sql, SkillNormalizer normalizer) { this.sql = sql; this.normalizer = normalizer; }

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        try {
            seedSkills();
            seedCareers();
            seedCareerRequirements();
            seedSkillAliases();
            log.info("CareerAI taxonomy seed completed from the existing dataset files.");
        } catch (Exception e) {
            log.warn("Existing dataset seed was skipped. Verify that database/database.sql was imported: {}", e.getMessage());
        }
    }

    private void seedSkills() throws Exception {
        for (List<String> row : csv("dataset/skills.csv")) {
            if (row.size() < 3 || "id".equalsIgnoreCase(row.get(0))) continue;
            String name = row.get(1).trim();
            if (name.isBlank()) continue;
            sql.update("INSERT IGNORE INTO skills (name,category,description,is_active) VALUES (?,?,?,1)",
                    name, row.get(2).trim(), row.size() > 3 ? row.get(3).trim() : null);
        }
    }

    private void seedCareers() throws Exception {
        for (List<String> row : csv("dataset/careers.csv")) {
            if (row.size() < 11 || "id".equalsIgnoreCase(row.get(0))) continue;
            sql.update("INSERT IGNORE INTO careers (career_name,category,short_description,detailed_description,education_requirement,experience_requirement,min_salary,max_salary,demand_level,growth_level,is_active) "
                            + "VALUES (?,?,?,?,?,?,?,?,?,?,1)",
                    row.get(1).trim(), row.get(2).trim(), row.get(3).trim(), row.get(4).trim(), emptyNull(row.get(5)), emptyNull(row.get(6)),
                    decimal(row.get(7)), decimal(row.get(8)), fallback(row.get(9), "High"), fallback(row.get(10), "Fast"));
        }
    }

    private void seedCareerRequirements() throws Exception {
        for (List<String> row : csv("dataset/career_skills.csv")) {
            if (row.size() < 7 || "career_name".equalsIgnoreCase(row.get(0))) continue;
            String careerName = row.get(0).trim();
            String skillName = row.get(1).trim();
            sql.update("INSERT INTO skills (name,category,is_active) VALUES (?,'Technical',1) ON DUPLICATE KEY UPDATE name=VALUES(name)", skillName);
            Map<String, Object> career = sql.one("SELECT id FROM careers WHERE LOWER(career_name)=LOWER(?)", careerName);
            Map<String, Object> skill = sql.one("SELECT id FROM skills WHERE LOWER(name)=LOWER(?)", skillName);
            if (career == null || skill == null) continue;
            sql.update("INSERT IGNORE INTO career_skills (career_id,skill_id,importance,minimum_level,recommended_years,skill_type,is_required) VALUES (?,?,?,?,?,?,?)",
                    career.get("id"), skill.get("id"), integer(row.get(2), 3), fallback(row.get(3), "Intermediate"),
                    integer(row.get(4), 1), fallback(row.get(5), "Technical"), integer(row.get(6), 1));
        }
    }

    private void seedSkillAliases() {
        for (Map.Entry<String, String> item : normalizer.aliasMappings().entrySet()) {
            if (item.getKey().equalsIgnoreCase(item.getValue())) continue;
            sql.update("INSERT IGNORE INTO skill_aliases (skill_id,alias_name) SELECT id,? FROM skills WHERE LOWER(name)=LOWER(?)",
                    item.getKey(), item.getValue());
        }
    }

    private List<List<String>> csv(String resource) throws Exception {
        List<List<String>> records = new ArrayList<>();
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(new ClassPathResource(resource).getInputStream(), StandardCharsets.UTF_8))) {
            String line;
            while ((line = reader.readLine()) != null) records.add(parseCsvLine(line));
        }
        return records;
    }

    private List<String> parseCsvLine(String line) {
        List<String> result = new ArrayList<>();
        StringBuilder field = new StringBuilder();
        boolean quoted = false;
        for (int i = 0; i < line.length(); i++) {
            char c = line.charAt(i);
            if (c == '"') {
                if (quoted && i + 1 < line.length() && line.charAt(i + 1) == '"') { field.append('"'); i++; }
                else quoted = !quoted;
            } else if (c == ',' && !quoted) {
                result.add(field.toString()); field.setLength(0);
            } else field.append(c);
        }
        result.add(field.toString());
        return result;
    }

    private String emptyNull(String value) { return value == null || value.isBlank() ? null : value.trim(); }
    private String fallback(String value, String fallback) { return value == null || value.isBlank() ? fallback : value.trim(); }
    private int integer(String value, int fallback) { try { return Integer.parseInt(value.trim()); } catch (RuntimeException e) { return fallback; } }
    private BigDecimal decimal(String value) { try { return new BigDecimal(value.trim()); } catch (RuntimeException e) { return BigDecimal.ZERO; } }
}
