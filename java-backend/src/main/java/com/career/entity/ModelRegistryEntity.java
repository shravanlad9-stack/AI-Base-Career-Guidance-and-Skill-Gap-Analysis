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
@Table(name = "model_registry")
@DynamicInsert
public class ModelRegistryEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id", nullable = false)
    private Integer id;

    @Column(name = "model_name", nullable = false, length = 50)
    private String modelName;

    @Column(name = "model_version", nullable = false, length = 50)
    private String modelVersion;

    @Column(name = "experiment_id", nullable = true, length = 50)
    private String experimentId;

    @Column(name = "dataset_version", nullable = true, length = 20)
    private String datasetVersion;

    @JdbcTypeCode(SqlTypes.ENUM)
    @Column(name = "status", nullable = false, columnDefinition = "enum('Candidate','Production','Archived')")
    private String status;

    @Column(name = "f1_score", nullable = true, precision = 5, scale = 4)
    private BigDecimal f1Score;

    @Column(name = "ndcg_at_5", nullable = true, precision = 5, scale = 4)
    private BigDecimal ndcgAt5;

    @JdbcTypeCode(SqlTypes.ENUM)
    @Column(name = "validation_status", nullable = false, columnDefinition = "enum('UNVALIDATED','VALIDATED','DEPRECATED')")
    private String validationStatus;

    @Column(name = "created_at", nullable = true, columnDefinition = "datetime", insertable = false, updatable = false)
    private LocalDateTime createdAt;

    @Column(name = "promoted_at", nullable = true, columnDefinition = "datetime")
    private LocalDateTime promotedAt;

    public Integer getId() {
        return id;
    }

    public void setId(Integer id) {
        this.id = id;
    }

    public String getModelName() {
        return modelName;
    }

    public void setModelName(String modelName) {
        this.modelName = modelName;
    }

    public String getModelVersion() {
        return modelVersion;
    }

    public void setModelVersion(String modelVersion) {
        this.modelVersion = modelVersion;
    }

    public String getExperimentId() {
        return experimentId;
    }

    public void setExperimentId(String experimentId) {
        this.experimentId = experimentId;
    }

    public String getDatasetVersion() {
        return datasetVersion;
    }

    public void setDatasetVersion(String datasetVersion) {
        this.datasetVersion = datasetVersion;
    }

    public String getStatus() {
        return status;
    }

    public void setStatus(String status) {
        this.status = status;
    }

    public BigDecimal getF1Score() {
        return f1Score;
    }

    public void setF1Score(BigDecimal f1Score) {
        this.f1Score = f1Score;
    }

    public BigDecimal getNdcgAt5() {
        return ndcgAt5;
    }

    public void setNdcgAt5(BigDecimal ndcgAt5) {
        this.ndcgAt5 = ndcgAt5;
    }

    public String getValidationStatus() {
        return validationStatus;
    }

    public void setValidationStatus(String validationStatus) {
        this.validationStatus = validationStatus;
    }

    public LocalDateTime getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(LocalDateTime createdAt) {
        this.createdAt = createdAt;
    }

    public LocalDateTime getPromotedAt() {
        return promotedAt;
    }

    public void setPromotedAt(LocalDateTime promotedAt) {
        this.promotedAt = promotedAt;
    }

}
