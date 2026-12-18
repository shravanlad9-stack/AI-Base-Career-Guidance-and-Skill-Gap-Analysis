package com.career.util;

import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletRequest;
import java.util.List;
import java.util.Map;
import static org.junit.jupiter.api.Assertions.*;

class FlaskTemplateRendererTest {
    @Test void rendersExistingJinjaLandingPageWithSpringRouteUrls() {
        FlaskTemplateRenderer renderer = new FlaskTemplateRenderer();
        String html = renderer.render("index.html", Map.of(), new MockHttpServletRequest());
        assertTrue(html.contains("CareerAI"));
        assertTrue(html.contains("href=\"/register\""));
        assertTrue(html.contains("/css/design-system.css"));
    }

    @Test void rendersExistingResumeUploadFormWithSpringEndpoint() {
        FlaskTemplateRenderer renderer = new FlaskTemplateRenderer();
        String html = renderer.render("upload_resume.html", Map.of("resumes", List.of()), new MockHttpServletRequest());

        assertTrue(html.contains("action=\"/resume/upload\""));
        assertTrue(html.contains("name=\"resume_file\""));
        assertTrue(html.contains("accept=\".pdf,.docx\""));
        assertTrue(html.contains("Maximum file size: 5 MB"));
        assertTrue(html.contains("Upload & Extract Text"));
    }
}
