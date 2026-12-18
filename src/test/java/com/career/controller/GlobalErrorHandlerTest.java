package com.career.controller;

import com.career.util.PageSupport;
import jakarta.servlet.RequestDispatcher;
import jakarta.servlet.http.HttpSession;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.Authentication;
import org.springframework.web.server.ResponseStatusException;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

class GlobalErrorHandlerTest {

    @Test
    void returnsJsonPayloadForApiRoutes() {
        PageSupport pages = mock(PageSupport.class);
        GlobalErrorHandler handler = new GlobalErrorHandler(pages);
        MockHttpServletRequest request = new MockHttpServletRequest("GET", "/error");
        request.setAttribute(RequestDispatcher.ERROR_STATUS_CODE, 404);
        request.setAttribute(RequestDispatcher.ERROR_REQUEST_URI, "/api/careers/999");

        ResponseEntity<?> response = handler.handleError(request, mock(HttpSession.class), mock(Authentication.class));

        assertEquals(HttpStatus.NOT_FOUND, response.getStatusCode());
        assertInstanceOf(Map.class, response.getBody());
        assertEquals(false, ((Map<?, ?>) response.getBody()).get("success"));
        assertEquals(404, ((Map<?, ?>) response.getBody()).get("status"));
        verifyNoInteractions(pages);
    }

    @Test
    void rendersHtmlErrorTemplateForBrowserNotFound() {
        PageSupport pages = mock(PageSupport.class);
        when(pages.page(eq("404.html"), any(), any(), any(), anyMap())).thenReturn("<html>404</html>");
        GlobalErrorHandler handler = new GlobalErrorHandler(pages);
        MockHttpServletRequest request = new MockHttpServletRequest("GET", "/career/999");

        ResponseEntity<?> response = handler.handleResponseStatus(
                new ResponseStatusException(HttpStatus.NOT_FOUND), request, mock(HttpSession.class), mock(Authentication.class));

        assertEquals(HttpStatus.NOT_FOUND, response.getStatusCode());
        assertEquals("<html>404</html>", response.getBody());
    }

    @Test
    void renders403TemplateForAccessDeniedOnBrowserRoutes() {
        PageSupport pages = mock(PageSupport.class);
        when(pages.page(eq("403.html"), any(), any(), any(), anyMap())).thenReturn("<html>403</html>");
        GlobalErrorHandler handler = new GlobalErrorHandler(pages);
        MockHttpServletRequest request = new MockHttpServletRequest("GET", "/admin/users");

        ResponseEntity<?> response = handler.handleAccessDenied(request, mock(HttpSession.class), mock(Authentication.class));

        assertEquals(HttpStatus.FORBIDDEN, response.getStatusCode());
        assertEquals("<html>403</html>", response.getBody());
    }

    @Test
    void fallsBackSafelyIfTemplateRenderingThrowsDuringDatabaseOutage() {
        PageSupport pages = mock(PageSupport.class);
        when(pages.page(eq("500.html"), any(), any(), any(), anyMap())).thenThrow(new IllegalStateException("DB down"));
        GlobalErrorHandler handler = new GlobalErrorHandler(pages);
        MockHttpServletRequest request = new MockHttpServletRequest("GET", "/dashboard");

        ResponseEntity<?> response = handler.handleUnhandledException(
                new RuntimeException("boom"), request, mock(HttpSession.class), mock(Authentication.class));

        assertEquals(HttpStatus.INTERNAL_SERVER_ERROR, response.getStatusCode());
        String body = assertInstanceOf(String.class, response.getBody());
        assertTrue(body.contains("500"));
        assertFalse(body.contains("boom"));
    }
}
