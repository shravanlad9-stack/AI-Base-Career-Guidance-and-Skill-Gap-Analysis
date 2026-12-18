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
@Table(name = "careers", uniqueConstraints = {
        @UniqueConstraint(name = "career_name", columnNames = {"career_name"})
})
@DynamicInsert
public class CareerEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id", nullable = false)
    private Integer id;

    @Column(name = "career_name", nullable = false, length = 100)
    private String careerName;

    @Column(name = "category", nullable = false, length = 50)
    private String category;

    @Column(name = "short_description", nullable = false, length = 255)
    private String shortDescription;

    @JdbcTypeCode(SqlTypes.LONGVARCHAR)
    @Column(name = "detailed_description", nullable = false, columnDefinition = "text")
    private String detailedDescription;

    @Column(name = "education_requirement", nullable = true, length = 255)
    private String educationRequirement;

    @Column(name = "experience_requirement", nullable = true, length = 255)
    private String experienceRequirement;

    @Column(name = "min_salary", nullable = true, precision = 12, scale = 2)
    private BigDecimal minSalary;

    @Column(name = "max_salary", nullable = true, precision = 12, scale = 2)
    private BigDecimal maxSalary;

    @JdbcTypeCode(SqlTypes.ENUM)
    @Column(name = "demand_level", nullable = true, columnDefinition = "enum('High','Very High','Moderate')")
    private String demandLevel;

    @JdbcTypeCode(SqlTypes.ENUM)
    @Column(name = "growth_level", nullable = true, columnDefinition = "enum('Fast','Very Fast','Steady')")
    private String growthLevel;

    @Column(name = "is_active", nullable = true, columnDefinition = "tinyint(1)")
    private Byte isActive;

    @Column(name = "created_at", nullable = true, columnDefinition = "datetime", insertable = false, updatable = false)
    private LocalDateTime createdAt;

    @Column(name = "updated_at", nullable = true, columnDefinition = "datetime", insertable = false, updatable = false)
    private LocalDateTime updatedAt;

    @OneToMany(mappedBy = "career", fetch = FetchType.LAZY)
    private List<CareerAliasEntity> careerAliases = new ArrayList<>();

    @OneToMany(mappedBy = "career", fetch = FetchType.LAZY)
    private List<CareerSkillEntity> careerSkills = new ArrayList<>();

    @OneToMany(mappedBy = "career", fetch = FetchType.LAZY)
    private List<RecommendationEntity> recommendations = new ArrayList<>();

    @OneToMany(mappedBy = "career", fetch = FetchType.LAZY)
    private List<RoadmapEntity> roadmaps = new ArrayList<>();

    @OneToMany(mappedBy = "career", fetch = FetchType.LAZY)
    private List<SkillGapAnalysisEntity> skillGapAnalyses = new ArrayList<>();

    @OneToMany(mappedBy = "career", fetch = FetchType.LAZY)
    private List<SkillGapEntity> skillGaps = new ArrayList<>();

    public Integer getId() {
        return id;
    }

    public void setId(Integer id) {
        this.id = id;
    }

    public String getCareerName() {
        return careerName;
    }

    public void setCareerName(String careerName) {
        this.careerName = careerName;
    }

    public String getCategory() {
        return category;
    }

    public void setCategory(String category) {
        this.category = category;
    }

    public String getShortDescription() {
        return shortDescription;
    }

    public void setShortDescription(String shortDescription) {
        this.shortDescription = shortDescription;
    }

    public String getDetailedDescription() {
        return detailedDescription;
    }

    public void setDetailedDescription(String detailedDescription) {
        this.detailedDescription = detailedDescription;
    }

    public String getEducationRequirement() {
        return educationRequirement;
    }

    public void setEducationRequirement(String educationRequirement) {
        this.educationRequirement = educationRequirement;
    }

    public String getExperienceRequirement() {
        return experienceRequirement;
    }

    public void setExperienceRequirement(String experienceRequirement) {
        this.experienceRequirement = experienceRequirement;
    }

    public BigDecimal getMinSalary() {
        return minSalary;
    }

    public void setMinSalary(BigDecimal minSalary) {
        this.minSalary = minSalary;
    }

    public BigDecimal getMaxSalary() {
        return maxSalary;
    }

    public void setMaxSalary(BigDecimal maxSalary) {
        this.maxSalary = maxSalary;
    }

    public String getDemandLevel() {
        return demandLevel;
    }

    public void setDemandLevel(String demandLevel) {
        this.demandLevel = demandLevel;
    }

    public String getGrowthLevel() {
        return growthLevel;
    }

    public void setGrowthLevel(String growthLevel) {
        this.growthLevel = growthLevel;
    }

    public Byte getIsActive() {
        return isActive;
    }

    public void setIsActive(Byte isActive) {
        this.isActive = isActive;
    }

    public LocalDateTime getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(LocalDateTime createdAt) {
        this.createdAt = createdAt;
    }

    public LocalDateTime getUpdatedAt() {
        return updatedAt;
    }

    public void setUpdatedAt(LocalDateTime updatedAt) {
        this.updatedAt = updatedAt;
    }

    public List<CareerAliasEntity> getCareerAliases() {
        return careerAliases;
    }

    public void setCareerAliases(List<CareerAliasEntity> careerAliases) {
        this.careerAliases = careerAliases;
    }

    public List<CareerSkillEntity> getCareerSkills() {
        return careerSkills;
    }

    public void setCareerSkills(List<CareerSkillEntity> careerSkills) {
        this.careerSkills = careerSkills;
    }

    public List<RecommendationEntity> getRecommendations() {
        return recommendations;
    }

    public void setRecommendations(List<RecommendationEntity> recommendations) {
        this.recommendations = recommendations;
    }

    public List<RoadmapEntity> getRoadmaps() {
        return roadmaps;
    }

    public void setRoadmaps(List<RoadmapEntity> roadmaps) {
        this.roadmaps = roadmaps;
    }

    public List<SkillGapAnalysisEntity> getSkillGapAnalyses() {
        return skillGapAnalyses;
    }

    public void setSkillGapAnalyses(List<SkillGapAnalysisEntity> skillGapAnalyses) {
        this.skillGapAnalyses = skillGapAnalyses;
    }

    public List<SkillGapEntity> getSkillGaps() {
        return skillGaps;
    }

    public void setSkillGaps(List<SkillGapEntity> skillGaps) {
        this.skillGaps = skillGaps;
    }

}
