package com.career.repository;

import com.career.entity.UserSkillEntity;
import org.springframework.data.jpa.repository.JpaRepository;

public interface UserSkillRepository extends JpaRepository<UserSkillEntity, Integer> {
}
