package com.career.repository;

import com.career.entity.EducationEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface EducationRepository extends JpaRepository<EducationEntity, Long> {
    List<EducationEntity> findByUser_IdOrderByEndYearDescStartYearDesc(Long userId);
    Optional<EducationEntity> findByIdAndUser_Id(Long id, Long userId);
}
