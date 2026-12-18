package com.career.entity;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "skill_aliases", uniqueConstraints = @UniqueConstraint(name = "uk_skill_alias", columnNames = {"skill_id", "alias_name"}))
public class SkillAliasEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "skill_id", nullable = false)
    private SkillEntity skill;

    @Column(name = "alias_name", nullable = false, length = 100)
    private String aliasName;

    @Column(name = "created_at", insertable = false, updatable = false)
    private LocalDateTime createdAt;

    protected SkillAliasEntity() { }

    public SkillAliasEntity(SkillEntity skill, String aliasName) {
        this.skill = skill;
        this.aliasName = aliasName;
    }

    public Long getId() { return id; }
    public SkillEntity getSkill() { return skill; }
    public String getAliasName() { return aliasName; }
    public void setAliasName(String aliasName) { this.aliasName = aliasName; }
    public LocalDateTime getCreatedAt() { return createdAt; }
}
