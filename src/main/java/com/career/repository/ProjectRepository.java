package com.career.repository;

import com.career.entity.ProjectEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface ProjectRepository extends JpaRepository<ProjectEntity, Long> {
    List<ProjectEntity> findByUser_IdOrderByCreatedAtDesc(Long userId);
    Optional<ProjectEntity> findByIdAndUser_Id(Long id, Long userId);
}
