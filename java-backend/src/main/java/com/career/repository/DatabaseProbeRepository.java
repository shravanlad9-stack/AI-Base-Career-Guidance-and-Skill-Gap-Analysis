package com.career.repository;

import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import org.springframework.stereotype.Repository;

@Repository
public class DatabaseProbeRepository {
    @PersistenceContext
    private EntityManager entityManager;

    public void executeReadOnlyProbe() {
        entityManager.createNativeQuery("SELECT 1").getSingleResult();
    }
}
