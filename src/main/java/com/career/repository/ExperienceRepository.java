package com.career.repository;

import com.career.entity.ExperienceEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface ExperienceRepository extends JpaRepository<ExperienceEntity, Long> {
    List<ExperienceEntity> findByUser_IdOrderByStartDateDesc(Long userId);
    Optional<ExperienceEntity> findByIdAndUser_Id(Long id, Long userId);
}
