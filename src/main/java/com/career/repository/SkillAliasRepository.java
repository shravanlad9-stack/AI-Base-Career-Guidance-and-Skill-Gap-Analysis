package com.career.repository;

import com.career.entity.SkillAliasEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface SkillAliasRepository extends JpaRepository<SkillAliasEntity, Long> {
    List<SkillAliasEntity> findBySkill_IdOrderByAliasNameAsc(Long skillId);
    Optional<SkillAliasEntity> findByAliasNameIgnoreCase(String aliasName);
}
