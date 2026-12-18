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
@Table(name = "model_audit_logs")
@DynamicInsert
public class ModelAuditLogEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id", nullable = false)
    private Integer id;

    @Column(name = "model_id", nullable = false)
    private Integer modelId;

    @Column(name = "admin_id", nullable = false)
    private Integer adminId;

    @JdbcTypeCode(SqlTypes.ENUM)
    @Column(name = "action", nullable = false, columnDefinition = "enum('PROMOTED','ROLLED_BACK','ARCHIVED')")
    private String action;

    @Column(name = "experiment_id", nullable = true, length = 50)
    private String experimentId;

    @JdbcTypeCode(SqlTypes.LONGVARCHAR)
    @Column(name = "notes", nullable = true, columnDefinition = "text")
    private String notes;

    @Column(name = "timestamp", nullable = true, columnDefinition = "datetime", insertable = false, updatable = false)
    private LocalDateTime timestamp;

    public Integer getId() {
        return id;
    }

    public void setId(Integer id) {
        this.id = id;
    }

    public Integer getModelId() {
        return modelId;
    }

    public void setModelId(Integer modelId) {
        this.modelId = modelId;
    }

    public Integer getAdminId() {
        return adminId;
    }

    public void setAdminId(Integer adminId) {
        this.adminId = adminId;
    }

    public String getAction() {
        return action;
    }

    public void setAction(String action) {
        this.action = action;
    }

    public String getExperimentId() {
        return experimentId;
    }

    public void setExperimentId(String experimentId) {
        this.experimentId = experimentId;
    }

    public String getNotes() {
        return notes;
    }

    public void setNotes(String notes) {
        this.notes = notes;
    }

    public LocalDateTime getTimestamp() {
        return timestamp;
    }

    public void setTimestamp(LocalDateTime timestamp) {
        this.timestamp = timestamp;
    }

}
