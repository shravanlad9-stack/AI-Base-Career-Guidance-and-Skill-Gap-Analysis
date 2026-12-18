package com.career.monitoring;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;

/**
 * Logs API and admin HTTP failures (4xx/5xx) and slow requests without recording
 * request bodies, cookies, or authentication credentials.
 */
@Component
public class ApiRequestLoggingFilter extends OncePerRequestFilter {
    private static final Logger log = LoggerFactory.getLogger(ApiRequestLoggingFilter.class);
    private static final long SLOW_REQUEST_MS = 2000L;

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        String uri = request.getRequestURI();
        return uri == null || (!uri.startsWith("/api/") && !uri.startsWith("/admin") && !uri.startsWith("/resume"));
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain filterChain)
            throws ServletException, IOException {
        long startNanos = System.nanoTime();
        try {
            filterChain.doFilter(request, response);
        } finally {
            long durationMs = (System.nanoTime() - startNanos) / 1_000_000L;
            int status = response.getStatus();
            if (status >= 500) {
                log.error("HTTP {} {} {} -> {} ({} ms)", request.getMethod(), request.getRequestURI(),
                        request.getRemoteAddr(), status, durationMs);
            } else if (status >= 400) {
                log.warn("HTTP {} {} {} -> {} ({} ms)", request.getMethod(), request.getRequestURI(),
                        request.getRemoteAddr(), status, durationMs);
            } else if (durationMs >= SLOW_REQUEST_MS) {
                log.warn("Slow request {} {} -> {} ({} ms)", request.getMethod(), request.getRequestURI(),
                        status, durationMs);
            }
        }
    }
}
