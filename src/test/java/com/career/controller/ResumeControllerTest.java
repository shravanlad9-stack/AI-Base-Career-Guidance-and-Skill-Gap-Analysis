package com.career.controller;

import com.career.nlp.SkillNormalizer;
import com.career.repository.SqlAccess;
import com.career.service.ResumeService;
import com.career.util.PageSupport;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.core.io.InputStreamResource;
import org.springframework.http.HttpStatus;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.Authentication;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.*;

class ResumeControllerTest {
    @TempDir Path temp;

    @Test
    void anotherUsersResumeIsNotFound() {
        ResumeService resumes = mock(ResumeService.class);
        SqlAccess sql = mock(SqlAccess.class);
        ResumeController controller = controller(resumes, sql);
        when(sql.one(anyString(), any(Object[].class))).thenReturn(Map.of("id", 17L));
        when(resumes.getOwned(17L, 88L)).thenReturn(null);

        var result = controller.preview(88L, authentication());

        assertEquals(HttpStatus.NOT_FOUND, result.getStatusCode());
        verify(resumes).getOwned(17L, 88L);
    }

    @Test
    void authorizedUserCanRetrieveTheirResumeFile() throws Exception {
        ResumeService resumes = mock(ResumeService.class);
        SqlAccess sql = mock(SqlAccess.class);
        ResumeController controller = controller(resumes, sql);
        Path file = temp.resolve("stored.pdf");
        byte[] bytes = "%PDF-1.4-private-file".getBytes();
        Files.write(file, bytes);
        when(sql.one(anyString(), any(Object[].class))).thenReturn(Map.of("id", 17L));
        when(resumes.getOwned(17L, 42L)).thenReturn(Map.of(
                "stored_filename", "uuid_candidate.pdf", "original_filename", "candidate.pdf", "file_type", "pdf"));
        when(resumes.filePath("uuid_candidate.pdf")).thenReturn(file);

        var response = controller.preview(42L, authentication());

        assertEquals(HttpStatus.OK, response.getStatusCode());
        assertEquals("application/pdf", response.getHeaders().getContentType().toString());
        assertInstanceOf(InputStreamResource.class, response.getBody());
        try (var input = ((InputStreamResource) response.getBody()).getInputStream()) {
            assertArrayEquals(bytes, input.readAllBytes());
        }
        verify(resumes).getOwned(17L, 42L);
    }

    private ResumeController controller(ResumeService resumes, SqlAccess sql) {
        return new ResumeController(resumes, sql, mock(PageSupport.class), mock(SkillNormalizer.class), new ObjectMapper());
    }

    private Authentication authentication() {
        return new UsernamePasswordAuthenticationToken("candidate@example.invalid", "unused", List.of());
    }
}
