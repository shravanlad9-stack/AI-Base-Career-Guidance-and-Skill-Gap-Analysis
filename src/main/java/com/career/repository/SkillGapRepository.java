package com.career.repository;

import com.career.entity.SkillGapEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;

public interface SkillGapRepository extends JpaRepository<SkillGapEntity, Long> {
    List<SkillGapEntity> findByAnalysis_IdOrderByPriorityScoreDesc(Long analysisId);
    List<SkillGapEntity> findByUser_IdAndCareer_IdOrderByPriorityScoreDesc(Long userId, Long careerId);
}
