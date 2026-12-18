package com.career.repository;

import com.career.entity.RoadmapEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface RoadmapRepository extends JpaRepository<RoadmapEntity, Long> {
    List<RoadmapEntity> findByUser_IdOrderByUpdatedAtDesc(Long userId);
    Optional<RoadmapEntity> findByUser_IdAndCareer_Id(Long userId, Long careerId);
}
