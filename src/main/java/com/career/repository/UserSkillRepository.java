package com.career.repository;

import com.career.entity.UserSkillEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;

public interface UserSkillRepository extends JpaRepository<UserSkillEntity, Long> {
    List<UserSkillEntity> findByUser_IdOrderBySkill_NameAsc(Long userId);
    List<UserSkillEntity> findByUser_IdAndSource(Long userId, String source);
    java.util.Optional<UserSkillEntity> findByUser_IdAndSkill_Id(Long userId, Long skillId);
}
