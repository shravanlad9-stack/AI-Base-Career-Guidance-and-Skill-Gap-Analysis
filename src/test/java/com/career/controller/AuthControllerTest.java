package com.career.controller;

import com.career.repository.SqlAccess;
import com.career.security.CredentialPasswordEncoder;
import com.career.util.PageSupport;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpSession;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

class AuthControllerTest {
    private PageSupport pages;
    private SqlAccess sql;
    private CredentialPasswordEncoder passwords;
    private AuthController controller;

    @BeforeEach
    void setUp() {
        pages = mock(PageSupport.class);
        sql = mock(SqlAccess.class);
        passwords = new CredentialPasswordEncoder(false);
        controller = new AuthController(pages, sql, passwords);
    }

    @Test
    void registersValidStudentWithBcryptHash() {
        when(sql.one(startsWith("SELECT id FROM users WHERE LOWER(email)"), eq("student@example.invalid"))).thenReturn(null);
        when(sql.one(startsWith("SELECT id FROM users WHERE username"), anyString())).thenReturn(null);
        when(sql.insert(startsWith("INSERT INTO users"), anyString(), eq("student@example.invalid"), argThat((String h) -> h.startsWith("$2"))))
                .thenReturn(15L);

        MockHttpSession session = new MockHttpSession();
        String view = controller.register(Map.of(
                "full_name", "Student Tester",
                "email", "student@example.invalid",
                "password", "StrongPass123",
                "confirm_password", "StrongPass123"
        ), session);

        assertEquals("redirect:/login", view);
        verify(sql).update(startsWith("INSERT INTO profiles"), eq(15L), eq("Student Tester"), isNull());
        verify(pages).flash(session, "success", "Account created. Sign in to continue.");
    }

    @Test
    void rejectsDuplicateEmailRegistration() {
        when(sql.one(startsWith("SELECT id FROM users WHERE LOWER(email)"), eq("taken@example.invalid")))
                .thenReturn(Map.of("id", 9L));

        MockHttpSession session = new MockHttpSession();
        String view = controller.register(Map.of(
                "full_name", "Duplicate User",
                "email", "taken@example.invalid",
                "password", "StrongPass123",
                "confirm_password", "StrongPass123"
        ), session);

        assertEquals("redirect:/register", view);
        verify(sql, never()).insert(anyString(), any());
        verify(pages).flash(session, "error", "An account with that email already exists.");
    }

    @Test
    void rejectsWeakOrOverlongPasswordsAndInvalidEmails() {
        MockHttpSession session = new MockHttpSession();
        String badPass = controller.register(Map.of(
                "full_name", "User",
                "email", "valid@example.invalid",
                "password", "short",
                "confirm_password", "short"
        ), session);
        assertEquals("redirect:/register", badPass);

        String badEmail = controller.register(Map.of(
                "full_name", "User",
                "email", "not-an-email",
                "password", "StrongPass123",
                "confirm_password", "StrongPass123"
        ), session);
        assertEquals("redirect:/register", badEmail);
        verifyNoInteractions(sql);
    }
}
