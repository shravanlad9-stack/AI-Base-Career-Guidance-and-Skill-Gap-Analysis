package com.career.repository;

import com.career.entity.ModelAuditLogEntity;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ModelAuditLogRepository extends JpaRepository<ModelAuditLogEntity, Integer> {
}
