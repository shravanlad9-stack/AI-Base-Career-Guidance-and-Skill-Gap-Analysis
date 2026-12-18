package com.career.service;

import com.career.repository.DatabaseProbeRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class DatabaseHealthService {
    private final DatabaseProbeRepository databaseProbeRepository;

    public DatabaseHealthService(DatabaseProbeRepository databaseProbeRepository) {
        this.databaseProbeRepository = databaseProbeRepository;
    }

    @Transactional(readOnly = true)
    public boolean isDatabaseAvailable() {
        try {
            databaseProbeRepository.executeReadOnlyProbe();
            return true;
        } catch (RuntimeException exception) {
            return false;
        }
    }
}
