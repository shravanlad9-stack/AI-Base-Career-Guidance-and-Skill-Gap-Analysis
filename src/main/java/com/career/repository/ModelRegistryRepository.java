package com.career.repository;

import com.career.entity.ModelRegistryEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface ModelRegistryRepository extends JpaRepository<ModelRegistryEntity, Long> {
    Optional<ModelRegistryEntity> findFirstByStatusOrderByPromotedAtDesc(String status);
    List<ModelRegistryEntity> findAllByOrderByCreatedAtDesc();
}
