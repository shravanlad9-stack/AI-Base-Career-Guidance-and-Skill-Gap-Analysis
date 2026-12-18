package com.career.util;

import com.career.entity.ProfileEntity;
import com.career.entity.UserEntity;
import com.career.repository.ProfileRepository;
import com.career.repository.UserRepository;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Component;

import java.util.*;

@Component
public class PageSupport {
    private final UserRepository users;
    private final ProfileRepository profiles;
    private final FlaskTemplateRenderer renderer;

    public PageSupport(UserRepository users, ProfileRepository profiles, FlaskTemplateRenderer renderer) {
        this.users = users; this.profiles = profiles; this.renderer = renderer;
    }

    public Map<String, Object> context(HttpServletRequest request, HttpSession httpSession, Authentication authentication) {
        Map<String, Object> context = new HashMap<>();
        Map<String, Object> legacySession = new HashMap<>();
        if (authentication != null && authentication.isAuthenticated() && !"anonymousUser".equals(authentication.getPrincipal())) {
            users.findByEmailIgnoreCase(authentication.getName()).ifPresent(user -> {
                ProfileEntity profile = profiles.findByUser_Id(user.getId()).orElse(null);
                String name = profile != null && profile.getFullName() != null && !profile.getFullName().isBlank()
                        ? profile.getFullName() : user.getUsername();
                legacySession.put("user_id", user.getId());
                legacySession.put("user_name", name);
                legacySession.put("user_email", user.getEmail());
                legacySession.put("user_role", user.getRole());
                legacySession.put("authenticated", true);
            });
        }
        context.put("session", legacySession);
        Map<String, Object> args = new HashMap<>();
        request.getParameterMap().forEach((key, values) -> args.put(key, values.length == 1 ? values[0] : Arrays.asList(values)));
        context.put("request", Map.of("args", args, "endpoint", endpointName(request.getRequestURI())));
        context.put("flashed_messages", consumeFlashes(httpSession));
        return context;
    }

    public String page(String template, HttpServletRequest request, HttpSession session, Authentication authentication,
                       Map<String, Object> values) {
        Map<String, Object> model = context(request, session, authentication);
        if (values != null) model.putAll(values);
        return renderer.render(template, model, request);
    }

    public void flash(HttpSession session, String category, String message) {
        @SuppressWarnings("unchecked")
        List<List<String>> flashes = (List<List<String>>) session.getAttribute("careerai.flashes");
        if (flashes == null) flashes = new ArrayList<>();
        flashes.add(List.of(category, message));
        session.setAttribute("careerai.flashes", flashes);
    }

    private List<List<String>> consumeFlashes(HttpSession session) {
        @SuppressWarnings("unchecked")
        List<List<String>> flashes = (List<List<String>>) session.getAttribute("careerai.flashes");
        session.removeAttribute("careerai.flashes");
        return flashes == null ? List.of() : flashes;
    }

    private String endpointName(String path) {
        if (path.equals("/")) return "dashboard.index";
        if (path.startsWith("/admin")) return "admin." + path.substring(7).replace('/', '_').replace('-', '_');
        if (path.startsWith("/profile")) return "profile.profile";
        if (path.startsWith("/resume")) return "resume.upload_resume_page";
        if (path.startsWith("/career")) return "career.career_detail";
        if (path.startsWith("/recommendations")) return "career.recommendations";
        if (path.startsWith("/skill-gap")) return "skill_gap.skill_gap_default";
        if (path.startsWith("/roadmap")) return "roadmap.roadmap_default";
        if (path.equals("/dashboard")) return "dashboard.dashboard";
        return "";
    }
}
