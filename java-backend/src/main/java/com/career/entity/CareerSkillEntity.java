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
@Table(name = "career_skills", uniqueConstraints = {
        @UniqueConstraint(name = "uk_career_skill", columnNames = {"career_id", "skill_id"})
})
@DynamicInsert
public class CareerSkillEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id", nullable = false)
    private Integer id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @OnDelete(action = OnDeleteAction.CASCADE)
    @JoinColumn(name = "career_id", referencedColumnName = "id", nullable = false, unique = false, foreignKey = @ForeignKey(name = "fk_cs_career"))
    private CareerEntity career;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @OnDelete(action = OnDeleteAction.CASCADE)
    @JoinColumn(name = "skill_id", referencedColumnName = "id", nullable = false, unique = false, foreignKey = @ForeignKey(name = "fk_cs_skill"))
    private SkillEntity skill;

    @Column(name = "importance", nullable = false)
    private Integer importance;

    @JdbcTypeCode(SqlTypes.ENUM)
    @Column(name = "minimum_level", nullable = false, columnDefinition = "enum('Beginner','Intermediate','Advanced','Expert')")
    private String minimumLevel;

    @Column(name = "recommended_years", nullable = true)
    private Integer recommendedYears;

    @JdbcTypeCode(SqlTypes.ENUM)
    @Column(name = "skill_type", nullable = false, columnDefinition = "enum('Technical','Soft Skill','Tool','Framework','Domain')")
    private String skillType;

    @Column(name = "is_required", nullable = false, columnDefinition = "tinyint(1)")
    private Byte isRequired;

    @Column(name = "created_at", nullable = true, columnDefinition = "datetime", insertable = false, updatable = false)
    private LocalDateTime createdAt;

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

    public SkillEntity getSkill() {
        return skill;
    }

    public void setSkill(SkillEntity skill) {
        this.skill = skill;
    }

    public Integer getImportance() {
        return importance;
    }

    public void setImportance(Integer importance) {
        this.importance = importance;
    }

    public String getMinimumLevel() {
        return minimumLevel;
    }

    public void setMinimumLevel(String minimumLevel) {
        this.minimumLevel = minimumLevel;
    }

    public Integer getRecommendedYears() {
        return recommendedYears;
    }

    public void setRecommendedYears(Integer recommendedYears) {
        this.recommendedYears = recommendedYears;
    }

    public String getSkillType() {
        return skillType;
    }

    public void setSkillType(String skillType) {
        this.skillType = skillType;
    }

    public Byte getIsRequired() {
        return isRequired;
    }

    public void setIsRequired(Byte isRequired) {
        this.isRequired = isRequired;
    }

    public LocalDateTime getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(LocalDateTime createdAt) {
        this.createdAt = createdAt;
    }

}
