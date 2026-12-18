package com.career.security;

import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.web.AuthenticationEntryPoint;
import org.springframework.stereotype.Component;
import org.springframework.web.util.UriUtils;

import java.io.IOException;
import java.nio.charset.StandardCharsets;

@Component
public class AdminAuthenticationEntryPoint implements AuthenticationEntryPoint {
    @Override
    public void commence(HttpServletRequest request, HttpServletResponse response,
                         AuthenticationException exception) throws IOException, ServletException {
        String path = request.getRequestURI();
        if (path.startsWith(request.getContextPath())) path = path.substring(request.getContextPath().length());
        if (path.startsWith("/api/")) {
            response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);
            response.setContentType("application/json;charset=UTF-8");
            response.getWriter().write("{\"success\":false,\"error\":\"Unauthorized: Please log in\"}");
            return;
        }
        if (!path.equals("/admin") && !path.startsWith("/admin/")) {
            response.sendRedirect(request.getContextPath() + "/login");
            return;
        }

        String requested = request.getRequestURI();
        if (request.getQueryString() != null) requested += "?" + request.getQueryString();
        response.sendRedirect(request.getContextPath() + "/admin/login?next="
                + UriUtils.encodeQueryParam(requested, StandardCharsets.UTF_8));
    }
}
