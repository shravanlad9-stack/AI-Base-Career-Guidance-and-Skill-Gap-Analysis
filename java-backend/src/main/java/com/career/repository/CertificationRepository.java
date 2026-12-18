package com.career.repository;

import com.career.entity.CertificationEntity;
import org.springframework.data.jpa.repository.JpaRepository;

public interface CertificationRepository extends JpaRepository<CertificationEntity, Integer> {
}
