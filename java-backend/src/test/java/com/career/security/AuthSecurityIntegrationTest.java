package com.career.security;

import com.career.entity.UserEntity;
import com.career.repository.ProfileRepository;
import com.career.repository.UserRepository;
import jakarta.servlet.http.Cookie;
import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.jdbc.AutoConfigureTestDatabase;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.transaction.annotation.Transactional;

import java.util.Locale;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/**
 * Exercises registration and Spring Security against MySQL. DML is allowed only
 * against an isolated database whose name ends in _test; test transactions roll back.
 */
@SpringBootTest
@AutoConfigureMockMvc
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@Transactional
class AuthSecurityIntegrationTest {
    private static final String PASSWORD = "CareerAI-test-password-21";

    @Autowired private MockMvc mvc;
    @Autowired private UserRepository users;
    @Autowired private ProfileRepository profiles;
    @Autowired private PasswordEncoder passwordEncoder;
    @Autowired private JdbcTemplate jdbc;
    @PersistenceContext private EntityManager entityManager;

    @BeforeEach
    void requireDedicatedTestSchema() {
        String databaseName = jdbc.queryForObject("SELECT DATABASE()", String.class);
        Assumptions.assumeTrue(databaseName != null
                        && databaseName.toLowerCase(Locale.ROOT).endsWith("_test"),
                "Authentication integration tests write only to a database whose name ends in _test");
    }
    @Test
    void registrationStoresBcryptProfileAndRejectsDuplicateEmail() throws Exception {
        CsrfContext csrf = csrfContext("/register");
        String email = uniqueEmail();
        mvc.perform(post("/register").session(csrf.session()).cookie(csrf.cookie()).param("_csrf", csrf.value())
                        .param("full_name", "Integration Candidate")
                        .param("email", email.toUpperCase(Locale.ROOT))
                        .param("phone", "+91 9876543210")
                        .param("password", PASSWORD)
                        .param("confirm_password", PASSWORD))
                .andExpect(status().isFound())
                .andExpect(redirectedUrl("/login"));

        UserEntity saved = users.findByEmailIgnoreCase(email).orElseThrow();
        assertEquals("student", saved.getRole());
        assertTrue(saved.getPasswordHash().startsWith("$2"));
        assertTrue(passwordEncoder.matches(PASSWORD, saved.getPasswordHash()));
        var profile = profiles.findByUser_Id(saved.getId()).orElseThrow();
        assertEquals("Integration Candidate", profile.getFullName());
        assertEquals("+91 9876543210", profile.getPhone());
        long accountCount = users.count();

        mvc.perform(post("/register").session(csrf.session()).cookie(csrf.cookie()).param("_csrf", csrf.value())
                        .param("full_name", "Another Candidate")
                        .param("email", email)
                        .param("password", PASSWORD)
                        .param("confirm_password", PASSWORD))
                .andExpect(status().isOk())
                .andExpect(content().string(org.hamcrest.Matchers.containsString("already exists")));
        assertEquals(accountCount, users.count());
    }

    @Test
    void loginVerifiesPasswordEstablishesSessionAndProtectsUserDashboard() throws Exception {
        String email = uniqueEmail();
        createAccount(email, "student");
        CsrfContext csrf = csrfContext("/login");

        MvcResult failed = mvc.perform(post("/login").session(csrf.session()).cookie(csrf.cookie()).param("_csrf", csrf.value())
                        .param("email", email).param("password", "wrong-password"))
                .andExpect(status().isFound())
                .andExpect(redirectedUrl("/login?error"))
                .andReturn();
        MockHttpSession failedSession = (MockHttpSession) failed.getRequest().getSession(false);
        mvc.perform(get("/dashboard").session(failedSession))
                .andExpect(status().isFound())
                .andExpect(header().string("Location", org.hamcrest.Matchers.containsString("/login")));
        mvc.perform(get("/login").param("error", "").session(failedSession))
                .andExpect(status().isOk())
                .andExpect(content().string(org.hamcrest.Matchers.containsString("value=\"" + email + "\"")))
                .andExpect(content().string(org.hamcrest.Matchers.containsString("Invalid email or password.")));

        MvcResult authenticated = mvc.perform(post("/login").session(csrf.session()).cookie(csrf.cookie()).param("_csrf", csrf.value())
                        .param("email", email).param("password", PASSWORD))
                .andExpect(status().isFound())
                .andExpect(redirectedUrl("/dashboard"))
                .andReturn();
        MockHttpSession session = (MockHttpSession) authenticated.getRequest().getSession(false);
        assertNotNull(session);
        assertNotEquals(csrf.session().getId(), session.getId(), "Successful login should rotate the session ID");
        assertNotNull(session.getAttribute("SPRING_SECURITY_CONTEXT"));
        mvc.perform(get("/dashboard").session(session))
                .andExpect(status().isOk())
                .andExpect(content().string(org.hamcrest.Matchers.containsString("Dashboard")));
        mvc.perform(get("/login").session(session))
                .andExpect(status().isFound())
                .andExpect(redirectedUrl("/dashboard"));
    }

    @Test
    void onlyAdminsCanOpenAdminRoutesAndAdminLoginUsesExistingRole() throws Exception {
        mvc.perform(get("/admin/login").param("next", "/admin/dashboard"))
                .andExpect(status().isOk())
                .andExpect(content().string(org.hamcrest.Matchers.containsString("name=\"email\"")));
        mvc.perform(get("/admin/dashboard"))
                .andExpect(status().isFound())
                .andExpect(header().string("Location", org.hamcrest.Matchers.containsString("/admin/login?next=")));

        String studentEmail = uniqueEmail();
        createAccount(studentEmail, "student");
        CsrfContext studentCsrf = csrfContext("/login");
        MockHttpSession studentSession = login(studentEmail, studentCsrf, "/dashboard");
        mvc.perform(get("/admin/dashboard").session(studentSession))
                .andExpect(status().isForbidden());

        String adminEmail = uniqueEmail();
        createAccount(adminEmail, "admin");
        CsrfContext adminCsrf = csrfContext("/login");
        MockHttpSession adminSession = login(adminEmail, adminCsrf, "/admin/dashboard");
        mvc.perform(get("/admin/dashboard").session(adminSession))
                .andExpect(status().isOk())
                .andExpect(content().string(org.hamcrest.Matchers.containsString("Administrator Control Panel")));
        entityManager.flush();
        assertTrue(jdbc.queryForObject("SELECT COUNT(*) FROM activity_logs WHERE activity_type='ADMIN_LOGIN' AND user_id=?",
                Long.class, users.findByEmailIgnoreCase(adminEmail).orElseThrow().getId()) >= 1);
        mvc.perform(get("/login").session(adminSession))
                .andExpect(status().isFound())
                .andExpect(redirectedUrl("/admin/dashboard"));
    }

    @Test
    void logoutInvalidatesAuthenticatedSession() throws Exception {
        String email = uniqueEmail();
        createAccount(email, "student");
        CsrfContext csrf = csrfContext("/login");
        MockHttpSession session = login(email, csrf, "/dashboard");

        mvc.perform(post("/logout").session(session).cookie(csrf.cookie()).param("_csrf", csrf.value()))
                .andExpect(status().isFound())
                .andExpect(redirectedUrl("/login?logout"));
        mvc.perform(get("/dashboard").session(session))
                .andExpect(status().isFound())
                .andExpect(header().string("Location", org.hamcrest.Matchers.containsString("/login")));
    }

    @Test
    void deactivatedAccountLosesItsExistingSession() throws Exception {
        String email = uniqueEmail();
        UserEntity account = createAccount(email, "student");
        CsrfContext csrf = csrfContext("/login");
        MockHttpSession session = login(email, csrf, "/dashboard");

        account.setIsActive((byte) 0);
        users.saveAndFlush(account);
        mvc.perform(get("/dashboard").session(session))
                .andExpect(status().isFound())
                .andExpect(redirectedUrl("/login?inactive"));
        assertTrue(session.isInvalid());
    }

    @Test
    void inactiveAccountCannotLogIn() throws Exception {
        String email = uniqueEmail();
        UserEntity account = createAccount(email, "student");
        account.setIsActive((byte) 0);
        users.saveAndFlush(account);
        CsrfContext csrf = csrfContext("/login");

        mvc.perform(post("/login").session(csrf.session()).cookie(csrf.cookie()).param("_csrf", csrf.value())
                        .param("email", email).param("password", PASSWORD))
                .andExpect(status().isFound())
                .andExpect(redirectedUrl("/login?inactive"));
    }

    private MockHttpSession login(String email, CsrfContext csrf, String next) throws Exception {
        MvcResult result = mvc.perform(post("/login").session(csrf.session()).cookie(csrf.cookie()).param("_csrf", csrf.value())
                        .param("email", email).param("password", PASSWORD).param("next", next))
                .andExpect(status().isFound())
                .andReturn();
        return (MockHttpSession) result.getRequest().getSession(false);
    }

    private CsrfContext csrfContext(String path) throws Exception {
        MvcResult result = mvc.perform(get(path)).andExpect(status().isOk()).andReturn();
        Cookie cookie = result.getResponse().getCookie("XSRF-TOKEN");
        assertNotNull(cookie, "GET form page should issue a CSRF cookie");
        return new CsrfContext((MockHttpSession) result.getRequest().getSession(false), cookie, cookie.getValue());
    }

    private UserEntity createAccount(String email, String role) {
        String localPart = email.substring(0, email.indexOf('@'));
        UserEntity user = new UserEntity();
        user.setUsername(localPart);
        user.setEmail(email);
        user.setPasswordHash(passwordEncoder.encode(PASSWORD));
        user.setRole(role);
        user.setIsActive((byte) 1);
        return users.saveAndFlush(user);
    }

    private String uniqueEmail() {
        return "auth-it-" + UUID.randomUUID().toString().replace("-", "") + "@example.invalid";
    }

    private record CsrfContext(MockHttpSession session, Cookie cookie, String value) { }

}
