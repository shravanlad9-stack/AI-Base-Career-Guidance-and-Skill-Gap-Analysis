package com.career.repository;

import com.career.entity.SkillGapAnalysisEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface SkillGapAnalysisRepository extends JpaRepository<SkillGapAnalysisEntity, Long> {
    List<SkillGapAnalysisEntity> findByUser_IdOrderByAnalyzedAtDesc(Long userId);
    Optional<SkillGapAnalysisEntity> findByUser_IdAndCareer_Id(Long userId, Long careerId);
}
