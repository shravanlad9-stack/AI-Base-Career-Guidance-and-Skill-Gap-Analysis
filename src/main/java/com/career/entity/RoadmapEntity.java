package com.career.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "roadmaps", uniqueConstraints = @UniqueConstraint(name = "uk_user_career_roadmap", columnNames = {"user_id", "career_id"}))
public class RoadmapEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "user_id", nullable = false)
    private UserEntity user;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "career_id", nullable = false)
    private CareerEntity career;

    @Column(nullable = false)
    private String title;

    @Column(name = "total_skills", nullable = false)
    private int totalSkills = 0;

    @Column(name = "completed_skills", nullable = false)
    private int completedSkills = 0;

    @Column(name = "completion_percentage", nullable = false, precision = 5, scale = 2)
    private BigDecimal completionPercentage = BigDecimal.ZERO;

    @Column(name = "estimated_duration_weeks", nullable = false)
    private int estimatedDurationWeeks = 4;

    @Column(name = "created_at", insertable = false, updatable = false)
    private LocalDateTime createdAt;

    @Column(name = "updated_at", insertable = false, updatable = false)
    private LocalDateTime updatedAt;

    protected RoadmapEntity() { }

    public RoadmapEntity(UserEntity user, CareerEntity career, String title) {
        this.user = user;
        this.career = career;
        this.title = title;
    }

    public Long getId() { return id; }
    public UserEntity getUser() { return user; }
    public CareerEntity getCareer() { return career; }
    public String getTitle() { return title; }
    public void setTitle(String title) { this.title = title; }
    public int getTotalSkills() { return totalSkills; }
    public void setTotalSkills(int totalSkills) { this.totalSkills = totalSkills; }
    public int getCompletedSkills() { return completedSkills; }
    public void setCompletedSkills(int completedSkills) { this.completedSkills = completedSkills; }
    public BigDecimal getCompletionPercentage() { return completionPercentage; }
    public void setCompletionPercentage(BigDecimal completionPercentage) { this.completionPercentage = completionPercentage; }
    public int getEstimatedDurationWeeks() { return estimatedDurationWeeks; }
    public void setEstimatedDurationWeeks(int estimatedDurationWeeks) { this.estimatedDurationWeeks = estimatedDurationWeeks; }
    public LocalDateTime getCreatedAt() { return createdAt; }
    public LocalDateTime getUpdatedAt() { return updatedAt; }
}
