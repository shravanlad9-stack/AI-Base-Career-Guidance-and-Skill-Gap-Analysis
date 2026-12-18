package com.career.repository;

import com.career.entity.ModelRegistryEntity;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ModelRegistryRepository extends JpaRepository<ModelRegistryEntity, Integer> {
}
