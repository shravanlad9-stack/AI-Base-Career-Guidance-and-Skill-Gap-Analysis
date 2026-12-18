package com.career.entity;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "user_skills", uniqueConstraints = @UniqueConstraint(name = "uk_user_skill", columnNames = {"user_id", "skill_id"}))
public class UserSkillEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) private Long id;
    @ManyToOne(fetch = FetchType.LAZY, optional = false) @JoinColumn(name = "user_id", nullable = false) private UserEntity user;
    @ManyToOne(fetch = FetchType.LAZY, optional = false) @JoinColumn(name = "skill_id", nullable = false) private SkillEntity skill;
    @Column(name = "skill_level", nullable = false, length = 20) private String skillLevel = "Intermediate";
    @Column(name = "years_experience") private Integer yearsExperience = 1;
    @Column(nullable = false, length = 20) private String source = "Profile";
    @Column(name = "created_at", insertable = false, updatable = false) private LocalDateTime createdAt;
    protected UserSkillEntity() { }
    public UserSkillEntity(UserEntity user, SkillEntity skill, String skillLevel, String source) {
        this.user = user; this.skill = skill; this.skillLevel = skillLevel; this.source = source;
    }
    public Long getId() { return id; }
    public UserEntity getUser() { return user; }
    public SkillEntity getSkill() { return skill; }
    public String getSkillLevel() { return skillLevel; }
    public void setSkillLevel(String skillLevel) { this.skillLevel = skillLevel; }
    public Integer getYearsExperience() { return yearsExperience; }
    public String getSource() { return source; }
    public void setSource(String source) { this.source = source; }
}
