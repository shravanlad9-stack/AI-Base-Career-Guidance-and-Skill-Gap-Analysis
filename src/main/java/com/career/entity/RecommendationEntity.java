package com.career.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "recommendations", uniqueConstraints = @UniqueConstraint(name = "uk_user_career", columnNames = {"user_id", "career_id"}))
public class RecommendationEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "user_id", nullable = false)
    private UserEntity user;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "career_id", nullable = false)
    private CareerEntity career;

    @Column(name = "match_score", nullable = false, precision = 5, scale = 2)
    private BigDecimal matchScore = BigDecimal.ZERO;

    @Column(name = "weighted_skill_score", nullable = false, precision = 5, scale = 2)
    private BigDecimal weightedSkillScore = BigDecimal.ZERO;

    @Column(name = "sbert_similarity", nullable = false, precision = 5, scale = 2)
    private BigDecimal sbertSimilarity = BigDecimal.ZERO;

    @Column(name = "tfidf_similarity", nullable = false, precision = 5, scale = 2)
    private BigDecimal tfidfSimilarity = BigDecimal.ZERO;

    @Column(name = "matched_skills_count", nullable = false)
    private int matchedSkillsCount = 0;

    @Column(name = "missing_skills_count", nullable = false)
    private int missingSkillsCount = 0;

    @Column(name = "recommendation_rank", nullable = false)
    private int recommendationRank = 1;

    @Column(name = "input_profile_hash", length = 64)
    private String inputProfileHash;

    @Column(name = "model_version", length = 50)
    private String modelVersion;

    @Column(name = "created_at", insertable = false, updatable = false)
    private LocalDateTime createdAt;

    protected RecommendationEntity() { }

    public RecommendationEntity(UserEntity user, CareerEntity career, BigDecimal matchScore, int rank) {
        this.user = user;
        this.career = career;
        this.matchScore = matchScore == null ? BigDecimal.ZERO : matchScore;
        this.recommendationRank = rank;
    }

    public Long getId() { return id; }
    public UserEntity getUser() { return user; }
    public CareerEntity getCareer() { return career; }
    public BigDecimal getMatchScore() { return matchScore; }
    public void setMatchScore(BigDecimal matchScore) { this.matchScore = matchScore; }
    public BigDecimal getWeightedSkillScore() { return weightedSkillScore; }
    public void setWeightedSkillScore(BigDecimal weightedSkillScore) { this.weightedSkillScore = weightedSkillScore; }
    public BigDecimal getSbertSimilarity() { return sbertSimilarity; }
    public void setSbertSimilarity(BigDecimal sbertSimilarity) { this.sbertSimilarity = sbertSimilarity; }
    public BigDecimal getTfidfSimilarity() { return tfidfSimilarity; }
    public void setTfidfSimilarity(BigDecimal tfidfSimilarity) { this.tfidfSimilarity = tfidfSimilarity; }
    public int getMatchedSkillsCount() { return matchedSkillsCount; }
    public void setMatchedSkillsCount(int matchedSkillsCount) { this.matchedSkillsCount = matchedSkillsCount; }
    public int getMissingSkillsCount() { return missingSkillsCount; }
    public void setMissingSkillsCount(int missingSkillsCount) { this.missingSkillsCount = missingSkillsCount; }
    public int getRecommendationRank() { return recommendationRank; }
    public void setRecommendationRank(int recommendationRank) { this.recommendationRank = recommendationRank; }
    public String getInputProfileHash() { return inputProfileHash; }
    public void setInputProfileHash(String inputProfileHash) { this.inputProfileHash = inputProfileHash; }
    public String getModelVersion() { return modelVersion; }
    public void setModelVersion(String modelVersion) { this.modelVersion = modelVersion; }
    public LocalDateTime getCreatedAt() { return createdAt; }
}
