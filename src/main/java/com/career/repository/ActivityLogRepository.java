package com.career.repository;

import com.career.entity.ActivityLogEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;

public interface ActivityLogRepository extends JpaRepository<ActivityLogEntity, Long> {
    List<ActivityLogEntity> findTop20ByUser_IdOrderByCreatedAtDescIdDesc(Long userId);
}
