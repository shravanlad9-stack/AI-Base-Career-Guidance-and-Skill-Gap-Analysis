package com.career.repository;

import com.career.entity.ResumeEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface ResumeRepository extends JpaRepository<ResumeEntity, Long> {
    List<ResumeEntity> findByUser_IdOrderByUploadedAtDesc(Long userId);
    Optional<ResumeEntity> findByIdAndUser_Id(Long id, Long userId);
}
