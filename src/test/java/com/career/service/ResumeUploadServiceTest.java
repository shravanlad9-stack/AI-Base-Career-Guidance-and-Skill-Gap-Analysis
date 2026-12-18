package com.career.service;

import com.career.config.CareerAiProperties;
import com.career.nlp.ResumeParser;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.mock.web.MockMultipartFile;

import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.charset.StandardCharsets;

import static org.junit.jupiter.api.Assertions.*;

class ResumeUploadServiceTest {
    @TempDir Path temp;

    private CareerAiProperties properties;
    private ResumeUploadService uploads;

    @BeforeEach
    void setUp() {
        properties = new CareerAiProperties();
        properties.setUploadDirectory(temp.resolve("private-resumes"));
        uploads = new ResumeUploadService(properties, new ResumeParser());
    }

    @Test
    void storesPdfUsingUuidAndSanitizedBasename() throws Exception {
        byte[] pdf = validPdfBytes();
        var stored = uploads.store(new MockMultipartFile("resume_file", "../../candidate resume.pdf", "application/pdf", pdf));

        assertTrue(stored.storedFilename().matches("[0-9a-f]{32}_candidate_resume\\.pdf"));
        assertEquals(properties.getUploadDirectory().toAbsolutePath().normalize(), stored.root());
        assertTrue(stored.path().startsWith(stored.root()));
        assertArrayEquals(pdf, Files.readAllBytes(stored.path()));
        assertEquals("pdf", stored.extension());
    }

    @Test
    void limitsSanitizedNamesToTheExistingDatabaseColumnSizes() throws Exception {
        String longName = "a".repeat(300) + ".pdf";
        var stored = uploads.store(new MockMultipartFile("resume_file", longName, "application/pdf", validPdfBytes()));

        assertTrue(stored.originalFilename().length() <= 222);
        assertTrue(stored.storedFilename().length() <= 255);
        assertTrue(stored.originalFilename().endsWith(".pdf"));
    }

    @Test
    void acceptsDocxExtensionAndZipSignature() throws Exception {
        var stored = uploads.store(new MockMultipartFile("resume_file", "candidate.DOCX", null,
                new byte[]{'P', 'K', 3, 4, 9, 8, 7}));

        assertEquals("docx", stored.extension());
        assertTrue(Files.isRegularFile(stored.path()));
    }

    @Test
    void rejectsUnsupportedExtension() {
        var error = assertThrows(ResumeUploadService.UploadException.class,
                () -> uploads.store(new MockMultipartFile("resume_file", "candidate.txt", "text/plain", validPdfBytes())));
        assertTrue(error.getMessage().contains("PDF or DOCX"));
    }

    @Test
    void rejectsEmptyFiles() {
        var error = assertThrows(ResumeUploadService.UploadException.class,
                () -> uploads.store(new MockMultipartFile("resume_file", "empty.pdf", "application/pdf", new byte[0])));
        assertTrue(error.getMessage().contains("empty"));
    }

    @Test
    void rejectsMismatchedMagicBytes() {
        var error = assertThrows(ResumeUploadService.UploadException.class,
                () -> uploads.store(new MockMultipartFile("resume_file", "fake.pdf", "application/pdf", new byte[]{'P', 'K', 3, 4})));
        assertTrue(error.getMessage().contains("valid PDF"));
    }

    @Test
    void rejectsFilesAboveTheFiveMibLimit() {
        byte[] oversized = new byte[(int) properties.getMaxResumeBytes() + 1];
        oversized[0] = '%'; oversized[1] = 'P'; oversized[2] = 'D'; oversized[3] = 'F';

        var error = assertThrows(ResumeUploadService.UploadException.class,
                () -> uploads.store(new MockMultipartFile("resume_file", "large.pdf", "application/pdf", oversized)));

        assertTrue(error.getMessage().contains("5 MB"));
        assertFalse(Files.exists(properties.getUploadDirectory()));
    }

    @Test
    void deletesOnlyAStoredFileWithinItsUploadDirectory() throws Exception {
        var stored = uploads.store(new MockMultipartFile("resume_file", "candidate.pdf", null, validPdfBytes()));
        Path outside = temp.resolve("outside.pdf");
        Files.write(outside, validPdfBytes());

        uploads.deleteStoredFile(stored);

        assertFalse(Files.exists(stored.path()));
        assertTrue(Files.exists(outside));
    }

    private byte[] validPdfBytes() {
        return "%PDF-1.4\nresume-content".getBytes(StandardCharsets.US_ASCII);
    }
}
