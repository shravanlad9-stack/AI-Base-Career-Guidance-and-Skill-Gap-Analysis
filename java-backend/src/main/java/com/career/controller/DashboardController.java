package com.career.controller;

import com.career.util.PageSupport;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
public class DashboardController {
    private final PageSupport pages;

    public DashboardController(PageSupport pages) {
        this.pages = pages;
    }

    @GetMapping(value = "/dashboard", produces = MediaType.TEXT_HTML_VALUE)
    public ResponseEntity<String> dashboard(HttpServletRequest request, HttpSession session,
                                             Authentication authentication) {
        return ResponseEntity.ok().contentType(MediaType.TEXT_HTML)
                .body(pages.page("dashboard.html", request, session, authentication, Map.of()));
    }
}
