package com.career.repository;

import com.career.entity.ResumeEntity;
import com.career.entity.UserEntity;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.jdbc.AutoConfigureTestDatabase;
import org.springframework.boot.test.autoconfigure.orm.jpa.DataJpaTest;
import org.springframework.test.context.TestPropertySource;

import static org.junit.jupiter.api.Assertions.*;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@TestPropertySource(properties = {
        "spring.datasource.url=jdbc:h2:mem:resume_repository_test;MODE=MySQL;DATABASE_TO_LOWER=TRUE;DB_CLOSE_DELAY=-1",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.datasource.driver-class-name=org.h2.Driver",
        "spring.jpa.hibernate.ddl-auto=create-drop",
        "spring.jpa.database-platform=org.hibernate.dialect.H2Dialect",
        "spring.sql.init.mode=never"
})
class ResumeRepositoryIntegrationTest {
    @Autowired private ResumeRepository resumes;
    @Autowired private UserRepository users;

    @Test
    void persistsResumeMetadataAndRestrictsLookupToItsOwner() {
        UserEntity owner = users.saveAndFlush(new UserEntity("resume-owner", "resume-owner@example.invalid", "hash", "student"));
        UserEntity otherUser = users.saveAndFlush(new UserEntity("resume-other", "resume-other@example.invalid", "hash", "student"));
        ResumeEntity saved = resumes.saveAndFlush(new ResumeEntity(owner, "candidate.pdf", "random_candidate.pdf",
                "pdf", 2048, "completed"));
        saved.setExtractedText("Candidate resume text long enough to store.");
        saved = resumes.saveAndFlush(saved);

        ResumeEntity reloaded = resumes.findByIdAndUser_Id(saved.getId(), owner.getId()).orElseThrow();

        assertEquals("candidate.pdf", reloaded.getOriginalFilename());
        assertEquals("pdf", reloaded.getFileType());
        assertEquals(2048, reloaded.getFileSize());
        assertEquals("completed", reloaded.getProcessingStatus());
        assertEquals("Candidate resume text long enough to store.", reloaded.getExtractedText());
        assertTrue(resumes.findByIdAndUser_Id(saved.getId(), otherUser.getId()).isEmpty());
    }
}
