package com.career.repository;

import com.career.entity.CareerSkillEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;

public interface CareerSkillRepository extends JpaRepository<CareerSkillEntity, Long> {
    List<CareerSkillEntity> findByCareer_IdOrderByImportanceDescSkill_NameAsc(Long careerId);
    List<CareerSkillEntity> findByCareer_IdAndRequiredTrueOrderByImportanceDescSkill_NameAsc(Long careerId);
    List<CareerSkillEntity> findByCareer_IdAndRequiredFalseOrderByImportanceDescSkill_NameAsc(Long careerId);
}
