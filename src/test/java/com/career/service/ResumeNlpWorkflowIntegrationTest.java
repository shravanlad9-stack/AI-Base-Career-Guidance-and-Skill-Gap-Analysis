package com.career.service;

import com.career.config.CareerAiProperties;
import com.career.entity.ResumeEntity;
import com.career.entity.UserEntity;
import com.career.nlp.ResumeParser;
import com.career.nlp.ResumeTextProcessor;
import com.career.nlp.SkillExtractor;
import com.career.nlp.SkillNormalizer;
import com.career.repository.ResumeRepository;
import com.career.repository.SkillRepository;
import com.career.repository.SqlAccess;
import com.career.repository.UserRepository;
import com.career.repository.UserSkillRepository;
import org.apache.pdfbox.pdmodel.PDDocument;
import org.apache.pdfbox.pdmodel.PDPage;
import org.apache.pdfbox.pdmodel.PDPageContentStream;
import org.apache.pdfbox.pdmodel.font.PDType1Font;
import org.apache.pdfbox.pdmodel.font.Standard14Fonts;
import org.apache.poi.xwpf.usermodel.XWPFDocument;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.boot.test.autoconfigure.jdbc.AutoConfigureTestDatabase;
import org.springframework.boot.test.autoconfigure.orm.jpa.DataJpaTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.context.annotation.Import;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.context.TestPropertySource;

import java.io.ByteArrayOutputStream;
import java.nio.file.Path;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

@DataJpaTest(showSql = false)
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@TestPropertySource(properties = {
        "spring.datasource.url=jdbc:h2:mem:resume_nlp_workflow;MODE=MySQL;DATABASE_TO_LOWER=TRUE;DB_CLOSE_DELAY=-1",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.datasource.driver-class-name=org.h2.Driver",
        "spring.jpa.hibernate.ddl-auto=create-drop",
        "spring.sql.init.mode=never"
})
@EnableConfigurationProperties(CareerAiProperties.class)
@Import({ResumeService.class, ResumeUploadService.class, ResumeProcessingService.class,
        PdfProcessingService.class, DocxProcessingService.class, ResumeParser.class, ResumeTextProcessor.class,
        SkillExtractor.class, SkillNormalizer.class, SkillExtractionService.class, SkillPersistenceService.class})
class ResumeNlpWorkflowIntegrationTest {
    @TempDir Path temp;

    @Autowired private ResumeService resumes;
    @Autowired private CareerAiProperties properties;
    @Autowired private UserRepository users;
    @Autowired private ResumeRepository resumeRepository;
    @Autowired private SkillRepository skillRepository;
    @Autowired private UserSkillRepository userSkillRepository;
    @MockBean private SqlAccess sql;

    @BeforeEach
    void configureUploadFolder() {
        properties.setUploadDirectory(temp.resolve("stored-resumes"));
    }

    @Test
    void pdfUploadExtractsNormalizesAndStoresSkillsForOnlyItsOwner() throws Exception {
        UserEntity owner = users.saveAndFlush(new UserEntity("nlp-owner", "nlp-owner@example.invalid", "hash", "student"));
        UserEntity other = users.saveAndFlush(new UserEntity("nlp-other", "nlp-other@example.invalid", "hash", "student"));
        byte[] pdf = createPdf("Java JavaScript React Native MySQL Spring Boot C++ and AWS skills.");

        ResumeService.UploadResult uploaded = resumes.upload(owner.getId(),
                new MockMultipartFile("resume_file", "candidate.pdf", "application/pdf", pdf));

        assertTrue(uploaded.success(), uploaded.message());
        ResumeEntity record = resumeRepository.findByUser_IdOrderByUploadedAtDesc(owner.getId()).getFirst();
        assertEquals("completed", record.getProcessingStatus());
        assertTrue(record.getExtractedText().contains("JavaScript"));
        List<String> names = userSkillRepository.findByUser_IdOrderBySkill_NameAsc(owner.getId()).stream()
                .map(row -> row.getSkill().getName()).toList();
        assertTrue(names.containsAll(List.of("Java", "JavaScript", "React Native", "MySQL", "Spring Boot", "C++", "AWS")), names.toString());
        assertEquals(1, names.stream().filter("Java"::equals).count());
        assertTrue(userSkillRepository.findByUser_IdOrderBySkill_NameAsc(other.getId()).isEmpty());
        assertEquals("Resume", userSkillRepository.findByUser_IdAndSource(owner.getId(), "Resume").getFirst().getSource());
        assertTrue(skillRepository.findByNameIgnoreCase("MySQL").isPresent());
    }

    @Test
    void docxUploadExtractsSkillsFromParagraphsAndTables() throws Exception {
        UserEntity owner = users.saveAndFlush(new UserEntity("docx-owner", "docx-owner@example.invalid", "hash", "student"));
        byte[] docx = createDocx();

        ResumeService.UploadResult uploaded = resumes.upload(owner.getId(), new MockMultipartFile(
                "resume_file", "candidate.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", docx));

        assertTrue(uploaded.success(), uploaded.message());
        ResumeEntity record = resumeRepository.findByUser_IdOrderByUploadedAtDesc(owner.getId()).getFirst();
        assertTrue(record.getExtractedText().contains("PostgreSQL"));
        List<String> names = userSkillRepository.findByUser_IdOrderBySkill_NameAsc(owner.getId()).stream()
                .map(row -> row.getSkill().getName()).toList();
        assertTrue(names.containsAll(List.of("Python", "Django", "PostgreSQL", "Docker")), names.toString());
    }

    private byte[] createPdf(String text) throws Exception {
        try (PDDocument document = new PDDocument(); ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            PDPage page = new PDPage();
            document.addPage(page);
            try (PDPageContentStream content = new PDPageContentStream(document, page)) {
                content.beginText();
                content.setFont(new PDType1Font(Standard14Fonts.FontName.HELVETICA), 12);
                content.newLineAtOffset(40, 700);
                content.showText(text);
                content.endText();
            }
            document.save(output);
            return output.toByteArray();
        }
    }

    private byte[] createDocx() throws Exception {
        try (XWPFDocument document = new XWPFDocument(); ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            document.createParagraph().createRun().setText("Experienced Python and Django developer with Docker skills.");
            var row = document.createTable(1, 2).getRow(0);
            row.getCell(0).setText("Database");
            row.getCell(1).setText("PostgreSQL");
            document.write(output);
            return output.toByteArray();
        }
    }
}
