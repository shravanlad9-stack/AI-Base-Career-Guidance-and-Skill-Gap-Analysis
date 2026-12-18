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
@Table(name = "skills", uniqueConstraints = {
        @UniqueConstraint(name = "name", columnNames = {"name"})
})
@DynamicInsert
public class SkillEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id", nullable = false)
    private Integer id;

    @Column(name = "name", nullable = false, length = 100)
    private String name;

    @Column(name = "category", nullable = false, length = 50)
    private String category;

    @JdbcTypeCode(SqlTypes.LONGVARCHAR)
    @Column(name = "description", nullable = true, columnDefinition = "text")
    private String description;

    @Column(name = "is_active", nullable = false, columnDefinition = "tinyint(1)")
    private Byte isActive;

    @Column(name = "created_at", nullable = true, columnDefinition = "datetime", insertable = false, updatable = false)
    private LocalDateTime createdAt;

    @Column(name = "updated_at", nullable = true, columnDefinition = "datetime", insertable = false, updatable = false)
    private LocalDateTime updatedAt;

    @OneToMany(mappedBy = "skill", fetch = FetchType.LAZY)
    private List<CareerSkillEntity> careerSkills = new ArrayList<>();

    @OneToMany(mappedBy = "skill", fetch = FetchType.LAZY)
    private List<LearningResourceEntity> learningResources = new ArrayList<>();

    @OneToMany(mappedBy = "skill", fetch = FetchType.LAZY)
    private List<RoadmapNodeEntity> roadmapNodes = new ArrayList<>();

    @OneToMany(mappedBy = "skill", fetch = FetchType.LAZY)
    private List<SkillAliasEntity> skillAliases = new ArrayList<>();

    @OneToMany(mappedBy = "skill", fetch = FetchType.LAZY)
    private List<SkillGapEntity> skillGaps = new ArrayList<>();

    @OneToMany(mappedBy = "skill", fetch = FetchType.LAZY)
    private List<UserSkillEntity> userSkills = new ArrayList<>();

    public Integer getId() {
        return id;
    }

    public void setId(Integer id) {
        this.id = id;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public String getCategory() {
        return category;
    }

    public void setCategory(String category) {
        this.category = category;
    }

    public String getDescription() {
        return description;
    }

    public void setDescription(String description) {
        this.description = description;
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

    public List<CareerSkillEntity> getCareerSkills() {
        return careerSkills;
    }

    public void setCareerSkills(List<CareerSkillEntity> careerSkills) {
        this.careerSkills = careerSkills;
    }

    public List<LearningResourceEntity> getLearningResources() {
        return learningResources;
    }

    public void setLearningResources(List<LearningResourceEntity> learningResources) {
        this.learningResources = learningResources;
    }

    public List<RoadmapNodeEntity> getRoadmapNodes() {
        return roadmapNodes;
    }

    public void setRoadmapNodes(List<RoadmapNodeEntity> roadmapNodes) {
        this.roadmapNodes = roadmapNodes;
    }

    public List<SkillAliasEntity> getSkillAliases() {
        return skillAliases;
    }

    public void setSkillAliases(List<SkillAliasEntity> skillAliases) {
        this.skillAliases = skillAliases;
    }

    public List<SkillGapEntity> getSkillGaps() {
        return skillGaps;
    }

    public void setSkillGaps(List<SkillGapEntity> skillGaps) {
        this.skillGaps = skillGaps;
    }

    public List<UserSkillEntity> getUserSkills() {
        return userSkills;
    }

    public void setUserSkills(List<UserSkillEntity> userSkills) {
        this.userSkills = userSkills;
    }

}
