package com.career.controller;

import com.career.matching.OnnxSbertService;
import com.career.repository.SqlAccess;
import org.junit.jupiter.api.Test;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class HealthControllerTest {
    @Test
    void reportsUpWithJvmAndSbertMetricsWhenDatabaseResponds() {
        SqlAccess sql = mock(SqlAccess.class);
        OnnxSbertService sbert = mock(OnnxSbertService.class);
        when(sql.count("SELECT 1")).thenReturn(1L);
        when(sbert.isAvailable()).thenReturn(true);
        when(sbert.getStatus()).thenReturn("ready");
        when(sbert.getModelName()).thenReturn("sentence-transformers/all-MiniLM-L6-v2");
        when(sbert.getEmbeddingDimension()).thenReturn(384);
        when(sbert.getMetrics()).thenReturn(Map.of("available", true, "inference_count", 3L));

        HealthController controller = new HealthController(sql, sbert);
        Map<String, Object> result = controller.health();

        assertEquals("UP", result.get("status"));
        assertEquals("connected", result.get("database"));
        assertEquals(true, result.get("sbert_available"));
        assertInstanceOf(Map.class, result.get("jvm"));
        assertInstanceOf(Map.class, result.get("sbert_metrics"));
    }

    @Test
    void reportsDegradedWhenDatabaseProbeThrows() {
        SqlAccess sql = mock(SqlAccess.class);
        OnnxSbertService sbert = mock(OnnxSbertService.class);
        when(sql.count("SELECT 1")).thenThrow(new RuntimeException("connection refused"));
        when(sbert.isAvailable()).thenReturn(false);
        when(sbert.getStatus()).thenReturn("model file missing");
        when(sbert.getModelName()).thenReturn("sentence-transformers/all-MiniLM-L6-v2");
        when(sbert.getEmbeddingDimension()).thenReturn(384);
        when(sbert.getMetrics()).thenReturn(Map.of("available", false));

        HealthController controller = new HealthController(sql, sbert);
        Map<String, Object> result = controller.health();

        assertEquals("DEGRADED", result.get("status"));
        assertEquals("unavailable", result.get("database"));
    }
}
