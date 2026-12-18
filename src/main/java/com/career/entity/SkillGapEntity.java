package com.career.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "skill_gaps", uniqueConstraints = @UniqueConstraint(name = "uk_analysis_skill", columnNames = {"analysis_id", "skill_id"}))
public class SkillGapEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "analysis_id", nullable = false)
    private SkillGapAnalysisEntity analysis;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "user_id", nullable = false)
    private UserEntity user;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "career_id", nullable = false)
    private CareerEntity career;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "skill_id", nullable = false)
    private SkillEntity skill;

    @Column(nullable = false, length = 20)
    private String status;

    @Column(name = "user_level", length = 20)
    private String userLevel = "None";

    @Column(name = "required_level", length = 20)
    private String requiredLevel = "Intermediate";

    @Column(nullable = false)
    private int importance = 3;

    @Column(name = "proficiency_gap", nullable = false, precision = 5, scale = 2)
    private BigDecimal proficiencyGap = BigDecimal.ONE;

    @Column(name = "priority_score", nullable = false, precision = 5, scale = 2)
    private BigDecimal priorityScore = BigDecimal.ZERO;

    @Column(nullable = false, length = 20)
    private String severity = "MEDIUM";

    @Column(name = "created_at", insertable = false, updatable = false)
    private LocalDateTime createdAt;

    protected SkillGapEntity() { }

    public SkillGapEntity(SkillGapAnalysisEntity analysis, UserEntity user, CareerEntity career, SkillEntity skill, String status) {
        this.analysis = analysis;
        this.user = user;
        this.career = career;
        this.skill = skill;
        this.status = status;
    }

    public Long getId() { return id; }
    public SkillGapAnalysisEntity getAnalysis() { return analysis; }
    public UserEntity getUser() { return user; }
    public CareerEntity getCareer() { return career; }
    public SkillEntity getSkill() { return skill; }
    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }
    public String getUserLevel() { return userLevel; }
    public void setUserLevel(String userLevel) { this.userLevel = userLevel; }
    public String getRequiredLevel() { return requiredLevel; }
    public void setRequiredLevel(String requiredLevel) { this.requiredLevel = requiredLevel; }
    public int getImportance() { return importance; }
    public void setImportance(int importance) { this.importance = importance; }
    public BigDecimal getProficiencyGap() { return proficiencyGap; }
    public void setProficiencyGap(BigDecimal proficiencyGap) { this.proficiencyGap = proficiencyGap; }
    public BigDecimal getPriorityScore() { return priorityScore; }
    public void setPriorityScore(BigDecimal priorityScore) { this.priorityScore = priorityScore; }
    public String getSeverity() { return severity; }
    public void setSeverity(String severity) { this.severity = severity; }
    public LocalDateTime getCreatedAt() { return createdAt; }
}
