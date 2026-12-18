package com.career.entity;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "resumes")
public class ResumeEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) private Long id;
    @ManyToOne(fetch = FetchType.LAZY, optional = false) @JoinColumn(name = "user_id", nullable = false) private UserEntity user;
    @Column(name = "original_filename", nullable = false) private String originalFilename;
    @Column(name = "stored_filename", nullable = false) private String storedFilename;
    @Column(name = "file_type", nullable = false, length = 10) private String fileType;
    @Column(name = "file_size", nullable = false) private int fileSize;
    @Column(name = "extracted_text", columnDefinition = "LONGTEXT") private String extractedText;
    @Column(name = "processing_status", nullable = false, length = 20) private String processingStatus = "uploaded";
    @Column(name = "uploaded_at", insertable = false, updatable = false) private LocalDateTime uploadedAt;
    @Column(name = "updated_at", insertable = false, updatable = false) private LocalDateTime updatedAt;
    protected ResumeEntity() { }
    public ResumeEntity(UserEntity user, String originalFilename, String storedFilename, String fileType, int fileSize, String status) {
        this.user = user; this.originalFilename = originalFilename; this.storedFilename = storedFilename;
        this.fileType = fileType; this.fileSize = fileSize; this.processingStatus = status;
    }
    public Long getId() { return id; }
    public UserEntity getUser() { return user; }
    public String getOriginalFilename() { return originalFilename; }
    public String getStoredFilename() { return storedFilename; }
    public String getFileType() { return fileType; }
    public int getFileSize() { return fileSize; }
    public String getExtractedText() { return extractedText; }
    public void setExtractedText(String extractedText) { this.extractedText = extractedText; }
    public String getProcessingStatus() { return processingStatus; }
    public void setProcessingStatus(String processingStatus) { this.processingStatus = processingStatus; }
    public LocalDateTime getUploadedAt() { return uploadedAt; }
}
