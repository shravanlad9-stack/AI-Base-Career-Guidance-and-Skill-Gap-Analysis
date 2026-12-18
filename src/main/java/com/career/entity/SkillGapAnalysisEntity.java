package com.career.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "skill_gap_analysis", uniqueConstraints = @UniqueConstraint(name = "uk_user_career_analysis", columnNames = {"user_id", "career_id"}))
public class SkillGapAnalysisEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "user_id", nullable = false)
    private UserEntity user;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "career_id", nullable = false)
    private CareerEntity career;

    @Column(name = "skill_coverage", nullable = false, precision = 5, scale = 2)
    private BigDecimal skillCoverage = BigDecimal.ZERO;

    @Column(name = "gap_percentage", nullable = false, precision = 5, scale = 2)
    private BigDecimal gapPercentage = new BigDecimal("100.00");

    @Column(name = "matched_count", nullable = false)
    private int matchedCount = 0;

    @Column(name = "partial_count", nullable = false)
    private int partialCount = 0;

    @Column(name = "missing_count", nullable = false)
    private int missingCount = 0;

    @Column(name = "total_required_skills", nullable = false)
    private int totalRequiredSkills = 0;

    @Column(name = "analyzed_at", insertable = false, updatable = false)
    private LocalDateTime analyzedAt;

    protected SkillGapAnalysisEntity() { }

    public SkillGapAnalysisEntity(UserEntity user, CareerEntity career, BigDecimal skillCoverage, BigDecimal gapPercentage) {
        this.user = user;
        this.career = career;
        this.skillCoverage = skillCoverage == null ? BigDecimal.ZERO : skillCoverage;
        this.gapPercentage = gapPercentage == null ? new BigDecimal("100.00") : gapPercentage;
    }

    public Long getId() { return id; }
    public UserEntity getUser() { return user; }
    public CareerEntity getCareer() { return career; }
    public BigDecimal getSkillCoverage() { return skillCoverage; }
    public void setSkillCoverage(BigDecimal skillCoverage) { this.skillCoverage = skillCoverage; }
    public BigDecimal getGapPercentage() { return gapPercentage; }
    public void setGapPercentage(BigDecimal gapPercentage) { this.gapPercentage = gapPercentage; }
    public int getMatchedCount() { return matchedCount; }
    public void setMatchedCount(int matchedCount) { this.matchedCount = matchedCount; }
    public int getPartialCount() { return partialCount; }
    public void setPartialCount(int partialCount) { this.partialCount = partialCount; }
    public int getMissingCount() { return missingCount; }
    public void setMissingCount(int missingCount) { this.missingCount = missingCount; }
    public int getTotalRequiredSkills() { return totalRequiredSkills; }
    public void setTotalRequiredSkills(int totalRequiredSkills) { this.totalRequiredSkills = totalRequiredSkills; }
    public LocalDateTime getAnalyzedAt() { return analyzedAt; }
}
