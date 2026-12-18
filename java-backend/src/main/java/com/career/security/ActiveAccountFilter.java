package com.career.security;

import com.career.entity.UserEntity;
import com.career.repository.UserRepository;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;

/** Rechecks account status so a session is revoked after an administrator disables it. */
final class ActiveAccountFilter extends OncePerRequestFilter {
    private final UserRepository users;

    ActiveAccountFilter(UserRepository users) {
        this.users = users;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
                                    FilterChain filterChain) throws ServletException, IOException {
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        if (authentication != null && authentication.isAuthenticated()
                && !(authentication.getPrincipal() instanceof String principal && principal.equals("anonymousUser"))) {
            UserEntity user = users.findByEmailIgnoreCase(authentication.getName()).orElse(null);
            if (user == null || user.getIsActive() != null && user.getIsActive() == 0) {
                SecurityContextHolder.clearContext();
                HttpSession session = request.getSession(false);
                if (session != null) session.invalidate();
                if (request.getRequestURI().startsWith(request.getContextPath() + "/api/")) {
                    response.setStatus(HttpServletResponse.SC_FORBIDDEN);
                    response.setContentType("application/json;charset=UTF-8");
                    response.getWriter().write("{\"success\":false,\"error\":\"Forbidden: Account deactivated\"}");
                } else {
                    response.sendRedirect(request.getContextPath() + "/login?inactive");
                }
                return;
            }
        }
        filterChain.doFilter(request, response);
    }
}
