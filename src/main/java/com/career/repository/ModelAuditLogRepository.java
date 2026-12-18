package com.career.repository;

import com.career.entity.ModelAuditLogEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;

public interface ModelAuditLogRepository extends JpaRepository<ModelAuditLogEntity, Long> {
    List<ModelAuditLogEntity> findByModelIdOrderByTimestampDesc(Long modelId);
}
