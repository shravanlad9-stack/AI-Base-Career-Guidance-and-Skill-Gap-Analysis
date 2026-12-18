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
@Table(name = "recommendations", uniqueConstraints = {
        @UniqueConstraint(name = "uk_user_career", columnNames = {"user_id", "career_id"})
})
@DynamicInsert
public class RecommendationEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id", nullable = false)
    private Integer id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @OnDelete(action = OnDeleteAction.CASCADE)
    @JoinColumn(name = "career_id", referencedColumnName = "id", nullable = false, unique = false, foreignKey = @ForeignKey(name = "fk_rec_career"))
    private CareerEntity career;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @OnDelete(action = OnDeleteAction.CASCADE)
    @JoinColumn(name = "user_id", referencedColumnName = "id", nullable = false, unique = false, foreignKey = @ForeignKey(name = "fk_rec_user"))
    private UserEntity user;

    @Column(name = "match_score", nullable = false, precision = 5, scale = 2)
    private BigDecimal matchScore;

    @Column(name = "weighted_skill_score", nullable = false, precision = 5, scale = 2)
    private BigDecimal weightedSkillScore;

    @Column(name = "sbert_similarity", nullable = false, precision = 5, scale = 2)
    private BigDecimal sbertSimilarity;

    @Column(name = "tfidf_similarity", nullable = false, precision = 5, scale = 2)
    private BigDecimal tfidfSimilarity;

    @Column(name = "matched_skills_count", nullable = false)
    private Integer matchedSkillsCount;

    @Column(name = "missing_skills_count", nullable = false)
    private Integer missingSkillsCount;

    @Column(name = "recommendation_rank", nullable = false)
    private Integer recommendationRank;

    @Column(name = "created_at", nullable = true, columnDefinition = "datetime", insertable = false, updatable = false)
    private LocalDateTime createdAt;

    @Column(name = "input_profile_hash", nullable = true, length = 64)
    private String inputProfileHash;

    @Column(name = "model_version", nullable = true, length = 50)
    private String modelVersion;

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

    public UserEntity getUser() {
        return user;
    }

    public void setUser(UserEntity user) {
        this.user = user;
    }

    public BigDecimal getMatchScore() {
        return matchScore;
    }

    public void setMatchScore(BigDecimal matchScore) {
        this.matchScore = matchScore;
    }

    public BigDecimal getWeightedSkillScore() {
        return weightedSkillScore;
    }

    public void setWeightedSkillScore(BigDecimal weightedSkillScore) {
        this.weightedSkillScore = weightedSkillScore;
    }

    public BigDecimal getSbertSimilarity() {
        return sbertSimilarity;
    }

    public void setSbertSimilarity(BigDecimal sbertSimilarity) {
        this.sbertSimilarity = sbertSimilarity;
    }

    public BigDecimal getTfidfSimilarity() {
        return tfidfSimilarity;
    }

    public void setTfidfSimilarity(BigDecimal tfidfSimilarity) {
        this.tfidfSimilarity = tfidfSimilarity;
    }

    public Integer getMatchedSkillsCount() {
        return matchedSkillsCount;
    }

    public void setMatchedSkillsCount(Integer matchedSkillsCount) {
        this.matchedSkillsCount = matchedSkillsCount;
    }

    public Integer getMissingSkillsCount() {
        return missingSkillsCount;
    }

    public void setMissingSkillsCount(Integer missingSkillsCount) {
        this.missingSkillsCount = missingSkillsCount;
    }

    public Integer getRecommendationRank() {
        return recommendationRank;
    }

    public void setRecommendationRank(Integer recommendationRank) {
        this.recommendationRank = recommendationRank;
    }

    public LocalDateTime getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(LocalDateTime createdAt) {
        this.createdAt = createdAt;
    }

    public String getInputProfileHash() {
        return inputProfileHash;
    }

    public void setInputProfileHash(String inputProfileHash) {
        this.inputProfileHash = inputProfileHash;
    }

    public String getModelVersion() {
        return modelVersion;
    }

    public void setModelVersion(String modelVersion) {
        this.modelVersion = modelVersion;
    }

}
