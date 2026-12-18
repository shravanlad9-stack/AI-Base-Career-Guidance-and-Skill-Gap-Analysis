package com.career.integration;

import org.apache.pdfbox.pdmodel.PDDocument;
import org.apache.pdfbox.pdmodel.PDPage;
import org.apache.pdfbox.pdmodel.PDPageContentStream;
import org.apache.pdfbox.pdmodel.font.PDType1Font;
import org.apache.pdfbox.pdmodel.font.Standard14Fonts;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

import java.io.ByteArrayOutputStream;
import java.nio.file.Path;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/**
 * Full-stack MockMvc + Spring Security + H2(MySQL mode) integration test
 * covering registration, login, resume upload/NLP, matching, skill gap,
 * roadmap, dashboard, authorization, CSRF, SQLi, and admin endpoints.
 */
@SpringBootTest
@AutoConfigureMockMvc
class CareerWorkflowMockMvcTest {
    @TempDir
    static Path tempDir;

    @Autowired private MockMvc mockMvc;
    @Autowired private JdbcTemplate jdbc;
    @Autowired private PasswordEncoder passwordEncoder;

    @DynamicPropertySource
    static void configureTestDatabase(DynamicPropertyRegistry registry) {
        registry.add("spring.datasource.url",
                () -> "jdbc:h2:mem:career_e2e;MODE=MySQL;DATABASE_TO_LOWER=TRUE;DB_CLOSE_DELAY=-1;INIT=RUNSCRIPT FROM 'classpath:test-schema.sql'");
        registry.add("spring.datasource.username", () -> "sa");
        registry.add("spring.datasource.password", () -> "");
        registry.add("spring.datasource.driver-class-name", () -> "org.h2.Driver");
        registry.add("spring.jpa.hibernate.ddl-auto", () -> "none");
        registry.add("spring.sql.init.mode", () -> "never");
        registry.add("careerai.upload-directory", () -> tempDir.resolve("resumes").toString());
        registry.add("careerai.dataset-seeder.enabled", () -> "true");
        registry.add("careerai.sbert.enabled", () -> "false");
        registry.add("careerai.security.allow-legacy-plaintext", () -> "false");
    }

    @Test
    void fullStudentAndAdminWorkflowAndSecurityControls() throws Exception {
        // 1. Register new student
        mockMvc.perform(post("/register").with(csrf())
                        .param("full_name", "Integration Student")
                        .param("email", "e2e.student@example.invalid")
                        .param("password", "StudentPass123")
                        .param("confirm_password", "StudentPass123"))
                .andExpect(status().is3xxRedirection())
                .andExpect(redirectedUrl("/login"));

        // 2. CSRF protection rejects state-changing POST without token
        mockMvc.perform(post("/register")
                        .param("full_name", "No Csrf")
                        .param("email", "nocsrf@example.invalid")
                        .param("password", "StudentPass123")
                        .param("confirm_password", "StudentPass123"))
                .andExpect(status().isForbidden());

        // 3. Invalid login fails cleanly
        mockMvc.perform(post("/login").with(csrf())
                        .param("email", "e2e.student@example.invalid")
                        .param("password", "WrongPassword123"))
                .andExpect(status().is3xxRedirection())
                .andExpect(redirectedUrl("/login?error"));

        // 4. Valid login returns authenticated session redirecting to /dashboard
        MvcResult loginResult = mockMvc.perform(post("/login").with(csrf())
                        .param("email", "e2e.student@example.invalid")
                        .param("password", "StudentPass123"))
                .andExpect(status().is3xxRedirection())
                .andExpect(redirectedUrl("/dashboard"))
                .andReturn();
        MockHttpSession studentSession = (MockHttpSession) loginResult.getRequest().getSession(false);
        assertNotNull(studentSession);

        // 5. Upload valid PDF resume -> extract NLP skills -> sync to user_skills
        byte[] pdf = createPdf("Experienced developer with Java, Spring Boot, MySQL, REST API, and Docker.");
        MockMultipartFile file = new MockMultipartFile("resume_file", "student_cv.pdf", "application/pdf", pdf);

        mockMvc.perform(multipart("/resume/upload").file(file).with(csrf()).session(studentSession))
                .andExpect(status().is3xxRedirection());

        // 6. Career matching, skill gap, roadmap, and dashboard
        mockMvc.perform(get("/recommendations").session(studentSession))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("Recommendations")));

        Long careerId = jdbc.queryForObject("SELECT id FROM careers WHERE is_active=1 ORDER BY id LIMIT 1", Long.class);
        assertNotNull(careerId);

        mockMvc.perform(get("/skill-gap/" + careerId).session(studentSession))
                .andExpect(status().isOk());

        mockMvc.perform(get("/roadmap/" + careerId).session(studentSession))
                .andExpect(status().isOk());

        mockMvc.perform(get("/dashboard").session(studentSession))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("Integration Student")));

        // 7. Authorization checks: student cannot access /admin or /actuator/metrics
        mockMvc.perform(get("/admin/dashboard").session(studentSession))
                .andExpect(status().isForbidden());

        mockMvc.perform(get("/actuator/metrics").session(studentSession))
                .andExpect(status().isForbidden());

        // 8. SQL injection literal in search returns 200 safely without error
        mockMvc.perform(get("/careers").param("q", "' OR '1'='1"))
                .andExpect(status().isOk());

        // 9. Public /health check reports UP and database connected
        mockMvc.perform(get("/health"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("UP"))
                .andExpect(jsonPath("$.database").value("connected"));

        // 10. Admin workflow + verify /api/admin/users/{id} never exposes password_hash
        jdbc.update("INSERT IGNORE INTO users (username,email,password_hash,role,is_active) VALUES (?,?,?,'admin',1)",
                "e2e.admin", "e2e.admin@example.invalid", passwordEncoder.encode("AdminPass123"));
        Long studentId = jdbc.queryForObject("SELECT id FROM users WHERE email='e2e.student@example.invalid'", Long.class);

        mockMvc.perform(get("/admin/dashboard").with(user("e2e.admin@example.invalid").roles("ADMIN")))
                .andExpect(status().isOk());

        mockMvc.perform(get("/api/admin/users/" + studentId).with(user("e2e.admin@example.invalid").roles("ADMIN")))
                .andExpect(status().isOk())
                .andExpect(content().string(not(containsString("password_hash"))));
    }

    private byte[] createPdf(String text) throws Exception {
        try (PDDocument document = new PDDocument(); ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            PDPage page = new PDPage();
            document.addPage(page);
            try (PDPageContentStream content = new PDPageContentStream(document, page)) {
                content.beginText();
                content.setFont(new PDType1Font(Standard14Fonts.FontName.HELVETICA), 12);
                content.newLineAtOffset(40, 700);
                content.showText(text);
                content.endText();
            }
            document.save(output);
            return output.toByteArray();
        }
    }
}
