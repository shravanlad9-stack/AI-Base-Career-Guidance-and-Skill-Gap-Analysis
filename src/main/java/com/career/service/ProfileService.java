package com.career.service;

import com.career.nlp.SkillNormalizer;
import com.career.repository.SqlAccess;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.*;

@Service
public class ProfileService {
    private final SqlAccess sql;
    private final SkillNormalizer normalizer;
    public ProfileService(SqlAccess sql, SkillNormalizer normalizer) { this.sql = sql; this.normalizer = normalizer; }

    public Map<String, Object> profile(long userId) {
        return sql.one("SELECT u.id AS user_id,u.username,u.email,p.full_name,p.phone,p.date_of_birth,p.gender,p.location,p.preferred_location,p.career_goal,p.degree,p.experience_years,p.bio,p.created_at,p.updated_at FROM users u LEFT JOIN profiles p ON p.user_id=u.id WHERE u.id=?", userId);
    }
    public List<Map<String, Object>> education(long userId) { return sql.list("SELECT * FROM education WHERE user_id=? ORDER BY end_year DESC,start_year DESC,id DESC", userId); }
    public List<Map<String, Object>> skills(long userId) { return sql.list("SELECT us.id AS user_skill_id,us.id,us.skill_level,us.years_experience,us.source,us.created_at,s.id AS skill_id,s.name AS skill_name,s.name,s.category AS skill_category,s.category FROM user_skills us JOIN skills s ON s.id=us.skill_id WHERE us.user_id=? ORDER BY s.name", userId); }
    public List<Map<String, Object>> experience(long userId) { return sql.list("SELECT * FROM experience WHERE user_id=? ORDER BY currently_working DESC,end_date DESC,start_date DESC,id DESC", userId); }
    public List<Map<String, Object>> projects(long userId) { return sql.list("SELECT * FROM projects WHERE user_id=? ORDER BY created_at DESC,id DESC", userId); }
    public List<Map<String, Object>> certifications(long userId) { return sql.list("SELECT * FROM certifications WHERE user_id=? ORDER BY issue_date DESC,id DESC", userId); }
    public List<Map<String, Object>> interests(long userId) { return sql.list("SELECT * FROM career_interests WHERE user_id=? ORDER BY created_at DESC,id DESC", userId); }
    public List<Map<String, Object>> resumes(long userId) { return sql.list("SELECT id,user_id,original_filename,stored_filename,file_type,file_size,processing_status,uploaded_at,updated_at,extracted_text FROM resumes WHERE user_id=? ORDER BY uploaded_at DESC,id DESC", userId); }
    public Map<String, Object> latestResume(long userId) { return sql.one("SELECT * FROM resumes WHERE user_id=? ORDER BY uploaded_at DESC,id DESC LIMIT 1", userId); }
    public List<Map<String, Object>> availableSkills() { return sql.list("SELECT id,name,category FROM skills WHERE is_active=1 ORDER BY name"); }

    public Map<String, Object> completion(long userId) {
        Map<String, Object> profile = profile(userId);
        List<Map<String, Object>> education = education(userId), skills = skills(userId), experience = experience(userId), projects = projects(userId), certifications = certifications(userId), interests = interests(userId);
        double score = 0;
        List<String> done = new ArrayList<>(), remaining = new ArrayList<>();
        if (profile != null) {
            int personal = 0;
            for (String field : List.of("full_name", "phone", "location", "bio")) if (present(profile.get(field))) personal++;
            score += personal / 4.0 * 15;
            if (personal >= 3) done.add("Personal Information"); else remaining.add("Personal Information (phone, bio, location)");
            if (present(profile.get("career_goal"))) { score += 5; done.add("Target Career Goal"); } else remaining.add("Target Career Goal");
        } else { remaining.add("Personal Information"); remaining.add("Target Career Goal"); }
        if (!education.isEmpty()) { score += 15; done.add("Education Record (" + education.size() + ")"); } else remaining.add("Education Background");
        if (!skills.isEmpty()) { score += Math.min(25, skills.size() / 5.0 * 25); if (skills.size() >= 5) done.add("Technical Skills Portfolio"); else remaining.add("Add " + (5 - skills.size()) + " more skills"); } else remaining.add("Add Technical Skills");
        if (!experience.isEmpty()) { score += 15; done.add("Professional Experience"); } else remaining.add("Work Experience");
        if (!projects.isEmpty()) { score += 10; done.add("Projects Portfolio"); } else remaining.add("Projects Portfolio");
        if (!certifications.isEmpty()) { score += 5; done.add("Certifications"); } else remaining.add("Certifications");
        if (!interests.isEmpty()) { score += 10; done.add("Career Interests"); } else remaining.add("Select Career Interests");
        int percentage = Math.min(100, (int) Math.round(score));
        Map<String, Object> result = new LinkedHashMap<>(); result.put("percentage", percentage); result.put("completed_fields", done);
        result.put("remaining_fields", remaining); result.put("completed_count", done.size()); result.put("remaining_count", remaining.size());
        return result;
    }

    @Transactional
    public void updateProfile(long userId, Map<String, String> data) {
        String fullName = data.getOrDefault("full_name", "").trim();
        if (fullName.isBlank()) throw new IllegalArgumentException("Full Name is required.");
        int years = parseInt(data.get("experience_years"), 0);
        sql.update("INSERT INTO profiles (user_id,full_name,phone,date_of_birth,gender,location,preferred_location,career_goal,degree,experience_years,bio) VALUES (?,?,?,?,?,?,?,?,?,?,?) "
                        + "ON DUPLICATE KEY UPDATE full_name=VALUES(full_name),phone=VALUES(phone),date_of_birth=VALUES(date_of_birth),gender=VALUES(gender),location=VALUES(location),preferred_location=VALUES(preferred_location),career_goal=VALUES(career_goal),degree=VALUES(degree),experience_years=VALUES(experience_years),bio=VALUES(bio)",
                userId, fullName, emptyNull(data.get("phone")), emptyNull(data.get("date_of_birth")), emptyNull(data.get("gender")), emptyNull(data.get("location")),
                emptyNull(data.get("preferred_location")), emptyNull(data.get("career_goal")), emptyNull(data.get("degree")), years, emptyNull(data.get("bio")));
        String username = fullName.split("\\s+")[0].toLowerCase(Locale.ROOT).replaceAll("[^a-z0-9_]", "");
        Map<String, Object> existing = sql.one("SELECT id FROM users WHERE username=? AND id<>?", username, userId);
        if (!username.isBlank() && existing == null) sql.update("UPDATE users SET username=? WHERE id=?", username, userId);
    }

    @Transactional
    public void addEducation(long userId, Map<String, String> values) {
        required(values.get("institution"), "Institution is required"); required(values.get("degree"), "Degree is required");
        sql.update("INSERT INTO education (user_id,institution,degree,field_of_study,start_year,end_year,grade) VALUES (?,?,?,?,?,?,?)",
                userId, values.get("institution").trim(), values.get("degree").trim(), emptyNull(values.get("field_of_study")),
                parseNullableInt(values.get("start_year")), parseNullableInt(values.get("end_year")), emptyNull(values.get("grade")));
    }

    @Transactional
    public void addSkill(long userId, String rawSkill, String level, String years) {
        String skill = normalizer.normalizeSkill(rawSkill);
        required(skill, "Choose or enter a skill");
        sql.update("INSERT INTO skills (name,category,is_active) VALUES (?,'Technical',1) ON DUPLICATE KEY UPDATE name=VALUES(name)", skill);
        Map<String, Object> row = sql.one("SELECT id FROM skills WHERE LOWER(name)=LOWER(?)", skill);
        if (row == null) throw new IllegalStateException("Unable to resolve skill taxonomy entry.");
        sql.update("INSERT INTO user_skills (user_id,skill_id,skill_level,years_experience,source) VALUES (?,?,?,?,'Profile') "
                        + "ON DUPLICATE KEY UPDATE skill_level=VALUES(skill_level),years_experience=VALUES(years_experience),source='Profile'",
                userId, row.get("id"), validLevel(level), parseInt(years, 1));
    }

    @Transactional
    public void addExperience(long userId, Map<String, String> values) {
        required(values.get("company_name"), "Company is required"); required(values.get("job_title"), "Job title is required");
        sql.update("INSERT INTO experience (user_id,company_name,job_title,employment_type,location,start_date,end_date,currently_working,description) VALUES (?,?,?,?,?,?,?,?,?)",
                userId, values.get("company_name").trim(), values.get("job_title").trim(), fallback(values.get("employment_type"), "Full-time"),
                emptyNull(values.get("location")), emptyNull(values.get("start_date")), emptyNull(values.get("end_date")), bool(values.get("currently_working")), emptyNull(values.get("description")));
    }

    @Transactional
    public void addProject(long userId, Map<String, String> values) {
        required(values.get("project_name"), "Project name is required");
        sql.update("INSERT INTO projects (user_id,project_name,description,technologies,project_url) VALUES (?,?,?,?,?)",
                userId, values.get("project_name").trim(), emptyNull(values.get("description")), emptyNull(values.get("technologies")), emptyNull(values.get("project_url")));
    }

    @Transactional
    public void addCertification(long userId, Map<String, String> values) {
        required(values.get("certificate_name"), "Certificate name is required");
        sql.update("INSERT INTO certifications (user_id,certificate_name,issuing_organization,issue_date,credential_id,credential_url) VALUES (?,?,?,?,?,?)",
                userId, values.get("certificate_name").trim(), emptyNull(values.get("issuing_organization")), emptyNull(values.get("issue_date")),
                emptyNull(values.get("credential_id")), emptyNull(values.get("credential_url")));
    }

    @Transactional
    public void updateInterests(long userId, List<String> careerNames) {
        sql.update("DELETE FROM career_interests WHERE user_id=?", userId);
        if (careerNames == null) return;
        for (String career : careerNames.stream().filter(Objects::nonNull).map(String::trim).filter(s -> !s.isBlank()).distinct().toList()) {
            sql.update("INSERT IGNORE INTO career_interests (user_id,career_name,interest_level) VALUES (?,?,'High')", userId, career);
        }
    }

    @Transactional
    public void addInterest(long userId, String careerName, String interestLevel) {
        required(careerName, "Career Name is required");
        String level = interestLevel != null && Set.of("High", "Medium", "Low").contains(interestLevel) ? interestLevel : "High";
        sql.update("INSERT INTO career_interests (user_id,career_name,interest_level) VALUES (?,?,?) ON DUPLICATE KEY UPDATE interest_level=VALUES(interest_level)",
                userId, careerName.trim(), level);
        sql.update("INSERT INTO activity_logs (user_id,activity_type,title,description) VALUES (?,?,?,?)",
                userId, "PROFILE_UPDATED", "Career Interest Updated: " + careerName.trim(), "Interest: " + level);
    }

    public boolean deleteOwned(String table, String idColumn, long id, long userId) {
        Set<String> allowed = Set.of("education", "user_skills", "experience", "projects", "certifications");
        if (!allowed.contains(table) || !idColumn.matches("[a-z_]+")) return false;
        return sql.update("DELETE FROM " + table + " WHERE " + idColumn + "=? AND user_id=?", id, userId) > 0;
    }

    private boolean present(Object value) { return value != null && !Objects.toString(value, "").isBlank(); }
    private String emptyNull(String value) { return value == null || value.isBlank() ? null : value.trim(); }
    private String fallback(String value, String fallback) { return value == null || value.isBlank() ? fallback : value.trim(); }
    private int parseInt(String value, int fallback) { try { return value == null || value.isBlank() ? fallback : Integer.parseInt(value.trim()); } catch (RuntimeException e) { return fallback; } }
    private Integer parseNullableInt(String value) { if (value == null || value.isBlank()) return null; return parseInt(value, 0); }
    private int bool(String value) { return value != null && Set.of("true", "1", "on", "yes").contains(value.toLowerCase(Locale.ROOT)) ? 1 : 0; }
    private String validLevel(String value) { return value != null && Set.of("Beginner", "Intermediate", "Advanced", "Expert").contains(value) ? value : "Intermediate"; }
    private void required(String value, String message) { if (value == null || value.isBlank()) throw new IllegalArgumentException(message); }
}
