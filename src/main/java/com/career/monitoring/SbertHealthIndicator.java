package com.career.monitoring;

import com.career.matching.OnnxSbertService;
import org.springframework.boot.actuate.health.Health;
import org.springframework.boot.actuate.health.HealthIndicator;
import org.springframework.stereotype.Component;

/**
 * Exposes SBERT ONNX model readiness and inference metrics on /actuator/health.
 */
@Component("sbert")
public class SbertHealthIndicator implements HealthIndicator {
    private final OnnxSbertService sbert;

    public SbertHealthIndicator(OnnxSbertService sbert) {
        this.sbert = sbert;
    }

    @Override
    public Health health() {
        Health.Builder builder = sbert.isAvailable() ? Health.up() : Health.outOfService();
        sbert.getMetrics().forEach((key, value) -> {
            if (value != null) {
                builder.withDetail(key, value);
            }
        });
        return builder.build();
    }
}
