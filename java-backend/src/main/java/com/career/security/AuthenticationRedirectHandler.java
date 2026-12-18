package com.career.security;

import com.career.service.AuthService;
import com.career.util.PageSupport;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.security.core.Authentication;
import org.springframework.security.web.authentication.AuthenticationSuccessHandler;
import org.springframework.stereotype.Component;

import java.io.IOException;

@Component
public class AuthenticationRedirectHandler implements AuthenticationSuccessHandler {
    private final AuthService authService;
    private final PageSupport pages;

    public AuthenticationRedirectHandler(AuthService authService, PageSupport pages) {
        this.authService = authService;
        this.pages = pages;
    }

    @Override
    public void onAuthenticationSuccess(HttpServletRequest request, HttpServletResponse response,
                                        Authentication authentication) throws IOException, ServletException {
        boolean admin = authentication.getAuthorities().stream()
                .anyMatch(authority -> "ROLE_ADMIN".equals(authority.getAuthority()));
        String displayName = authService.recordSuccessfulLogin(authentication.getName(), admin);
        var session = request.getSession(true);
        session.removeAttribute("careerai.login.email");
        pages.flash(session, "success", "Welcome back, " + displayName + "!");

        String next = request.getParameter("next");
        if (isSafeRelativePath(next) && (admin || !isAdminPath(next))) {
            response.sendRedirect(request.getContextPath() + next);
            return;
        }
        if (next != null && isAdminPath(next) && !admin) {
            pages.flash(request.getSession(true), "danger", "Administrator privileges are required to access that page.");
        }
        response.sendRedirect(request.getContextPath() + (admin ? "/admin/dashboard" : "/dashboard"));
    }

    private boolean isSafeRelativePath(String target) {
        return target != null && target.startsWith("/") && !target.startsWith("//")
                && !target.contains("\\") && !target.contains("\r") && !target.contains("\n");
    }

    private boolean isAdminPath(String target) {
        return target.startsWith("/admin/") || target.startsWith("/api/admin/");
    }
}
