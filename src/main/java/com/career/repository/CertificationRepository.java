package com.career.repository;

import com.career.entity.CertificationEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface CertificationRepository extends JpaRepository<CertificationEntity, Long> {
    List<CertificationEntity> findByUser_IdOrderByIssueDateDesc(Long userId);
    Optional<CertificationEntity> findByIdAndUser_Id(Long id, Long userId);
}
