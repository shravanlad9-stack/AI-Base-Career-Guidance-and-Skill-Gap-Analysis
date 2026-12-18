package com.career.entity;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "roadmap_nodes", uniqueConstraints = @UniqueConstraint(name = "uk_roadmap_step", columnNames = {"roadmap_id", "step_number"}))
public class RoadmapNodeEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "roadmap_id", nullable = false)
    private RoadmapEntity roadmap;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "skill_id", nullable = false)
    private SkillEntity skill;

    @Column(name = "step_number", nullable = false)
    private int stepNumber = 1;

    @Column(name = "phase_name", nullable = false, length = 100)
    private String phaseName = "Foundation";

    @Column(name = "target_level", nullable = false, length = 20)
    private String targetLevel = "Intermediate";

    @Column(name = "estimated_hours", nullable = false)
    private int estimatedHours = 10;

    @Column(nullable = false, length = 20)
    private String status = "Not Started";

    @Column(name = "prerequisite_skill_ids")
    private String prerequisiteSkillIds;

    @Column(name = "updated_at", insertable = false, updatable = false)
    private LocalDateTime updatedAt;

    protected RoadmapNodeEntity() { }

    public RoadmapNodeEntity(RoadmapEntity roadmap, SkillEntity skill, int stepNumber, String phaseName) {
        this.roadmap = roadmap;
        this.skill = skill;
        this.stepNumber = stepNumber;
        this.phaseName = phaseName;
    }

    public Long getId() { return id; }
    public RoadmapEntity getRoadmap() { return roadmap; }
    public SkillEntity getSkill() { return skill; }
    public int getStepNumber() { return stepNumber; }
    public void setStepNumber(int stepNumber) { this.stepNumber = stepNumber; }
    public String getPhaseName() { return phaseName; }
    public void setPhaseName(String phaseName) { this.phaseName = phaseName; }
    public String getTargetLevel() { return targetLevel; }
    public void setTargetLevel(String targetLevel) { this.targetLevel = targetLevel; }
    public int getEstimatedHours() { return estimatedHours; }
    public void setEstimatedHours(int estimatedHours) { this.estimatedHours = estimatedHours; }
    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }
    public String getPrerequisiteSkillIds() { return prerequisiteSkillIds; }
    public void setPrerequisiteSkillIds(String prerequisiteSkillIds) { this.prerequisiteSkillIds = prerequisiteSkillIds; }
    public LocalDateTime getUpdatedAt() { return updatedAt; }
}
