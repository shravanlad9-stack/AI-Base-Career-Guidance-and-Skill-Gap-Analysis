package com.career.controller;

import com.career.matching.OnnxSbertService;
import com.career.repository.SqlAccess;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.lang.management.ManagementFactory;
import java.lang.management.OperatingSystemMXBean;
import java.util.LinkedHashMap;
import java.util.Map;

@RestController
public class HealthController {
    private static final Logger log = LoggerFactory.getLogger(HealthController.class);
    private final SqlAccess sql;
    private final OnnxSbertService sbert;

    public HealthController(SqlAccess sql, OnnxSbertService sbert) {
        this.sql = sql;
        this.sbert = sbert;
    }

    @GetMapping({"/health", "/api/health"})
    public Map<String, Object> health() {
        Map<String, Object> result = new LinkedHashMap<>();
        boolean db = true;
        long dbLatencyMs = 0L;
        long dbStart = System.nanoTime();
        try {
            sql.count("SELECT 1");
            dbLatencyMs = (System.nanoTime() - dbStart) / 1_000_000L;
        } catch (RuntimeException e) {
            db = false;
            log.error("Health check database connectivity failure: {}", e.getMessage());
        }
        result.put("status", db ? "UP" : "DEGRADED");
        result.put("database", db ? "connected" : "unavailable");
        result.put("database_latency_ms", dbLatencyMs);
        result.put("sbert_available", sbert.isAvailable());
        result.put("sbert_status", sbert.getStatus());
        result.put("sbert_model", sbert.getModelName());
        result.put("embedding_dimension", sbert.getEmbeddingDimension());
        result.put("sbert_metrics", sbert.getMetrics());
        result.put("jvm", jvmStats());
        return result;
    }

    private Map<String, Object> jvmStats() {
        Runtime runtime = Runtime.getRuntime();
        long usedBytes = runtime.totalMemory() - runtime.freeMemory();
        long maxBytes = runtime.maxMemory();
        OperatingSystemMXBean os = ManagementFactory.getOperatingSystemMXBean();
        double systemLoad = os.getSystemLoadAverage();
        Map<String, Object> jvm = new LinkedHashMap<>();
        jvm.put("memory_used_mb", usedBytes / (1024 * 1024));
        jvm.put("memory_max_mb", maxBytes / (1024 * 1024));
        jvm.put("available_processors", runtime.availableProcessors());
        jvm.put("system_load_average", systemLoad < 0 ? null : Math.round(systemLoad * 100.0) / 100.0);
        jvm.put("uptime_seconds", ManagementFactory.getRuntimeMXBean().getUptime() / 1000L);
        return jvm;
    }
}
