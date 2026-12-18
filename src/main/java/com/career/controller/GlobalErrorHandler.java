package com.career.controller;

import com.career.util.PageSupport;
import jakarta.servlet.RequestDispatcher;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.web.servlet.error.ErrorController;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.server.ResponseStatusException;

import java.util.Locale;
import java.util.Map;

/**
 * Centralized error controller and exception advice rendering HTML error pages for
 * browser routes and structured JSON payloads for API clients without exposing stack traces.
 */
@Controller
@ControllerAdvice
public class GlobalErrorHandler implements ErrorController {
    private static final Logger log = LoggerFactory.getLogger(GlobalErrorHandler.class);
    private final PageSupport pages;

    public GlobalErrorHandler(PageSupport pages) {
        this.pages = pages;
    }

    @RequestMapping("/error")
    public ResponseEntity<?> handleError(HttpServletRequest request, HttpSession session, Authentication auth) {
        Object statusAttr = request.getAttribute(RequestDispatcher.ERROR_STATUS_CODE);
        int code = statusAttr instanceof Number n ? n.intValue() : 500;
        HttpStatus status = HttpStatus.resolve(code);
        if (status == null) {
            status = HttpStatus.INTERNAL_SERVER_ERROR;
        }
        String originalUri = request.getAttribute(RequestDispatcher.ERROR_REQUEST_URI) instanceof String uri
                ? uri : request.getRequestURI();
        return buildErrorResponse(status, originalUri, request, session, auth);
    }

    @ExceptionHandler(ResponseStatusException.class)
    public ResponseEntity<?> handleResponseStatus(ResponseStatusException ex, HttpServletRequest request,
                                                  HttpSession session, Authentication auth) {
        HttpStatus status = HttpStatus.resolve(ex.getStatusCode().value());
        if (status == null) {
            status = HttpStatus.INTERNAL_SERVER_ERROR;
        }
        return buildErrorResponse(status, request.getRequestURI(), request, session, auth);
    }

    @ExceptionHandler(AccessDeniedException.class)
    public ResponseEntity<?> handleAccessDenied(HttpServletRequest request, HttpSession session, Authentication auth) {
        return buildErrorResponse(HttpStatus.FORBIDDEN, request.getRequestURI(), request, session, auth);
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<?> handleUnhandledException(Exception ex, HttpServletRequest request,
                                                      HttpSession session, Authentication auth) {
        log.error("Unhandled request failure on {} {}", request.getMethod(), request.getRequestURI(), ex);
        return buildErrorResponse(HttpStatus.INTERNAL_SERVER_ERROR, request.getRequestURI(), request, session, auth);
    }

    private ResponseEntity<?> buildErrorResponse(HttpStatus status, String uri, HttpServletRequest request,
                                                 HttpSession session, Authentication auth) {
        if (wantsJson(request, uri)) {
            return ResponseEntity.status(status)
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(Map.of("success", false, "status", status.value(), "error", messageFor(status)));
        }
        String template = switch (status.value()) {
            case 403 -> "403.html";
            case 404 -> "404.html";
            default -> "500.html";
        };
        try {
            String html = pages.page(template, request, session, auth, Map.of());
            return ResponseEntity.status(status).contentType(MediaType.TEXT_HTML).body(html);
        } catch (RuntimeException renderFailure) {
            log.warn("Fallback plain error page used for HTTP {}: {}", status.value(), renderFailure.getMessage());
            String safeHtml = "<!doctype html><html><body><h1>" + status.value() + " - " + messageFor(status)
                    + "</h1><p><a href=\"/\">Return to Homepage</a></p></body></html>";
            return ResponseEntity.status(status).contentType(MediaType.TEXT_HTML).body(safeHtml);
        }
    }

    private boolean wantsJson(HttpServletRequest request, String uri) {
        if (uri != null && uri.startsWith("/api/")) {
            return true;
        }
        String contentType = request.getContentType();
        if (contentType != null && contentType.toLowerCase(Locale.ROOT).contains("application/json")) {
            return true;
        }
        String accept = request.getHeader("Accept");
        return accept != null && accept.contains("application/json") && !accept.contains("text/html");
    }

    private String messageFor(HttpStatus status) {
        return switch (status.value()) {
            case 400 -> "Invalid request.";
            case 401 -> "Authentication required.";
            case 403 -> "Access forbidden.";
            case 404 -> "Requested resource was not found.";
            default -> "An internal server error occurred.";
        };
    }
}
