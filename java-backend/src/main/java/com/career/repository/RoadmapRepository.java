package com.career.repository;

import com.career.entity.RoadmapEntity;
import org.springframework.data.jpa.repository.JpaRepository;

public interface RoadmapRepository extends JpaRepository<RoadmapEntity, Integer> {
}
