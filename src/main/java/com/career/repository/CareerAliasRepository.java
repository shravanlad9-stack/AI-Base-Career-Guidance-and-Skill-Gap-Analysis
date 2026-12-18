package com.career.repository;

import com.career.entity.CareerAliasEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;

public interface CareerAliasRepository extends JpaRepository<CareerAliasEntity, Long> {
    List<CareerAliasEntity> findByCareer_IdOrderByAliasNameAsc(Long careerId);
    Optional<CareerAliasEntity> findByAliasNameIgnoreCase(String aliasName);
}
