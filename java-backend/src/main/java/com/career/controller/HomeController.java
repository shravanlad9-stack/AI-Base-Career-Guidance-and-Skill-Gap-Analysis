package com.career.controller;

import com.career.util.PageSupport;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class HomeController {
    private final PageSupport pages;

    public HomeController(PageSupport pages) {
        this.pages = pages;
    }

    @GetMapping(value = "/", produces = MediaType.TEXT_HTML_VALUE)
    public ResponseEntity<String> home(HttpServletRequest request, HttpSession session, Authentication authentication) {
        String html = pages.page("index.html", request, session, authentication, java.util.Map.of());
        return ResponseEntity.ok().contentType(MediaType.TEXT_HTML).body(html);
    }
}
