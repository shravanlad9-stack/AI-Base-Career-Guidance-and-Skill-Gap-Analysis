package com.career.controller;

import com.career.dto.HealthResponse;
import com.career.service.DatabaseHealthService;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class HealthController {
    private final DatabaseHealthService databaseHealthService;

    public HealthController(DatabaseHealthService databaseHealthService) {
        this.databaseHealthService = databaseHealthService;
    }

    @GetMapping("/health")
    public ResponseEntity<HealthResponse> health() {
        boolean databaseConnected = databaseHealthService.isDatabaseAvailable();
        HealthResponse response = new HealthResponse(
                databaseConnected ? "UP" : "DEGRADED",
                databaseConnected ? "connected" : "unavailable",
                "initialized"
        );
        return ResponseEntity.status(databaseConnected ? HttpStatus.OK : HttpStatus.SERVICE_UNAVAILABLE)
                .body(response);
    }
}
