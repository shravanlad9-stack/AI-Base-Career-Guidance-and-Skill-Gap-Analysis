package com.career.repository;

import com.career.entity.LearningResourceEntity;
import org.springframework.data.jpa.repository.JpaRepository;

public interface LearningResourceRepository extends JpaRepository<LearningResourceEntity, Integer> {
}
