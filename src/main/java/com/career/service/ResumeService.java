package com.career.service;

import com.career.config.CareerAiProperties;
import com.career.entity.ResumeEntity;
import com.career.entity.UserEntity;
import com.career.nlp.SkillNormalizer;
import com.career.repository.ResumeRepository;
import com.career.repository.SqlAccess;
import com.career.repository.UserRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.file.*;
import java.util.*;

@Service
public class ResumeService {
    private static final Logger logger = LoggerFactory.getLogger(ResumeService.class);
    private final CareerAiProperties properties;
    private final ResumeUploadService uploadService;
    private final ResumeProcessingService processingService;
    private final SkillExtractionService skillExtraction;
    private final SkillPersistenceService skillPersistence;
    private final SkillNormalizer normalizer;
    private final SqlAccess sql;
    private final UserRepository users;
    private final ResumeRepository resumes;

    public ResumeService(CareerAiProperties properties, ResumeUploadService uploadService,
                         ResumeProcessingService processingService, SkillExtractionService skillExtraction,
                         SkillPersistenceService skillPersistence, SkillNormalizer normalizer,
                         SqlAccess sql, UserRepository users, ResumeRepository resumes) {
        this.properties = properties; this.uploadService = uploadService; this.processingService = processingService;
        this.skillExtraction = skillExtraction; this.skillPersistence = skillPersistence; this.normalizer = normalizer;
        this.sql = sql; this.users = users; this.resumes = resumes;
    }

    @Transactional
    public UploadResult upload(long userId, MultipartFile file) {
        ResumeUploadService.StoredResume stored;
        try {
            stored = uploadService.store(file);
        } catch (ResumeUploadService.UploadException e) {
            return UploadResult.failure(e.getMessage());
        }

        ResumeEntity resume;
        try {
            UserEntity user = users.findById(userId).orElseThrow();
            resume = resumes.saveAndFlush(new ResumeEntity(user, stored.originalFilename(), stored.storedFilename(),
                    stored.extension(), stored.size(), "processing"));
        } catch (Exception e) {
            uploadService.deleteStoredFile(stored);
            logger.error("Could not create resume metadata for account {}", userId, e);
            return UploadResult.failure("Failed to save file to server storage.");
        }

        try {
            String text = processingService.process(stored.path(), stored.extension());
            resume.setExtractedText(text);
            resume.setProcessingStatus("completed");
            resumes.save(resume);
            List<Map<String, Object>> normalized = skillExtraction.extractAndNormalize(text);
            skillPersistence.synchronizeResumeSkills(userId, normalized);
            logActivity(userId, "RESUME_ANALYZED", "Resume Uploaded & Processed",
                    "Uploaded " + stored.originalFilename() + " - " + normalized.size() + " canonical skills identified");
            return UploadResult.success(resultMap(resume, text, normalized));
        } catch (ResumeProcessingException e) {
            resume.setProcessingStatus("failed");
            resumes.save(resume);
            return UploadResult.failure(e.getMessage());
        } catch (Exception e) {
            logger.error("Unexpected resume processing failure for record {}", resume.getId(), e);
            resume.setProcessingStatus("failed");
            resumes.save(resume);
            return UploadResult.failure("Unable to process this resume. Please check the file format.");
        }
    }

    @Transactional
    public UploadResult reprocess(long userId, long resumeId) {
        ResumeEntity resume = resumes.findByIdAndUser_Id(resumeId, userId).orElse(null);
        if (resume == null) return UploadResult.failure("Resume not found.");
        Path folder = properties.getUploadDirectory().toAbsolutePath().normalize();
        Path file = folder.resolve(resume.getStoredFilename()).normalize();
        if (!file.startsWith(folder) || !Files.isRegularFile(file)) return UploadResult.failure("Stored resume file is unavailable.");
        try {
            resume.setProcessingStatus("processing"); resumes.save(resume);
            String text = processingService.process(file, resume.getFileType());
            resume.setExtractedText(text); resume.setProcessingStatus("completed"); resumes.save(resume);
            List<Map<String, Object>> normalized = skillExtraction.extractAndNormalize(text);
            skillPersistence.synchronizeResumeSkills(userId, normalized);
            return UploadResult.success(resultMap(resume, text, normalized));
        } catch (Exception e) {
            logger.warn("Resume reprocessing failed for record {}", resumeId, e);
            resume.setProcessingStatus("failed"); resumes.save(resume);
            return UploadResult.failure(e instanceof ResumeProcessingException ? e.getMessage()
                    : "Unable to process this resume. Please check the file format.");
        }
    }

    @Transactional
    public boolean delete(long userId, long resumeId) {
        ResumeEntity resume = resumes.findByIdAndUser_Id(resumeId, userId).orElse(null);
        if (resume == null) return false;
        Path folder = properties.getUploadDirectory().toAbsolutePath().normalize();
        Path file = folder.resolve(resume.getStoredFilename()).normalize();
        resumes.delete(resume);
        try { if (file.startsWith(folder)) Files.deleteIfExists(file); } catch (IOException ignored) { }
        if (resumes.findByUser_IdOrderByUploadedAtDesc(userId).isEmpty()) skillPersistence.deleteResumeSkills(userId);
        return true;
    }

    @Transactional(readOnly = true)
    public List<Map<String, Object>> listOwned(long userId) {
        return resumes.findByUser_IdOrderByUploadedAtDesc(userId).stream().map(this::resumeMap).toList();
    }

    @Transactional(readOnly = true)
    public Map<String, Object> getOwned(long userId, long resumeId) {
        return resumes.findByIdAndUser_Id(resumeId, userId).map(this::resumeMap).orElse(null);
    }

    public Map<String, Object> getAny(long resumeId) {
        return sql.one("SELECT r.*,u.username,u.email FROM resumes r JOIN users u ON u.id=r.user_id WHERE r.id=?", resumeId);
    }

    public Path filePath(String storedFilename) {
        if (storedFilename == null || storedFilename.isBlank()) throw new IllegalArgumentException("Invalid stored filename.");
        Path root = properties.getUploadDirectory().toAbsolutePath().normalize();
        Path file = root.resolve(storedFilename).normalize();
        if (!file.startsWith(root)) throw new IllegalArgumentException("Invalid stored filename.");
        return file;
    }

    public List<Map<String, Object>> extractTextSkills(String text) {
        return skillExtraction.extractAndNormalize(text);
    }

    @Transactional
    public void synchronizeConfirmedSkills(long userId, List<String> skillNames) {
        List<Map<String, Object>> items = new ArrayList<>();
        for (String name : skillNames == null ? List.<String>of() : skillNames) {
            String canonical = normalizer.normalizeSkill(name);
            if (!canonical.isBlank()) items.add(Map.of("skill_name", canonical, "canonical_name", canonical, "category", "Technical"));
        }
        skillPersistence.synchronizeResumeSkills(userId, items);
    }

    private Map<String, Object> resultMap(ResumeEntity resume, String text, List<Map<String, Object>> skills) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("id", resume.getId()); result.put("filename", resume.getOriginalFilename()); result.put("original_filename", resume.getOriginalFilename());
        result.put("stored_filename", resume.getStoredFilename()); result.put("file_type", resume.getFileType()); result.put("file_size", resume.getFileSize());
        result.put("processing_status", resume.getProcessingStatus()); result.put("status", resume.getProcessingStatus());
        result.put("extracted_text", text); result.put("extracted_text_preview", text.substring(0, Math.min(500, text.length())));
        result.put("extracted_text_length", text.length()); result.put("word_count", text.isBlank() ? 0 : text.split("\\s+").length);
        result.put("skill_count", skills.size()); result.put("skills", skills); result.put("uploaded_at", resume.getUploadedAt());
        return result;
    }

    private void logActivity(long userId, String type, String title, String description) {
        sql.update("INSERT INTO activity_logs (user_id,activity_type,title,description) VALUES (?,?,?,?)", userId, type, title, description);
    }

    private Map<String, Object> resumeMap(ResumeEntity resume) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("id", resume.getId());
        result.put("user_id", resume.getUser().getId());
        result.put("original_filename", resume.getOriginalFilename());
        result.put("stored_filename", resume.getStoredFilename());
        result.put("file_type", resume.getFileType());
        result.put("file_size", resume.getFileSize());
        result.put("extracted_text", resume.getExtractedText());
        result.put("processing_status", resume.getProcessingStatus());
        result.put("uploaded_at", resume.getUploadedAt());
        return result;
    }

    public record UploadResult(boolean success, String message, Map<String, Object> resume) {
        public static UploadResult success(Map<String, Object> resume) { return new UploadResult(true, "Resume uploaded, extracted, and skills normalized successfully.", resume); }
        public static UploadResult failure(String message) { return new UploadResult(false, message, Map.of()); }
    }
}
