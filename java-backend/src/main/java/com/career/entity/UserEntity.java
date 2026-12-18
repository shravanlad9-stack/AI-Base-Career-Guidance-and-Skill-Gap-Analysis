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
@Table(name = "users", uniqueConstraints = {
        @UniqueConstraint(name = "email", columnNames = {"email"}),
        @UniqueConstraint(name = "username", columnNames = {"username"})
})
@DynamicInsert
public class UserEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id", nullable = false)
    private Integer id;

    @Column(name = "username", nullable = false, length = 50)
    private String username;

    @Column(name = "email", nullable = false, length = 100)
    private String email;

    @Column(name = "password_hash", nullable = false, length = 255)
    private String passwordHash;

    @JdbcTypeCode(SqlTypes.ENUM)
    @Column(name = "role", nullable = false, columnDefinition = "enum('student','admin')")
    private String role;

    @Column(name = "is_active", nullable = false, columnDefinition = "tinyint(1)")
    private Byte isActive;

    @Column(name = "created_at", nullable = true, columnDefinition = "datetime", insertable = false, updatable = false)
    private LocalDateTime createdAt;

    @Column(name = "updated_at", nullable = true, columnDefinition = "datetime", insertable = false, updatable = false)
    private LocalDateTime updatedAt;

    @OneToOne(mappedBy = "user", fetch = FetchType.LAZY, cascade = CascadeType.ALL, orphanRemoval = true)
    private ProfileEntity profile;

    @OneToMany(mappedBy = "user", fetch = FetchType.LAZY)
    private List<ActivityLogEntity> activityLogs = new ArrayList<>();

    @OneToMany(mappedBy = "user", fetch = FetchType.LAZY)
    private List<CareerInterestEntity> careerInterests = new ArrayList<>();

    @OneToMany(mappedBy = "user", fetch = FetchType.LAZY)
    private List<CertificationEntity> certifications = new ArrayList<>();

    @OneToMany(mappedBy = "user", fetch = FetchType.LAZY)
    private List<EducationEntity> educationRecords = new ArrayList<>();

    @OneToMany(mappedBy = "user", fetch = FetchType.LAZY)
    private List<ExperienceEntity> experiences = new ArrayList<>();

    @OneToMany(mappedBy = "user", fetch = FetchType.LAZY)
    private List<NotificationEntity> notifications = new ArrayList<>();

    @OneToMany(mappedBy = "user", fetch = FetchType.LAZY)
    private List<ProjectEntity> projects = new ArrayList<>();

    @OneToMany(mappedBy = "user", fetch = FetchType.LAZY)
    private List<RecommendationEntity> recommendations = new ArrayList<>();

    @OneToMany(mappedBy = "user", fetch = FetchType.LAZY)
    private List<ResumeEntity> resumes = new ArrayList<>();

    @OneToMany(mappedBy = "user", fetch = FetchType.LAZY)
    private List<RoadmapEntity> roadmaps = new ArrayList<>();

    @OneToMany(mappedBy = "user", fetch = FetchType.LAZY)
    private List<SkillGapAnalysisEntity> skillGapAnalyses = new ArrayList<>();

    @OneToMany(mappedBy = "user", fetch = FetchType.LAZY)
    private List<SkillGapEntity> skillGaps = new ArrayList<>();

    @OneToMany(mappedBy = "user", fetch = FetchType.LAZY)
    private List<UserSkillEntity> userSkills = new ArrayList<>();

    public Integer getId() {
        return id;
    }

    public void setId(Integer id) {
        this.id = id;
    }

    public String getUsername() {
        return username;
    }

    public void setUsername(String username) {
        this.username = username;
    }

    public String getEmail() {
        return email;
    }

    public void setEmail(String email) {
        this.email = email;
    }

    public String getPasswordHash() {
        return passwordHash;
    }

    public void setPasswordHash(String passwordHash) {
        this.passwordHash = passwordHash;
    }

    public String getRole() {
        return role;
    }

    public void setRole(String role) {
        this.role = role;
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

    public ProfileEntity getProfile() {
        return profile;
    }

    public void setProfile(ProfileEntity profile) {
        this.profile = profile;
        if (profile != null) profile.setUser(this);
    }

    public List<ActivityLogEntity> getActivityLogs() {
        return activityLogs;
    }

    public void setActivityLogs(List<ActivityLogEntity> activityLogs) {
        this.activityLogs = activityLogs;
    }

    public List<CareerInterestEntity> getCareerInterests() {
        return careerInterests;
    }

    public void setCareerInterests(List<CareerInterestEntity> careerInterests) {
        this.careerInterests = careerInterests;
    }

    public List<CertificationEntity> getCertifications() {
        return certifications;
    }

    public void setCertifications(List<CertificationEntity> certifications) {
        this.certifications = certifications;
    }

    public List<EducationEntity> getEducationRecords() {
        return educationRecords;
    }

    public void setEducationRecords(List<EducationEntity> educationRecords) {
        this.educationRecords = educationRecords;
    }

    public List<ExperienceEntity> getExperiences() {
        return experiences;
    }

    public void setExperiences(List<ExperienceEntity> experiences) {
        this.experiences = experiences;
    }

    public List<NotificationEntity> getNotifications() {
        return notifications;
    }

    public void setNotifications(List<NotificationEntity> notifications) {
        this.notifications = notifications;
    }

    public List<ProjectEntity> getProjects() {
        return projects;
    }

    public void setProjects(List<ProjectEntity> projects) {
        this.projects = projects;
    }

    public List<RecommendationEntity> getRecommendations() {
        return recommendations;
    }

    public void setRecommendations(List<RecommendationEntity> recommendations) {
        this.recommendations = recommendations;
    }

    public List<ResumeEntity> getResumes() {
        return resumes;
    }

    public void setResumes(List<ResumeEntity> resumes) {
        this.resumes = resumes;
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

    public List<UserSkillEntity> getUserSkills() {
        return userSkills;
    }

    public void setUserSkills(List<UserSkillEntity> userSkills) {
        this.userSkills = userSkills;
    }

}
