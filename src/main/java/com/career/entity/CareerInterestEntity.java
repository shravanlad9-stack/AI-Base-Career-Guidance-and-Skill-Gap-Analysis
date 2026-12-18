package com.career.entity;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "career_interests", uniqueConstraints = @UniqueConstraint(name = "uk_ci_user_career", columnNames = {"user_id", "career_name"}))
public class CareerInterestEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "user_id", nullable = false)
    private UserEntity user;

    @Column(name = "career_name", nullable = false, length = 100)
    private String careerName;

    @Column(name = "interest_level", length = 20)
    private String interestLevel = "High";

    @Column(name = "created_at", insertable = false, updatable = false)
    private LocalDateTime createdAt;

    protected CareerInterestEntity() { }

    public CareerInterestEntity(UserEntity user, String careerName, String interestLevel) {
        this.user = user;
        this.careerName = careerName;
        this.interestLevel = interestLevel == null ? "High" : interestLevel;
    }

    public Long getId() { return id; }
    public UserEntity getUser() { return user; }
    public String getCareerName() { return careerName; }
    public void setCareerName(String careerName) { this.careerName = careerName; }
    public String getInterestLevel() { return interestLevel; }
    public void setInterestLevel(String interestLevel) { this.interestLevel = interestLevel; }
    public LocalDateTime getCreatedAt() { return createdAt; }
}
