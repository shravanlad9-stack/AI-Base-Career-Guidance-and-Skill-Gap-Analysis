package com.career.entity;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "career_skills", uniqueConstraints = @UniqueConstraint(name = "uk_career_skill", columnNames = {"career_id", "skill_id"}))
public class CareerSkillEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) private Long id;
    @ManyToOne(fetch = FetchType.LAZY, optional = false) @JoinColumn(name = "career_id", nullable = false) private CareerEntity career;
    @ManyToOne(fetch = FetchType.LAZY, optional = false) @JoinColumn(name = "skill_id", nullable = false) private SkillEntity skill;
    @Column(nullable = false) private int importance = 3;
    @Column(name = "minimum_level", nullable = false, length = 20) private String minimumLevel = "Intermediate";
    @Column(name = "recommended_years") private Integer recommendedYears = 1;
    @Column(name = "skill_type", nullable = false, length = 30) private String skillType = "Technical";
    @Column(name = "is_required", nullable = false) private boolean required = true;
    @Column(name = "created_at", insertable = false, updatable = false) private LocalDateTime createdAt;
    protected CareerSkillEntity() { }
    public CareerSkillEntity(CareerEntity career, SkillEntity skill, int importance, String minimumLevel, boolean required) {
        this.career = career;
        this.skill = skill;
        this.importance = importance;
        this.minimumLevel = minimumLevel;
        this.required = required;
    }
    public Long getId() { return id; }
    public CareerEntity getCareer() { return career; }
    public SkillEntity getSkill() { return skill; }
    public int getImportance() { return importance; }
    public String getMinimumLevel() { return minimumLevel; }
    public int getRecommendedYears() { return recommendedYears == null ? 1 : recommendedYears; }
    public String getSkillType() { return skillType; }
    public boolean isRequired() { return required; }
}
