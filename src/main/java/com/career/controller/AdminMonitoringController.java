package com.career.controller;

import com.career.config.CareerAiProperties;
import com.career.matching.OnnxSbertService;
import com.career.repository.SqlAccess;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.stream.Stream;

/**
 * Admin-only operational monitoring and SBERT model reload endpoints.
 */
@RestController
@RequestMapping("/api/admin")
public class AdminMonitoringController {
    private static final Logger log = LoggerFactory.getLogger(AdminMonitoringController.class);
    private final OnnxSbertService sbert;
    private final CareerAiProperties properties;
    private final SqlAccess sql;

    public AdminMonitoringController(OnnxSbertService sbert, CareerAiProperties properties, SqlAccess sql) {
        this.sbert = sbert;
        this.properties = properties;
        this.sql = sql;
    }

    @GetMapping("/monitoring")
    public Map<String, Object> overview() {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("success", true);
        result.put("sbert", sbert.getMetrics());
        result.put("storage", storageStats());
        result.put("database_counts", Map.of(
                "resumes_total", safeCount("SELECT COUNT(*) FROM resumes"),
                "resumes_failed", safeCount("SELECT COUNT(*) FROM resumes WHERE processing_status='failed'")
        ));
        return result;
    }

    @PostMapping("/sbert/reload")
    public Map<String, Object> reloadSbert() {
        log.info("Administrator triggered SBERT ONNX model reload.");
        boolean available = sbert.reload();
        return Map.of(
                "success", available,
                "sbert", sbert.getMetrics()
        );
    }

    private long safeCount(String query) {
        try {
            return sql.count(query);
        } catch (RuntimeException e) {
            return -1L;
        }
    }

    private Map<String, Object> storageStats() {
        Path uploadDir = properties.getUploadDirectory().toAbsolutePath().normalize();
        long fileCount = 0L;
        long totalBytes = 0L;
        if (Files.isDirectory(uploadDir)) {
            try (Stream<Path> walk = Files.list(uploadDir)) {
                for (Path p : walk.toList()) {
                    if (Files.isRegularFile(p) && !".gitkeep".equals(p.getFileName().toString())) {
                        fileCount++;
                        totalBytes += Files.size(p);
                    }
                }
            } catch (IOException e) {
                log.warn("Unable to inspect upload directory {}: {}", uploadDir, e.getMessage());
            }
        }
        return Map.of(
                "upload_directory", uploadDir.toString(),
                "file_count", fileCount,
                "total_size_mb", Math.round((totalBytes / (1024.0 * 1024.0)) * 100.0) / 100.0
        );
    }
}
