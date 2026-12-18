package com.career.repository;

import com.career.entity.LearningResourceEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;

public interface LearningResourceRepository extends JpaRepository<LearningResourceEntity, Long> {
    List<LearningResourceEntity> findBySkill_IdOrderByDifficultyAscTitleAsc(Long skillId);
}
