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
@Table(name = "roadmap_nodes", uniqueConstraints = {
        @UniqueConstraint(name = "uk_roadmap_step", columnNames = {"roadmap_id", "step_number"})
})
@DynamicInsert
public class RoadmapNodeEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id", nullable = false)
    private Integer id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @OnDelete(action = OnDeleteAction.CASCADE)
    @JoinColumn(name = "roadmap_id", referencedColumnName = "id", nullable = false, unique = false, foreignKey = @ForeignKey(name = "fk_rmn_roadmap"))
    private RoadmapEntity roadmap;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @OnDelete(action = OnDeleteAction.CASCADE)
    @JoinColumn(name = "skill_id", referencedColumnName = "id", nullable = false, unique = false, foreignKey = @ForeignKey(name = "fk_rmn_skill"))
    private SkillEntity skill;

    @Column(name = "step_number", nullable = false)
    private Integer stepNumber;

    @Column(name = "phase_name", nullable = false, length = 100)
    private String phaseName;

    @Column(name = "target_level", nullable = false, length = 20)
    private String targetLevel;

    @Column(name = "estimated_hours", nullable = false)
    private Integer estimatedHours;

    @JdbcTypeCode(SqlTypes.ENUM)
    @Column(name = "status", nullable = false, columnDefinition = "enum('Not Started','In Progress','Completed')")
    private String status;

    @Column(name = "prerequisite_skill_ids", nullable = true, length = 255)
    private String prerequisiteSkillIds;

    @Column(name = "updated_at", nullable = true, columnDefinition = "datetime", insertable = false, updatable = false)
    private LocalDateTime updatedAt;

    public Integer getId() {
        return id;
    }

    public void setId(Integer id) {
        this.id = id;
    }

    public RoadmapEntity getRoadmap() {
        return roadmap;
    }

    public void setRoadmap(RoadmapEntity roadmap) {
        this.roadmap = roadmap;
    }

    public SkillEntity getSkill() {
        return skill;
    }

    public void setSkill(SkillEntity skill) {
        this.skill = skill;
    }

    public Integer getStepNumber() {
        return stepNumber;
    }

    public void setStepNumber(Integer stepNumber) {
        this.stepNumber = stepNumber;
    }

    public String getPhaseName() {
        return phaseName;
    }

    public void setPhaseName(String phaseName) {
        this.phaseName = phaseName;
    }

    public String getTargetLevel() {
        return targetLevel;
    }

    public void setTargetLevel(String targetLevel) {
        this.targetLevel = targetLevel;
    }

    public Integer getEstimatedHours() {
        return estimatedHours;
    }

    public void setEstimatedHours(Integer estimatedHours) {
        this.estimatedHours = estimatedHours;
    }

    public String getStatus() {
        return status;
    }

    public void setStatus(String status) {
        this.status = status;
    }

    public String getPrerequisiteSkillIds() {
        return prerequisiteSkillIds;
    }

    public void setPrerequisiteSkillIds(String prerequisiteSkillIds) {
        this.prerequisiteSkillIds = prerequisiteSkillIds;
    }

    public LocalDateTime getUpdatedAt() {
        return updatedAt;
    }

    public void setUpdatedAt(LocalDateTime updatedAt) {
        this.updatedAt = updatedAt;
    }

}
