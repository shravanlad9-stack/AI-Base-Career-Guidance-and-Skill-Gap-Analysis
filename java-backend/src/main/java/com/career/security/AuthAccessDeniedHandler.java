package com.career.security;

import com.career.util.PageSupport;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.web.access.AccessDeniedHandler;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Map;

@Component
public class AuthAccessDeniedHandler implements AccessDeniedHandler {
    private final PageSupport pages;

    public AuthAccessDeniedHandler(PageSupport pages) {
        this.pages = pages;
    }

    @Override
    public void handle(HttpServletRequest request, HttpServletResponse response,
                       AccessDeniedException exception) throws IOException, ServletException {
        response.setStatus(HttpServletResponse.SC_FORBIDDEN);
        if (request.getRequestURI().startsWith("/api/")
                || (request.getHeader("Accept") != null && request.getHeader("Accept").contains("application/json"))) {
            response.setContentType("application/json;charset=UTF-8");
            response.getWriter().write("{\"success\":false,\"error\":\"Forbidden: Administrator privileges required\"}");
            return;
        }
        response.setContentType("text/html;charset=" + StandardCharsets.UTF_8.name());
        response.getWriter().write(pages.page("403.html", request, request.getSession(true),
                SecurityContextHolder.getContext().getAuthentication(), Map.of()));
    }
}
