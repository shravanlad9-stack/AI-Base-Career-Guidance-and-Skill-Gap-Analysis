package com.career.repository;

import com.career.entity.*;
import jakarta.persistence.EntityManagerFactory;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.OneToMany;
import jakarta.persistence.OneToOne;
import jakarta.persistence.metamodel.EntityType;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.jdbc.AutoConfigureTestDatabase;
import org.springframework.boot.test.autoconfigure.orm.jpa.DataJpaTest;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.test.context.TestPropertySource;

import java.lang.reflect.Field;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.Arrays;
import java.util.Set;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.*;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@TestPropertySource(properties = {
        "spring.datasource.url=jdbc:h2:mem:all_entities_jpa_test;MODE=MySQL;DATABASE_TO_LOWER=TRUE;DB_CLOSE_DELAY=-1;INIT=RUNSCRIPT FROM 'classpath:test-schema.sql'",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.datasource.driver-class-name=org.h2.Driver",
        "spring.jpa.hibernate.ddl-auto=none",
        "spring.jpa.database-platform=org.hibernate.dialect.H2Dialect",
        "spring.sql.init.mode=never"
})
class AllEntitiesJpaIntegrationTest {

    @Autowired private EntityManagerFactory emf;
    @Autowired private UserRepository users;
    @Autowired private ProfileRepository profiles;
    @Autowired private EducationRepository educations;
    @Autowired private ExperienceRepository experiences;
    @Autowired private ProjectRepository projects;
    @Autowired private CertificationRepository certifications;
    @Autowired private CareerInterestRepository careerInterests;
    @Autowired private ResumeRepository resumes;
    @Autowired private SkillRepository skills;
    @Autowired private SkillAliasRepository skillAliases;
    @Autowired private UserSkillRepository userSkills;
    @Autowired private CareerRepository careers;
    @Autowired private CareerAliasRepository careerAliases;
    @Autowired private CareerSkillRepository careerSkills;
    @Autowired private RecommendationRepository recommendations;
    @Autowired private SkillGapAnalysisRepository gapAnalyses;
    @Autowired private SkillGapRepository skillGaps;
    @Autowired private RoadmapRepository roadmaps;
    @Autowired private RoadmapNodeRepository roadmapNodes;
    @Autowired private LearningResourceRepository learningResources;
    @Autowired private ActivityLogRepository activityLogs;
    @Autowired private NotificationRepository notifications;
    @Autowired private ModelRegistryRepository modelRegistries;
    @Autowired private ModelAuditLogRepository modelAuditLogs;

    @Test
    void registersAll24EntitiesWithoutCascadeRemoveOrOrphanRemoval() {
        Set<String> entityNames = emf.getMetamodel().getEntities().stream()
                .map(EntityType::getName)
                .collect(Collectors.toSet());
        assertEquals(24, entityNames.size());

        for (EntityType<?> entityType : emf.getMetamodel().getEntities()) {
            for (Field field : entityType.getJavaType().getDeclaredFields()) {
                OneToOne oneToOne = field.getAnnotation(OneToOne.class);
                if (oneToOne != null) {
                    assertFalse(oneToOne.orphanRemoval(), field.getName() + " must not enable orphanRemoval");
                    assertFalse(Arrays.asList(oneToOne.cascade()).contains(jakarta.persistence.CascadeType.REMOVE));
                }
                OneToMany oneToMany = field.getAnnotation(OneToMany.class);
                if (oneToMany != null) {
                    assertFalse(oneToMany.orphanRemoval(), field.getName() + " must not enable orphanRemoval");
                    assertFalse(Arrays.asList(oneToMany.cascade()).contains(jakarta.persistence.CascadeType.REMOVE));
                }
                ManyToOne manyToOne = field.getAnnotation(ManyToOne.class);
                if (manyToOne != null) {
                    assertFalse(Arrays.asList(manyToOne.cascade()).contains(jakarta.persistence.CascadeType.REMOVE));
                }
            }
        }
    }

    @Test
    void persistsAndQueriesAcrossAllDomainEntities() {
        UserEntity user = users.saveAndFlush(new UserEntity("jpa_student", "jpa.student@example.invalid", "$2a$12$hash", "student"));
        ProfileEntity profile = profiles.saveAndFlush(new ProfileEntity(user, "JPA Student", "9999999999"));
        assertEquals(user.getId(), profiles.findByUser_Id(user.getId()).orElseThrow().getUser().getId());
        assertNotNull(profile.getId());

        EducationEntity edu = new EducationEntity(user, "Pune University", "MCA");
        edu.setStartYear(2024);
        edu.setEndYear(2026);
        educations.saveAndFlush(edu);
        assertEquals(1, educations.findByUser_IdOrderByEndYearDescStartYearDesc(user.getId()).size());

        ExperienceEntity exp = new ExperienceEntity(user, "Tech Corp", "Backend Intern");
        exp.setStartDate(LocalDate.of(2025, 1, 1));
        experiences.saveAndFlush(exp);
        assertEquals(1, experiences.findByUser_IdOrderByStartDateDesc(user.getId()).size());

        projects.saveAndFlush(new ProjectEntity(user, "CareerAI"));
        assertEquals(1, projects.findByUser_IdOrderByCreatedAtDesc(user.getId()).size());

        certifications.saveAndFlush(new CertificationEntity(user, "Java Developer"));
        assertEquals(1, certifications.findByUser_IdOrderByIssueDateDesc(user.getId()).size());

        careerInterests.saveAndFlush(new CareerInterestEntity(user, "Backend Developer", "High"));
        assertEquals(1, careerInterests.findByUser_IdOrderByCareerNameAsc(user.getId()).size());

        resumes.saveAndFlush(new ResumeEntity(user, "cv.pdf", "uuid_cv.pdf", "pdf", 1024, "completed"));
        assertEquals(1, resumes.findByUser_IdOrderByUploadedAtDesc(user.getId()).size());

        SkillEntity java = skills.saveAndFlush(new SkillEntity("Java", "Programming"));
        SkillEntity docker = skills.saveAndFlush(new SkillEntity("Docker", "DevOps"));
        skillAliases.saveAndFlush(new SkillAliasEntity(java, "Core Java"));
        assertTrue(skillAliases.findByAliasNameIgnoreCase("core java").isPresent());

        userSkills.saveAndFlush(new UserSkillEntity(user, java, "Advanced", "Profile"));
        assertEquals(1, userSkills.findByUser_IdOrderBySkill_NameAsc(user.getId()).size());

        CareerEntity career = careers.saveAndFlush(new CareerEntity("Backend Developer", "Software", "Builds APIs", "Designs scalable Java APIs"));
        careerAliases.saveAndFlush(new CareerAliasEntity(career, "Backend Engineer"));
        assertTrue(careerAliases.findByAliasNameIgnoreCase("backend engineer").isPresent());

        careerSkills.saveAndFlush(new CareerSkillEntity(career, java, 5, "Intermediate", true));
        careerSkills.saveAndFlush(new CareerSkillEntity(career, docker, 3, "Beginner", false));
        assertEquals(1, careerSkills.findByCareer_IdAndRequiredTrueOrderByImportanceDescSkill_NameAsc(career.getId()).size());
        assertEquals(1, careerSkills.findByCareer_IdAndRequiredFalseOrderByImportanceDescSkill_NameAsc(career.getId()).size());

        recommendations.saveAndFlush(new RecommendationEntity(user, career, new BigDecimal("88.50"), 1));
        assertEquals(1, recommendations.findByUser_IdOrderByRecommendationRankAsc(user.getId()).size());

        SkillGapAnalysisEntity analysis = gapAnalyses.saveAndFlush(new SkillGapAnalysisEntity(user, career, new BigDecimal("75.00"), new BigDecimal("25.00")));
        SkillGapEntity gap = new SkillGapEntity(analysis, user, career, docker, "Missing");
        skillGaps.saveAndFlush(gap);
        assertEquals(1, skillGaps.findByAnalysis_IdOrderByPriorityScoreDesc(analysis.getId()).size());

        RoadmapEntity roadmap = roadmaps.saveAndFlush(new RoadmapEntity(user, career, "Backend Developer Roadmap"));
        roadmapNodes.saveAndFlush(new RoadmapNodeEntity(roadmap, docker, 1, "Deployment"));
        assertEquals(1, roadmapNodes.findByRoadmap_IdOrderByStepNumberAsc(roadmap.getId()).size());

        learningResources.saveAndFlush(new LearningResourceEntity(docker, "Docker Docs", "https://docs.docker.com"));
        assertEquals(1, learningResources.findBySkill_IdOrderByDifficultyAscTitleAsc(docker.getId()).size());

        activityLogs.saveAndFlush(new ActivityLogEntity(user, "RESUME_ANALYZED", "Uploaded CV", "Extracted Java"));
        assertEquals(1, activityLogs.findTop20ByUser_IdOrderByCreatedAtDescIdDesc(user.getId()).size());

        notifications.saveAndFlush(new NotificationEntity(user, "Welcome", "Profile created", "INFO"));
        assertEquals(1L, notifications.countByUser_IdAndReadFalse(user.getId()));

        ModelRegistryEntity model = modelRegistries.saveAndFlush(new ModelRegistryEntity("Hybrid", "career-matcher-v1.0", "Production"));
        modelAuditLogs.saveAndFlush(new ModelAuditLogEntity(model.getId(), user.getId(), "PROMOTED", "Promoted in test"));
        assertTrue(modelRegistries.findFirstByStatusOrderByPromotedAtDesc("Production").isPresent());
        assertEquals(1, modelAuditLogs.findByModelIdOrderByTimestampDesc(model.getId()).size());

        assertThrows(DataIntegrityViolationException.class, () -> {
            userSkills.saveAndFlush(new UserSkillEntity(user, java, "Expert", "Resume"));
        });
    }
}
