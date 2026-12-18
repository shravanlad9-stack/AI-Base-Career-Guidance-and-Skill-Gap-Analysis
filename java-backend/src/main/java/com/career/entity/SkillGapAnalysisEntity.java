package com.career.entity;

import jakarta.persistence.*;
import org.hibernate.annotations.DynamicInsert;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.annotations.OnDelete;
import org.hibernate.annotations.OnDeleteAction;
import org.hibernate.type.SqlTypes;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

@Entity
@Table(name = "skill_gap_analysis", uniqueConstraints = {
        @UniqueConstraint(name = "uk_user_career_analysis", columnNames = {"user_id", "career_id"})
})
@DynamicInsert
public class SkillGapAnalysisEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id", nullable = false)
    private Integer id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @OnDelete(action = OnDeleteAction.CASCADE)
    @JoinColumn(name = "career_id", referencedColumnName = "id", nullable = false, unique = false, foreignKey = @ForeignKey(name = "fk_sga_career"))
    private CareerEntity career;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @OnDelete(action = OnDeleteAction.CASCADE)
    @JoinColumn(name = "user_id", referencedColumnName = "id", nullable = false, unique = false, foreignKey = @ForeignKey(name = "fk_sga_user"))
    private UserEntity user;

    @Column(name = "skill_coverage", nullable = false, precision = 5, scale = 2)
    private BigDecimal skillCoverage;

    @Column(name = "gap_percentage", nullable = false, precision = 5, scale = 2)
    private BigDecimal gapPercentage;

    @Column(name = "matched_count", nullable = false)
    private Integer matchedCount;

    @Column(name = "partial_count", nullable = false)
    private Integer partialCount;

    @Column(name = "missing_count", nullable = false)
    private Integer missingCount;

    @Column(name = "total_required_skills", nullable = false)
    private Integer totalRequiredSkills;

    @Column(name = "analyzed_at", nullable = true, columnDefinition = "datetime", insertable = false, updatable = false)
    private LocalDateTime analyzedAt;

    @OneToMany(mappedBy = "analysis", fetch = FetchType.LAZY)
    private List<SkillGapEntity> skillGaps = new ArrayList<>();

    public Integer getId() {
        return id;
    }

    public void setId(Integer id) {
        this.id = id;
    }

    public CareerEntity getCareer() {
        return career;
    }

    public void setCareer(CareerEntity career) {
        this.career = career;
    }

    public UserEntity getUser() {
        return user;
    }

    public void setUser(UserEntity user) {
        this.user = user;
    }

    public BigDecimal getSkillCoverage() {
        return skillCoverage;
    }

    public void setSkillCoverage(BigDecimal skillCoverage) {
        this.skillCoverage = skillCoverage;
    }

    public BigDecimal getGapPercentage() {
        return gapPercentage;
    }

    public void setGapPercentage(BigDecimal gapPercentage) {
        this.gapPercentage = gapPercentage;
    }

    public Integer getMatchedCount() {
        return matchedCount;
    }

    public void setMatchedCount(Integer matchedCount) {
        this.matchedCount = matchedCount;
    }

    public Integer getPartialCount() {
        return partialCount;
    }

    public void setPartialCount(Integer partialCount) {
        this.partialCount = partialCount;
    }

    public Integer getMissingCount() {
        return missingCount;
    }

    public void setMissingCount(Integer missingCount) {
        this.missingCount = missingCount;
    }

    public Integer getTotalRequiredSkills() {
        return totalRequiredSkills;
    }

    public void setTotalRequiredSkills(Integer totalRequiredSkills) {
        this.totalRequiredSkills = totalRequiredSkills;
    }

    public LocalDateTime getAnalyzedAt() {
        return analyzedAt;
    }

    public void setAnalyzedAt(LocalDateTime analyzedAt) {
        this.analyzedAt = analyzedAt;
    }

    public List<SkillGapEntity> getSkillGaps() {
        return skillGaps;
    }

    public void setSkillGaps(List<SkillGapEntity> skillGaps) {
        this.skillGaps = skillGaps;
    }

}
