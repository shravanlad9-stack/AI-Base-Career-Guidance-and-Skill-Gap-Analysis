package com.career.monitoring;

import com.career.matching.OnnxSbertService;
import org.junit.jupiter.api.Test;
import org.springframework.boot.actuate.health.Health;
import org.springframework.boot.actuate.health.Status;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class SbertHealthIndicatorTest {
    @Test
    void reportsUpWhenSbertReadyAndOutOfServiceWhenUnavailable() {
        OnnxSbertService sbert = mock(OnnxSbertService.class);
        when(sbert.isAvailable()).thenReturn(true);
        when(sbert.getMetrics()).thenReturn(Map.of("status", "ready", "inference_count", 5L));

        SbertHealthIndicator indicator = new SbertHealthIndicator(sbert);
        Health up = indicator.health();
        assertEquals(Status.UP, up.getStatus());
        assertEquals(5L, up.getDetails().get("inference_count"));

        when(sbert.isAvailable()).thenReturn(false);
        when(sbert.getMetrics()).thenReturn(Map.of("status", "model file missing"));
        Health down = indicator.health();
        assertEquals(Status.OUT_OF_SERVICE, down.getStatus());
    }
}
