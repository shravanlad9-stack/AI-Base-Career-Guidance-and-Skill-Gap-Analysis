package com.career.entity;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "model_audit_logs")
public class ModelAuditLogEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "model_id", nullable = false)
    private Long modelId;

    @Column(name = "admin_id", nullable = false)
    private Long adminId;

    @Column(nullable = false, length = 30)
    private String action;

    @Column(name = "experiment_id", length = 50)
    private String experimentId;

    @Column(columnDefinition = "TEXT")
    private String notes;

    @Column(insertable = false, updatable = false)
    private LocalDateTime timestamp;

    protected ModelAuditLogEntity() { }

    public ModelAuditLogEntity(Long modelId, Long adminId, String action, String notes) {
        this.modelId = modelId;
        this.adminId = adminId;
        this.action = action;
        this.notes = notes;
    }

    public Long getId() { return id; }
    public Long getModelId() { return modelId; }
    public void setModelId(Long modelId) { this.modelId = modelId; }
    public Long getAdminId() { return adminId; }
    public void setAdminId(Long adminId) { this.adminId = adminId; }
    public String getAction() { return action; }
    public void setAction(String action) { this.action = action; }
    public String getExperimentId() { return experimentId; }
    public void setExperimentId(String experimentId) { this.experimentId = experimentId; }
    public String getNotes() { return notes; }
    public void setNotes(String notes) { this.notes = notes; }
    public LocalDateTime getTimestamp() { return timestamp; }
}
