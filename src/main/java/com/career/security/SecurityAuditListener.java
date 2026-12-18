package com.career.security;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.event.EventListener;
import org.springframework.security.authentication.event.AbstractAuthenticationFailureEvent;
import org.springframework.security.authentication.event.AuthenticationSuccessEvent;
import org.springframework.stereotype.Component;

/**
 * Records authentication successes and failures for security auditing without
 * logging passwords, tokens, or full user secrets.
 */
@Component
public class SecurityAuditListener {
    private static final Logger log = LoggerFactory.getLogger(SecurityAuditListener.class);

    @EventListener
    public void onAuthenticationSuccess(AuthenticationSuccessEvent event) {
        String principal = event.getAuthentication() == null ? "unknown" : event.getAuthentication().getName();
        log.info("Authentication succeeded for account {}", maskEmail(principal));
    }

    @EventListener
    public void onAuthenticationFailure(AbstractAuthenticationFailureEvent event) {
        String principal = event.getAuthentication() == null ? "unknown" : event.getAuthentication().getName();
        String reason = event.getException() == null ? "AuthenticationFailure" : event.getException().getClass().getSimpleName();
        log.warn("Authentication failed for account {} (reason={})", maskEmail(principal), reason);
    }

    static String maskEmail(String value) {
        if (value == null || value.isBlank()) {
            return "unknown";
        }
        String trimmed = value.trim();
        int at = trimmed.indexOf('@');
        if (at <= 1) {
            return at == 1 ? trimmed.charAt(0) + "***" + trimmed.substring(at) : "***";
        }
        return trimmed.substring(0, 2) + "***" + trimmed.substring(at);
    }
}
