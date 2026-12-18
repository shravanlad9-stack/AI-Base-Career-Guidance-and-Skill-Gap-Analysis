package com.career.repository;

import com.career.entity.RoadmapNodeEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface RoadmapNodeRepository extends JpaRepository<RoadmapNodeEntity, Long> {
    List<RoadmapNodeEntity> findByRoadmap_IdOrderByStepNumberAsc(Long roadmapId);
    Optional<RoadmapNodeEntity> findByIdAndRoadmap_User_Id(Long id, Long userId);
}
