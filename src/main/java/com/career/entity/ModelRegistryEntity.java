package com.career.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "model_registry")
public class ModelRegistryEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "model_name", nullable = false, length = 50)
    private String modelName;

    @Column(name = "model_version", nullable = false, length = 50)
    private String modelVersion;

    @Column(name = "experiment_id", length = 50)
    private String experimentId;

    @Column(name = "dataset_version", length = 20)
    private String datasetVersion = "1.0";

    @Column(nullable = false, length = 20)
    private String status = "Candidate";

    @Column(name = "f1_score", precision = 5, scale = 4)
    private BigDecimal f1Score = BigDecimal.ZERO;

    @Column(name = "ndcg_at_5", precision = 5, scale = 4)
    private BigDecimal ndcgAt5 = BigDecimal.ZERO;

    @Column(name = "validation_status", nullable = false, length = 20)
    private String validationStatus = "VALIDATED";

    @Column(name = "created_at", insertable = false, updatable = false)
    private LocalDateTime createdAt;

    @Column(name = "promoted_at")
    private LocalDateTime promotedAt;

    protected ModelRegistryEntity() { }

    public ModelRegistryEntity(String modelName, String modelVersion, String status) {
        this.modelName = modelName;
        this.modelVersion = modelVersion;
        this.status = status;
    }

    public Long getId() { return id; }
    public String getModelName() { return modelName; }
    public void setModelName(String modelName) { this.modelName = modelName; }
    public String getModelVersion() { return modelVersion; }
    public void setModelVersion(String modelVersion) { this.modelVersion = modelVersion; }
    public String getExperimentId() { return experimentId; }
    public void setExperimentId(String experimentId) { this.experimentId = experimentId; }
    public String getDatasetVersion() { return datasetVersion; }
    public void setDatasetVersion(String datasetVersion) { this.datasetVersion = datasetVersion; }
    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }
    public BigDecimal getF1Score() { return f1Score; }
    public void setF1Score(BigDecimal f1Score) { this.f1Score = f1Score; }
    public BigDecimal getNdcgAt5() { return ndcgAt5; }
    public void setNdcgAt5(BigDecimal ndcgAt5) { this.ndcgAt5 = ndcgAt5; }
    public String getValidationStatus() { return validationStatus; }
    public void setValidationStatus(String validationStatus) { this.validationStatus = validationStatus; }
    public LocalDateTime getCreatedAt() { return createdAt; }
    public LocalDateTime getPromotedAt() { return promotedAt; }
    public void setPromotedAt(LocalDateTime promotedAt) { this.promotedAt = promotedAt; }
}
