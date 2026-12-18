package com.career.controller;

import com.career.dto.RegistrationForm;
import com.career.exception.AuthBusinessException;
import com.career.service.AuthService;
import com.career.util.PageSupport;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import jakarta.validation.Valid;
import org.springframework.http.MediaType;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Controller;
import org.springframework.validation.BindingResult;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.PostMapping;

import java.util.HashMap;
import java.util.Map;
import java.net.URI;

@Controller
public class AuthController {
    private final AuthService authService;
    private final PageSupport pages;

    public AuthController(AuthService authService, PageSupport pages) {
        this.authService = authService;
        this.pages = pages;
    }

    @GetMapping(value = "/login", produces = MediaType.TEXT_HTML_VALUE)
    public ResponseEntity<String> loginPage(HttpServletRequest request, HttpSession session, Authentication authentication) {
        if (isAuthenticated(authentication)) return redirect(roleHome(authentication));
        if (request.getParameter("error") != null) {
            pages.flash(session, "danger", "Invalid email or password.");
        }
        if (request.getParameter("inactive") != null) {
            pages.flash(session, "danger", "Your account has been deactivated. Please contact an administrator.");
        }
        if (request.getParameter("logout") != null) {
            pages.flash(session, "info", "You have been logged out.");
        }
        return html(pages.page("login.html", request, session, authentication,
                Map.of("email", loginEmail(request, session))));
    }

    @GetMapping(value = "/register", produces = MediaType.TEXT_HTML_VALUE)
    public ResponseEntity<String> registerPage(HttpServletRequest request, HttpSession session, Authentication authentication) {
        if (isAuthenticated(authentication)) return redirect(roleHome(authentication));
        return html(pages.page("register.html", request, session, authentication, Map.of()));
    }

    @PostMapping("/register")
    public ResponseEntity<String> register(@Valid @ModelAttribute("registrationForm") RegistrationForm form,
                           BindingResult bindingResult,
                           HttpServletRequest request,
                           HttpSession session,
                           Authentication authentication) {
        if (bindingResult.hasErrors()) {
            String message = bindingResult.getFieldError() == null
                    ? "Please check the registration details and try again."
                    : bindingResult.getFieldError().getDefaultMessage();
            pages.flash(session, "danger", message);
            return renderRegistration(form, request, session, authentication);
        }

        try {
            authService.register(form);
            pages.flash(session, "success", "Account created successfully! Please log in.");
            return redirect("/login");
        } catch (AuthBusinessException exception) {
            pages.flash(session, "danger", exception.getMessage());
            return renderRegistration(form, request, session, authentication);
        }
    }

    @GetMapping(value = "/admin/login", produces = MediaType.TEXT_HTML_VALUE)
    public ResponseEntity<String> adminLogin(HttpServletRequest request, HttpSession session, Authentication authentication) {
        if (isAuthenticated(authentication)) return redirect(roleHome(authentication));
        if (request.getParameter("error") != null) {
            pages.flash(session, "danger", "Invalid email or password.");
        }
        if (request.getParameter("inactive") != null) {
            pages.flash(session, "danger", "Your administrator account has been deactivated.");
        }
        if (request.getParameter("role") != null) {
            pages.flash(session, "danger", "Administrator privileges are required to sign in here.");
        }
        return html(pages.page("login.html", request, session, authentication,
                Map.of("admin_login", true, "email", loginEmail(request, session))));
    }

    @GetMapping(value = "/403", produces = MediaType.TEXT_HTML_VALUE)
    public ResponseEntity<String> forbidden(HttpServletRequest request, HttpSession session, Authentication authentication) {
        return html(pages.page("403.html", request, session, authentication, Map.of()));
    }

    private ResponseEntity<String> renderRegistration(RegistrationForm form, HttpServletRequest request,
                                                       HttpSession session, Authentication authentication) {
        Map<String, Object> values = new HashMap<>();
        values.put("full_name", form.getFull_name() == null ? "" : form.getFull_name());
        values.put("email", form.getEmail() == null ? "" : form.getEmail());
        values.put("phone", form.getPhone() == null ? "" : form.getPhone());
        return html(pages.page("register.html", request, session, authentication, values));
    }

    private ResponseEntity<String> html(String body) {
        return ResponseEntity.ok().contentType(MediaType.TEXT_HTML).body(body);
    }

    private ResponseEntity<String> redirect(String location) {
        return ResponseEntity.status(HttpStatus.FOUND).location(URI.create(location)).build();
    }

    private String loginEmail(HttpServletRequest request, HttpSession session) {
        String email = request.getParameter("email");
        if (email != null) return email;
        Object rememberedEmail = session.getAttribute("careerai.login.email");
        session.removeAttribute("careerai.login.email");
        return rememberedEmail instanceof String value ? value : "";
    }

    private boolean isAuthenticated(Authentication authentication) {
        return authentication != null && authentication.isAuthenticated()
                && !"anonymousUser".equals(authentication.getPrincipal());
    }

    private String roleHome(Authentication authentication) {
        return authentication.getAuthorities().stream().anyMatch(authority -> "ROLE_ADMIN".equals(authority.getAuthority()))
                ? "/admin/dashboard" : "/dashboard";
    }
}
