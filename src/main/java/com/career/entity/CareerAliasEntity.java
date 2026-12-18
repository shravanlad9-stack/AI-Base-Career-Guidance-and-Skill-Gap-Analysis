package com.career.entity;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "career_aliases", uniqueConstraints = @UniqueConstraint(name = "uk_career_alias", columnNames = {"career_id", "alias_name"}))
public class CareerAliasEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "career_id", nullable = false)
    private CareerEntity career;

    @Column(name = "alias_name", nullable = false, length = 100)
    private String aliasName;

    @Column(name = "created_at", insertable = false, updatable = false)
    private LocalDateTime createdAt;

    protected CareerAliasEntity() { }

    public CareerAliasEntity(CareerEntity career, String aliasName) {
        this.career = career;
        this.aliasName = aliasName;
    }

    public Long getId() { return id; }
    public CareerEntity getCareer() { return career; }
    public String getAliasName() { return aliasName; }
    public void setAliasName(String aliasName) { this.aliasName = aliasName; }
    public LocalDateTime getCreatedAt() { return createdAt; }
}
