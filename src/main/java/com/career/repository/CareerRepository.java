package com.career.repository;

import com.career.entity.CareerEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;

public interface CareerRepository extends JpaRepository<CareerEntity, Long> {
    List<CareerEntity> findByActiveTrueOrderByCareerNameAsc();
}
