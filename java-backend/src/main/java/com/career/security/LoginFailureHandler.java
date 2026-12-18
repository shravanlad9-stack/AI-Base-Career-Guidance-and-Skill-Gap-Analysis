package com.career.security;

import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.authentication.DisabledException;
import org.springframework.security.web.authentication.AuthenticationFailureHandler;
import org.springframework.stereotype.Component;

import java.io.IOException;

@Component
public class LoginFailureHandler implements AuthenticationFailureHandler {
    @Override
    public void onAuthenticationFailure(HttpServletRequest request, HttpServletResponse response,
                                        AuthenticationException exception) throws IOException, ServletException {
        String email = request.getParameter("email");
        String next = request.getParameter("next");
        boolean adminPage = next != null && (next.startsWith("/admin/") || next.startsWith("/api/admin/"));
        String target = adminPage ? "/admin/login?" : "/login?";
        target += exception instanceof DisabledException ? "inactive" : "error";
        if (email != null && !email.isBlank()) {
            request.getSession(true).setAttribute("careerai.login.email", email.strip());
        }
        response.sendRedirect(target);
    }
}
