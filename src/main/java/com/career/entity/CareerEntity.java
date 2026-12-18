package com.career.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "careers")
public class CareerEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(name = "career_name", nullable = false, unique = true, length = 100)
    private String careerName;
    @Column(nullable = false, length = 50) private String category;
    @Column(name = "short_description", nullable = false, length = 255) private String shortDescription;
    @Column(name = "detailed_description", nullable = false, columnDefinition = "TEXT") private String detailedDescription;
    @Column(name = "education_requirement") private String educationRequirement;
    @Column(name = "experience_requirement") private String experienceRequirement;
    @Column(name = "min_salary", precision = 12, scale = 2) private BigDecimal minSalary;
    @Column(name = "max_salary", precision = 12, scale = 2) private BigDecimal maxSalary;
    @Column(name = "demand_level", length = 20) private String demandLevel;
    @Column(name = "growth_level", length = 20) private String growthLevel;
    @Column(name = "is_active") private boolean active = true;
    @Column(name = "created_at", insertable = false, updatable = false) private LocalDateTime createdAt;
    @Column(name = "updated_at", insertable = false, updatable = false) private LocalDateTime updatedAt;
    protected CareerEntity() { }
    public CareerEntity(String careerName, String category, String shortDescription, String detailedDescription) {
        this.careerName = careerName;
        this.category = category;
        this.shortDescription = shortDescription;
        this.detailedDescription = detailedDescription;
    }
    public Long getId() { return id; }
    public String getCareerName() { return careerName; }
    public String getCategory() { return category; }
    public String getShortDescription() { return shortDescription; }
    public String getDetailedDescription() { return detailedDescription; }
    public String getEducationRequirement() { return educationRequirement; }
    public String getExperienceRequirement() { return experienceRequirement; }
    public BigDecimal getMinSalary() { return minSalary; }
    public BigDecimal getMaxSalary() { return maxSalary; }
    public String getDemandLevel() { return demandLevel; }
    public String getGrowthLevel() { return growthLevel; }
    public boolean isActive() { return active; }
}
