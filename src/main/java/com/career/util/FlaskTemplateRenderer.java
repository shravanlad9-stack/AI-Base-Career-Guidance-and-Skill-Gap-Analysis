package com.career.util;

import com.hubspot.jinjava.Jinjava;
import com.hubspot.jinjava.interpret.JinjavaInterpreter;
import com.hubspot.jinjava.loader.ClasspathResourceLocator;
import com.hubspot.jinjava.loader.ResourceLocator;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.core.io.ClassPathResource;
import org.springframework.security.web.csrf.CsrfToken;
import org.springframework.security.web.csrf.CsrfTokenRequestAttributeHandler;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Renders the project's existing Jinja pages and rewrites Flask url_for calls to Java routes. */
@Component
public class FlaskTemplateRenderer {
    private static final Pattern FORM = Pattern.compile("(?i)<form\\b([^>]*)>");
    private static final Pattern STRFTIME = Pattern.compile("\\{\\{\\s*([A-Za-z_][\\w.]*)\\.strftime\\('[^']*'\\)\\s+if\\s+\\1\\s+else\\s+'[^']*'\\s*}}");
    private final Jinjava jinjava;
    private final ClasspathResourceLocator classpath = new ClasspathResourceLocator();
    private final Map<String, Route> routes = routes();
    private final Map<String, String> templateCache = new ConcurrentHashMap<>();

    public FlaskTemplateRenderer() {
        this.jinjava = new Jinjava();
        this.jinjava.getGlobalContext().setAutoEscape(true);
        ResourceLocator locator = (name, encoding, interpreter) -> {
            String resourceName = name.startsWith("templates/") ? name : "templates/" + name;
            String cached = templateCache.get(resourceName);
            if (cached != null) return cached;
            String rewritten = rewriteRoutes(classpath.getString(resourceName, encoding, interpreter));
            templateCache.putIfAbsent(resourceName, rewritten);
            return rewritten;
        };
        this.jinjava.setResourceLocator(locator);
    }

    public String render(String template, Map<String, Object> context, HttpServletRequest request) {
        String resourceName = "templates/" + template;
        String rewritten = templateCache.get(resourceName);
        if (rewritten == null) {
            try {
                String source = classpath.getString(resourceName, StandardCharsets.UTF_8, jinjava.newInterpreter());
                rewritten = rewriteRoutes(source);
                templateCache.putIfAbsent(resourceName, rewritten);
            } catch (IOException e) {
                throw new IllegalArgumentException("Unable to load page template " + template, e);
            }
        }
        String html = jinjava.render(rewritten, context == null ? Map.of() : context);
        return injectCsrfInputs(html, request);
    }

    private String injectCsrfInputs(String html, HttpServletRequest request) {
        Object tokenValue = request.getAttribute(CsrfToken.class.getName());
        if (!(tokenValue instanceof CsrfToken)) tokenValue = request.getAttribute("_csrf");
        if (!(tokenValue instanceof CsrfToken csrf)) return html;
        Matcher matcher = FORM.matcher(html);
        StringBuffer result = new StringBuffer();
        while (matcher.find()) {
            String attributes = matcher.group(1);
            if (attributes.toLowerCase(Locale.ROOT).contains("method=\"post\"")
                    || attributes.toLowerCase(Locale.ROOT).contains("method='post'")) {
                String replacement = "<form" + attributes + "><input type=\"hidden\" name=\""
                        + csrf.getParameterName() + "\" value=\"" + csrf.getToken() + "\">";
                matcher.appendReplacement(result, Matcher.quoteReplacement(replacement));
            } else {
                matcher.appendReplacement(result, Matcher.quoteReplacement(matcher.group()));
            }
        }
        matcher.appendTail(result);
        String rendered = result.toString();
        String csrfScript = "<script>(function(){var f=window.fetch;window.fetch=function(input,init){init=init||{};"
                + "var m=(init.method||'GET').toUpperCase();if(!['GET','HEAD','OPTIONS','TRACE'].includes(m)){"
                + "var c=document.cookie.match(/(?:^|; )XSRF-TOKEN=([^;]+)/);if(c){var h=new Headers(init.headers||{});"
                + "h.set('X-XSRF-TOKEN',decodeURIComponent(c[1]));init.headers=h;}}return f(input,init);};})();</script>";
        int bodyEnd = rendered.toLowerCase(Locale.ROOT).lastIndexOf("</body>");
        return bodyEnd >= 0 ? rendered.substring(0, bodyEnd) + csrfScript + rendered.substring(bodyEnd) : rendered + csrfScript;
    }

    /** Rewrites a Flask url_for expression into a Jinja string concatenation. */
    private String rewriteRoutes(String source) {
        source = rewriteStrftime(source);
        StringBuilder out = new StringBuilder(source.length() + 128);
        int cursor = 0;
        while (cursor < source.length()) {
            int start = source.indexOf("url_for(", cursor);
            if (start < 0) {
                out.append(source, cursor, source.length());
                break;
            }
            int open = start + "url_for".length();
            int end = matchingParen(source, open);
            if (end < 0) {
                out.append(source, cursor, source.length());
                break;
            }
            out.append(source, cursor, start);
            String invocation = source.substring(open + 1, end).trim();
            String replacement = rewriteUrlInvocation(invocation);
            out.append(replacement);
            cursor = end + 1;
        }
        return out.toString();
    }

    /** Flask templates call Python datetime.strftime; the migrated pages render the DB timestamp directly. */
    private String rewriteStrftime(String source) {
        Matcher matcher = STRFTIME.matcher(source);
        StringBuffer result = new StringBuffer();
        while (matcher.find()) matcher.appendReplacement(result, Matcher.quoteReplacement("{{ " + matcher.group(1) + " }}"));
        matcher.appendTail(result);
        return result.toString();
    }

    private String rewriteUrlInvocation(String invocation) {
        List<String> parts = splitTopLevel(invocation, ',');
        if (parts.isEmpty()) return "\"/\"";
        String endpoint = unquote(parts.get(0).trim());
        Route route = routes.get(endpoint);
        if (route == null) return "\"/\"";
        Map<String, String> values = new LinkedHashMap<>();
        for (int i = 1; i < parts.size(); i++) {
            String part = parts.get(i).trim();
            int equals = topLevelEquals(part);
            if (equals > 0) values.put(part.substring(0, equals).trim(), part.substring(equals + 1).trim());
        }

        if (endpoint.equals("static")) {
            String file = unquote(values.getOrDefault("filename", "")).replace("\\", "/");
            if (file.startsWith("/") || file.contains("..")) return "\"/\"";
            return "\"/" + escapeJinjaString(file) + "\"";
        }

        StringBuilder expression = new StringBuilder("\"");
        String[] segments = route.path.split("\\{", -1);
        expression.append(escapeJinjaString(segments[0]));
        for (int i = 1; i < segments.length; i++) {
            int close = segments[i].indexOf('}');
            if (close < 0) {
                expression.append(escapeJinjaString("{" + segments[i]));
                continue;
            }
            String key = segments[i].substring(0, close);
            expression.append("\" ~ (").append(values.getOrDefault(key, "0")).append(") ~ \"")
                    .append(escapeJinjaString(segments[i].substring(close + 1)));
        }
        for (String key : route.queryKeys) {
            if (!values.containsKey(key)) continue;
            String separator = expression.indexOf("?") >= 0 ? "&" : "?";
            expression.append("\" ~ \"").append(separator).append(key).append("=\" ~ ((")
                    .append(values.get(key)).append(")|urlencode) ~ \"");
        }
        expression.append('"');
        return expression.toString();
    }

    private int matchingParen(String text, int open) {
        int depth = 0;
        char quote = 0;
        boolean escaped = false;
        for (int i = open; i < text.length(); i++) {
            char c = text.charAt(i);
            if (quote != 0) {
                if (escaped) escaped = false;
                else if (c == '\\') escaped = true;
                else if (c == quote) quote = 0;
                continue;
            }
            if (c == '\'' || c == '"') quote = c;
            else if (c == '(') depth++;
            else if (c == ')' && --depth == 0) return i;
        }
        return -1;
    }

    private List<String> splitTopLevel(String text, char separator) {
        List<String> result = new ArrayList<>();
        int depth = 0, start = 0;
        char quote = 0;
        boolean escaped = false;
        for (int i = 0; i < text.length(); i++) {
            char c = text.charAt(i);
            if (quote != 0) {
                if (escaped) escaped = false;
                else if (c == '\\') escaped = true;
                else if (c == quote) quote = 0;
            } else if (c == '\'' || c == '"') quote = c;
            else if (c == '(' || c == '[' || c == '{') depth++;
            else if (c == ')' || c == ']' || c == '}') depth--;
            else if (c == separator && depth == 0) {
                result.add(text.substring(start, i));
                start = i + 1;
            }
        }
        result.add(text.substring(start));
        return result;
    }

    private int topLevelEquals(String text) {
        List<String> left = splitTopLevel(text, '=');
        if (left.size() < 2) return -1;
        return left.get(0).length();
    }

    private String unquote(String text) {
        if (text.length() >= 2 && ((text.charAt(0) == '\'' && text.charAt(text.length() - 1) == '\'')
                || (text.charAt(0) == '"' && text.charAt(text.length() - 1) == '"'))) {
            return text.substring(1, text.length() - 1);
        }
        return text;
    }

    private String escapeJinjaString(String text) { return text.replace("\\", "\\\\").replace("\"", "\\\""); }

    private record Route(String path, List<String> queryKeys) { }

    private Map<String, Route> routes() {
        Map<String, Route> r = new HashMap<>();
        add(r, "/", "dashboard.index"); add(r, "/dashboard", "dashboard.dashboard");
        add(r, "/presentation", "dashboard.presentation"); add(r, "/login", "auth.login");
        add(r, "/register", "auth.register"); add(r, "/logout", "auth.logout");
        add(r, "/search", "search.global_search");
        add(r, "/profile", "profile.profile"); add(r, "/profile/api", "profile.profile_api");
        add(r, "/profile/update", "profile.update_profile"); add(r, "/profile/interests/update", "profile.update_interests");
        add(r, "/profile/education/add", "profile.add_education"); add(r, "/profile/education/delete/{edu_id}", "profile.delete_education");
        add(r, "/profile/skills/add", "profile.add_skill", "profile.add_skill_alias");
        add(r, "/profile/skills/delete/{user_skill_id}", "profile.delete_skill");
        add(r, "/profile/experience/add", "profile.add_experience"); add(r, "/profile/experience/delete/{exp_id}", "profile.delete_experience");
        add(r, "/profile/projects/add", "profile.add_project"); add(r, "/profile/projects/delete/{proj_id}", "profile.delete_project");
        add(r, "/profile/certifications/add", "profile.add_certification"); add(r, "/profile/certifications/delete/{cert_id}", "profile.delete_certification");
        add(r, "/resume", "resume.upload_resume_page"); add(r, "/resume/upload", "resume.upload_resume");
        add(r, "/resume/result/{resume_id}", "resume.resume_result"); add(r, "/resume/confirm-skills", "resume.confirm_skills");
        add(r, "/resume/delete/{resume_id}", "resume.delete_resume"); add(r, "/resume/preview/{resume_id}", "resume.preview_resume");
        add(r, "/resume/reprocess/{resume_id}", "resume.reprocess_resume");
        add(r, "/careers", "career.careers", "career.list_careers"); add(r, "/career/{career_id}", "career.career_detail");
        add(r, "/api/careers", "career.api_get_careers"); add(r, "/api/careers/{career_id}", "career.api_get_career_by_id");
        add(r, "/api/career/{career_id}", "career.api_get_career_by_id"); add(r, "/api/careers/{career_id}/skills", "career.api_get_career_skills");
        add(r, "/recommendations", "career.recommendations"); add(r, "/career/recommendations", "career.career_recommendations");
        add(r, "/recommendations/recalculate", "career.recalculate_recommendations");
        add(r, "/career/recommendation-history", "career.recommendation_history");
        add(r, "/career-matches", "career.career_matches", "career.api_career_matches");
        add(r, "/api/career/recommendations", "career.api_career_recommendations");
        add(r, "/career/compare", "career.compare_careers"); add(r, "/skill-gap", "career.skill_gap");
        add(r, "/roadmap", "career.roadmap");
        add(r, "/skill-gap/", "skill_gap.skill_gap_default");
        add(r, "/skill-gap/analyze/{career_id}", "skill_gap.analyze_career_skill_gap");
        add(r, "/skill-gap/{career_id}", "skill_gap.analyze_career_skill_gap");
        add(r, "/skill-gap/api/{career_id}", "skill_gap.api_career_skill_gap");
        add(r, "/skill-gap/{career_id}/analyze", "skill_gap.force_reanalyze");
        add(r, "/skill-gap/history", "skill_gap.history");
        add(r, "/roadmap/", "roadmap.roadmap_default");
        add(r, "/career/{career_id}/learning-roadmap", "roadmap.view_career_roadmap");
        add(r, "/roadmap/{career_id}", "roadmap.view_career_roadmap");
        add(r, "/api/career/{career_id}/learning-roadmap", "roadmap.api_career_roadmap");
        add(r, "/roadmap/{career_id}/generate", "roadmap.force_regenerate_roadmap");
        add(r, "/roadmap/generate/{career_id}", "roadmap.force_regenerate_roadmap");
        add(r, "/roadmap/node/{node_id}/status", "roadmap.update_node_status");
        add(r, "/learning-roadmap/{node_id}/progress", "roadmap.update_node_status");
        add(r, "/roadmap/history", "roadmap.history");
        add(r, "/analytics", "analytics.analytics_dashboard"); add(r, "/api/analytics/skills", "analytics.api_skills");
        add(r, "/api/analytics/career-matches", "analytics.api_matches"); add(r, "/api/analytics/skill-gap", "analytics.api_gap");
        add(r, "/api/analytics/learning-progress", "analytics.api_learning"); add(r, "/api/admin/analytics", "analytics.api_admin_analytics");
        add(r, "/notifications/api", "notifications.api_notifications"); add(r, "/notifications/{notif_id}/read", "notifications.mark_read");
        add(r, "/notifications/read-all", "notifications.mark_all_read");
        add(r, "/admin/dashboard", "admin.dashboard"); add(r, "/admin/users", "admin.users");
        add(r, "/admin/users/{user_id}", "admin.user_detail"); add(r, "/admin/users/{user_id}/toggle-status", "admin.toggle_user_status");
        add(r, "/admin/users/{user_id}/delete", "admin.delete_user"); add(r, "/admin/resumes", "admin.resumes");
        add(r, "/admin/resumes/{resume_id}/view", "admin.view_resume"); add(r, "/admin/skills", "admin.skills");
        add(r, "/admin/skills/add", "admin.add_skill"); add(r, "/admin/skills/edit/{skill_id}", "admin.edit_skill");
        add(r, "/admin/skills/{skill_id}/toggle", "admin.toggle_skill"); add(r, "/admin/skills/{skill_id}/aliases", "admin.manage_skill_aliases");
        add(r, "/admin/skills/aliases/{alias_id}/delete", "admin.delete_skill_alias"); add(r, "/admin/careers", "admin.careers");
        add(r, "/admin/careers/add", "admin.add_career"); add(r, "/admin/careers/edit/{career_id}", "admin.edit_career");
        add(r, "/admin/careers/delete/{career_id}", "admin.delete_career"); add(r, "/admin/careers/{career_id}/skills", "admin.manage_career_skills");
        add(r, "/admin/careers/{career_id}/skills/add", "admin.add_career_skill");
        add(r, "/admin/careers/{career_id}/skills/delete/{skill_id}", "admin.delete_career_skill");
        add(r, "/admin/matches", "admin.matches"); add(r, "/admin/skill-gaps", "admin.skill_gaps");
        add(r, "/admin/roadmaps", "admin.roadmaps"); add(r, "/admin/roadmaps/{roadmap_id}", "admin.roadmap_detail");
        add(r, "/admin/activity", "admin.activity"); add(r, "/admin/profile", "admin.profile");
        add(r, "/admin/experiments", "admin.experiments"); add(r, "/admin/models", "admin.models");
        add(r, "/admin/models/{model_id}/promote", "admin.promote_model_route");
        add(r, "/admin/models/{model_id}/rollback", "admin.rollback_model_route");
        add(r, "/api/admin/dashboard", "api_admin.dashboard"); add(r, "/api/admin/users", "api_admin.users");
        add(r, "/api/admin/users/{user_id}", "api_admin.user_details"); add(r, "/api/admin/users/{user_id}/status", "api_admin.toggle_status");
        add(r, "/api/admin/careers", "api_admin.careers"); add(r, "/api/admin/skills", "api_admin.skills");
        add(r, "/api/admin/matches", "api_admin.matches"); add(r, "/api/admin/skill-gaps", "api_admin.skill_gaps");
        add(r, "/api/admin/roadmaps", "api_admin.roadmaps"); add(r, "/api/admin/activity", "api_admin.activity");
        add(r, "/static", "static");
        r.put("auth.login", new Route("/login", List.of("next")));
        r.put("admin.users", new Route("/admin/users", List.of("page", "search", "role", "status", "resume", "profile")));
        r.put("admin.resumes", new Route("/admin/resumes", List.of("page", "search", "status")));
        r.put("admin.skills", new Route("/admin/skills", List.of("page", "search", "category", "status")));
        r.put("admin.matches", new Route("/admin/matches", List.of("page", "search")));
        r.put("admin.skill_gaps", new Route("/admin/skill-gaps", List.of("page", "search")));
        r.put("admin.roadmaps", new Route("/admin/roadmaps", List.of("page", "search")));
        r.put("admin.activity", new Route("/admin/activity", List.of("page", "search", "type")));
        return Map.copyOf(r);
    }

    private void add(Map<String, Route> routes, String path, String... endpointNames) {
        for (String endpoint : endpointNames) routes.put(endpoint, new Route(path, List.of()));
    }
}
