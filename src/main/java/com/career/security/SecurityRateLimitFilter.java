package com.career.security;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Per-IP fixed-window rate limiter for authentication and upload/extraction endpoints
 * to mitigate brute-force login attempts and resource-exhaustion floods.
 */
@Component
public class SecurityRateLimitFilter extends OncePerRequestFilter {
    private static final Logger log = LoggerFactory.getLogger(SecurityRateLimitFilter.class);
    private static final long WINDOW_MS = 60_000L;
    private static final int AUTH_LIMIT_PER_MIN = 20;
    private static final int UPLOAD_LIMIT_PER_MIN = 15;
    private static final int MAX_TRACKED_KEYS = 10_000;

    private final Map<String, WindowCounter> counters = new ConcurrentHashMap<>();

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        if (!"POST".equalsIgnoreCase(request.getMethod())) {
            return true;
        }
        String uri = request.getRequestURI();
        return uri == null || (!isAuthEndpoint(uri) && !isUploadOrNlpEndpoint(uri));
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain filterChain)
            throws ServletException, IOException {
        String uri = request.getRequestURI();
        boolean auth = isAuthEndpoint(uri);
        int limit = auth ? AUTH_LIMIT_PER_MIN : UPLOAD_LIMIT_PER_MIN;
        String bucket = (auth ? "auth:" : "upload:") + clientKey(request);

        if (!tryAcquire(bucket, limit)) {
            log.warn("Rate limit exceeded for {} on {}", bucket, uri);
            response.setStatus(HttpStatus.TOO_MANY_REQUESTS.value());
            response.setHeader("Retry-After", "60");
            if (uri.startsWith("/api/")) {
                response.setContentType(MediaType.APPLICATION_JSON_VALUE);
                response.getWriter().write("{\"success\":false,\"error\":\"Too many requests. Please try again in a minute.\"}");
            } else {
                response.setContentType(MediaType.TEXT_PLAIN_VALUE);
                response.getWriter().write("Too many requests. Please wait a minute and try again.");
            }
            return;
        }
        filterChain.doFilter(request, response);
    }

    boolean tryAcquire(String bucket, int limit) {
        long now = System.currentTimeMillis();
        if (counters.size() >= MAX_TRACKED_KEYS) {
            counters.entrySet().removeIf(entry -> now - entry.getValue().windowStartMs >= WINDOW_MS);
        }
        WindowCounter counter = counters.compute(bucket, (key, existing) -> {
            if (existing == null || now - existing.windowStartMs >= WINDOW_MS) {
                return new WindowCounter(now);
            }
            return existing;
        });
        return counter.count.incrementAndGet() <= limit;
    }

    private String clientKey(HttpServletRequest request) {
        String addr = request.getRemoteAddr();
        return addr == null ? "unknown" : addr;
    }

    private boolean isAuthEndpoint(String uri) {
        return "/login".equals(uri) || "/register".equals(uri);
    }

    private boolean isUploadOrNlpEndpoint(String uri) {
        return "/resume/upload".equals(uri) || "/api/resume/upload".equals(uri) || "/api/extract-skills".equals(uri);
    }

    private static final class WindowCounter {
        final long windowStartMs;
        final AtomicInteger count = new AtomicInteger(0);

        WindowCounter(long windowStartMs) {
            this.windowStartMs = windowStartMs;
        }
    }
}
