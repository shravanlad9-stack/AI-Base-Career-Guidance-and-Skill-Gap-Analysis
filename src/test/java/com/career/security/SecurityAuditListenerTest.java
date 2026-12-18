package com.career.security;

import org.junit.jupiter.api.Test;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.authentication.event.AuthenticationFailureBadCredentialsEvent;
import org.springframework.security.authentication.event.AuthenticationSuccessEvent;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;

class SecurityAuditListenerTest {
    @Test
    void masksEmailsWithoutExposingLocalPart() {
        assertEquals("st***@example.com", SecurityAuditListener.maskEmail("student@example.com"));
        assertEquals("a***@b.com", SecurityAuditListener.maskEmail("a@b.com"));
        assertEquals("unknown", SecurityAuditListener.maskEmail(""));
    }

    @Test
    void handlesSuccessAndFailureEventsSafely() {
        SecurityAuditListener listener = new SecurityAuditListener();
        var auth = new UsernamePasswordAuthenticationToken("student@example.com", "secret-never-logged");
        assertDoesNotThrow(() -> listener.onAuthenticationSuccess(new AuthenticationSuccessEvent(auth)));
        assertDoesNotThrow(() -> listener.onAuthenticationFailure(
                new AuthenticationFailureBadCredentialsEvent(auth, new BadCredentialsException("Bad credentials"))));
    }
}
