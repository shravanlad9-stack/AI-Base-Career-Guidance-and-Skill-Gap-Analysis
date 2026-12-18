package com.career.repository;

import com.career.entity.RecommendationEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface RecommendationRepository extends JpaRepository<RecommendationEntity, Long> {
    List<RecommendationEntity> findByUser_IdOrderByRecommendationRankAsc(Long userId);
    Optional<RecommendationEntity> findByUser_IdAndCareer_Id(Long userId, Long careerId);
}
