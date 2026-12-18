package com.career.service;

import com.career.config.CareerAiProperties;
import com.career.entity.ResumeEntity;
import com.career.entity.UserEntity;
import com.career.nlp.ResumeParser;
import com.career.nlp.SkillNormalizer;
import com.career.repository.ResumeRepository;
import com.career.repository.SqlAccess;
import com.career.repository.UserRepository;
import org.apache.pdfbox.pdmodel.PDDocument;
import org.apache.pdfbox.pdmodel.PDPage;
import org.apache.pdfbox.pdmodel.PDPageContentStream;
import org.apache.pdfbox.pdmodel.font.PDType1Font;
import org.apache.pdfbox.pdmodel.font.Standard14Fonts;
import org.apache.poi.xwpf.usermodel.XWPFDocument;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.mock.web.MockMultipartFile;

import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

class ResumeServiceTest {
    @TempDir Path temp;

    private ResumeService resumes;
    private ResumeRepository resumeRepository;
    private UserEntity user;

    @BeforeEach
    void setUp() {
        CareerAiProperties properties = new CareerAiProperties();
        properties.setUploadDirectory(temp.resolve("stored-resumes"));
        ResumeParser parser = new ResumeParser();
        ResumeUploadService uploadService = new ResumeUploadService(properties, parser);
        ResumeProcessingService processing = new ResumeProcessingService(
                new PdfProcessingService(), new DocxProcessingService(), parser);
        SkillExtractionService skillExtraction = mock(SkillExtractionService.class);
        SkillPersistenceService skillPersistence = mock(SkillPersistenceService.class);
        SkillNormalizer normalizer = mock(SkillNormalizer.class);
        SqlAccess sql = mock(SqlAccess.class);
        UserRepository users = mock(UserRepository.class);
        resumeRepository = mock(ResumeRepository.class);
        user = new UserEntity("candidate", "candidate@example.invalid", "hash", "student");

        when(users.findById(17L)).thenReturn(Optional.of(user));
        when(resumeRepository.saveAndFlush(any(ResumeEntity.class))).thenAnswer(call -> call.getArgument(0));
        when(resumeRepository.save(any(ResumeEntity.class))).thenAnswer(call -> call.getArgument(0));
        when(skillExtraction.extractAndNormalize(anyString())).thenReturn(List.of());

        resumes = new ResumeService(properties, uploadService, processing, skillExtraction, skillPersistence, normalizer,
                sql, users, resumeRepository);
    }

    @Test
    void uploadsPdfAndCreatesCompletedJpaRecord() throws Exception {
        byte[] content = createPdf("Candidate with Java and Spring Boot experience");

        ResumeService.UploadResult result = resumes.upload(17L,
                new MockMultipartFile("resume_file", "candidate.pdf", "application/pdf", content));

        assertTrue(result.success(), result.message());
        verify(resumeRepository).saveAndFlush(any(ResumeEntity.class));
        verify(resumeRepository, atLeastOnce()).save(any(ResumeEntity.class));
        var record = org.mockito.ArgumentCaptor.forClass(ResumeEntity.class);
        verify(resumeRepository).saveAndFlush(record.capture());
        assertSame(user, record.getValue().getUser());
        assertEquals("candidate.pdf", record.getValue().getOriginalFilename());
        assertEquals("pdf", record.getValue().getFileType());
        assertEquals(content.length, record.getValue().getFileSize());
        assertEquals("completed", record.getValue().getProcessingStatus());
        assertTrue(record.getValue().getExtractedText().contains("Spring Boot"));
    }

    @Test
    void uploadsDocxAndCreatesCompletedJpaRecord() throws Exception {
        byte[] content = createDocx();

        ResumeService.UploadResult result = resumes.upload(17L,
                new MockMultipartFile("resume_file", "candidate.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", content));

        assertTrue(result.success(), result.message());
        var record = org.mockito.ArgumentCaptor.forClass(ResumeEntity.class);
        verify(resumeRepository).saveAndFlush(record.capture());
        assertEquals("docx", record.getValue().getFileType());
        assertEquals("completed", record.getValue().getProcessingStatus());
        assertTrue(record.getValue().getExtractedText().contains("Computer Science"));
    }

    @Test
    void scopesResumeLookupToTheAuthenticatedOwner() {
        when(resumeRepository.findByIdAndUser_Id(88L, 17L)).thenReturn(Optional.empty());

        assertNull(resumes.getOwned(17L, 88L));

        verify(resumeRepository).findByIdAndUser_Id(88L, 17L);
        verify(resumeRepository, never()).findById(88L);
    }

    @Test
    void invalidUploadDoesNotCreateDatabaseRecord() {
        ResumeService.UploadResult result = resumes.upload(17L,
                new MockMultipartFile("resume_file", "resume.txt", "text/plain", "not a resume".getBytes()));

        assertFalse(result.success());
        verifyNoInteractions(resumeRepository);
    }

    private byte[] createPdf(String text) throws Exception {
        Path path = temp.resolve("source.pdf");
        try (PDDocument document = new PDDocument()) {
            PDPage page = new PDPage();
            document.addPage(page);
            try (PDPageContentStream content = new PDPageContentStream(document, page)) {
                content.beginText();
                content.setFont(new PDType1Font(Standard14Fonts.FontName.HELVETICA), 12);
                content.newLineAtOffset(50, 700);
                content.showText(text);
                content.endText();
            }
            document.save(path.toFile());
        }
        return Files.readAllBytes(path);
    }

    private byte[] createDocx() throws Exception {
        Path path = temp.resolve("source.docx");
        try (XWPFDocument document = new XWPFDocument(); OutputStream output = Files.newOutputStream(path)) {
            document.createParagraph().createRun().setText("Experienced candidate with data engineering skills");
            var table = document.createTable(1, 2);
            table.getRow(0).getCell(0).setText("Education");
            table.getRow(0).getCell(1).setText("Computer Science");
            document.write(output);
        }
        return Files.readAllBytes(path);
    }
}
