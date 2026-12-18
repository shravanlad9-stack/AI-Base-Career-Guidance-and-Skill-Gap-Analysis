package com.career.entity;

import jakarta.persistence.*;

@Entity
@Table(name = "learning_resources")
public class LearningResourceEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "skill_id", nullable = false)
    private SkillEntity skill;

    @Column(nullable = false)
    private String title;

    @Column(name = "resource_type", nullable = false, length = 30)
    private String resourceType = "Course";

    @Column(nullable = false, length = 500)
    private String url;

    @Column(length = 100)
    private String platform = "Online";

    @Column(nullable = false, length = 20)
    private String difficulty = "Intermediate";

    @Column(name = "estimated_hours")
    private Integer estimatedHours = 5;

    protected LearningResourceEntity() { }

    public LearningResourceEntity(SkillEntity skill, String title, String url) {
        this.skill = skill;
        this.title = title;
        this.url = url;
    }

    public Long getId() { return id; }
    public SkillEntity getSkill() { return skill; }
    public String getTitle() { return title; }
    public void setTitle(String title) { this.title = title; }
    public String getResourceType() { return resourceType; }
    public void setResourceType(String resourceType) { this.resourceType = resourceType; }
    public String getUrl() { return url; }
    public void setUrl(String url) { this.url = url; }
    public String getPlatform() { return platform; }
    public void setPlatform(String platform) { this.platform = platform; }
    public String getDifficulty() { return difficulty; }
    public void setDifficulty(String difficulty) { this.difficulty = difficulty; }
    public Integer getEstimatedHours() { return estimatedHours; }
    public void setEstimatedHours(Integer estimatedHours) { this.estimatedHours = estimatedHours; }
}
