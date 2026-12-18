package com.career.repository;

import com.career.entity.CareerInterestEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface CareerInterestRepository extends JpaRepository<CareerInterestEntity, Long> {
    List<CareerInterestEntity> findByUser_IdOrderByCareerNameAsc(Long userId);
    Optional<CareerInterestEntity> findByUser_IdAndCareerNameIgnoreCase(Long userId, String careerName);
}
