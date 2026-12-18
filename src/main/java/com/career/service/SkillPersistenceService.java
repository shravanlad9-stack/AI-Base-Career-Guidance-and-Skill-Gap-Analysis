package com.career.service;

import com.career.entity.SkillEntity;
import com.career.entity.UserEntity;
import com.career.entity.UserSkillEntity;
import com.career.nlp.SkillNormalizer;
import com.career.repository.SkillRepository;
import com.career.repository.UserRepository;
import com.career.repository.UserSkillRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.*;

/** Persists extracted skills through the existing skills and user_skills schema. */
@Service
public class SkillPersistenceService {
    private final SkillRepository skills;
    private final UserSkillRepository userSkills;
    private final UserRepository users;
    private final SkillNormalizer normalizer;

    public SkillPersistenceService(SkillRepository skills, UserSkillRepository userSkills,
                                   UserRepository users, SkillNormalizer normalizer) {
        this.skills = skills;
        this.userSkills = userSkills;
        this.users = users;
        this.normalizer = normalizer;
    }

    @Transactional
    public void synchronizeResumeSkills(long userId, List<Map<String, Object>> extracted) {
        UserEntity user = users.findById(userId).orElseThrow(() -> new IllegalArgumentException("User not found."));
        userSkills.deleteAll(userSkills.findByUser_IdAndSource(userId, "Resume"));
        userSkills.flush();

        Set<String> seen = new HashSet<>();
        for (Map<String, Object> item : extracted == null ? List.<Map<String, Object>>of() : extracted) {
            if (item == null) continue;
            String rawName = Objects.toString(item.getOrDefault("canonical_name", item.get("skill_name")), "");
            String name = normalizer.normalizeSkill(rawName);
            if (name.isBlank() || !seen.add(normalizer.fold(name))) continue;
            String category = Objects.toString(item.getOrDefault("category", "Technical"), "Technical");
            SkillEntity skill = skills.findByNameIgnoreCase(name)
                    .orElseGet(() -> skills.saveAndFlush(new SkillEntity(name, category)));
            Optional<UserSkillEntity> existing = userSkills.findByUser_IdAndSkill_Id(userId, skill.getId());
            if (existing.isPresent()) {
                UserSkillEntity current = existing.get();
                // Preserve manual/profile skills so deleting a resume does not remove user-supplied skills.
                if (current.getSource() == null || current.getSource().isBlank()) {
                    current.setSource("Resume");
                    userSkills.save(current);
                }
            } else {
                userSkills.save(new UserSkillEntity(user, skill, "Intermediate", "Resume"));
            }
        }
    }

    @Transactional
    public void deleteResumeSkills(long userId) {
        userSkills.deleteAll(userSkills.findByUser_IdAndSource(userId, "Resume"));
    }
}
