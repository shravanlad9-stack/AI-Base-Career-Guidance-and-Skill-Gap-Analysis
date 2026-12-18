package com.career.service;

import com.career.nlp.ResumeParser;
import org.apache.pdfbox.pdmodel.PDDocument;
import org.apache.pdfbox.pdmodel.PDPage;
import org.apache.pdfbox.pdmodel.PDPageContentStream;
import org.apache.pdfbox.pdmodel.font.PDType1Font;
import org.apache.pdfbox.pdmodel.font.Standard14Fonts;
import org.apache.poi.xwpf.usermodel.XWPFDocument;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.*;

class ResumeProcessingServiceTest {
    @TempDir Path temp;

    private ResumeProcessingService processing;

    @BeforeEach
    void setUp() {
        processing = new ResumeProcessingService(new PdfProcessingService(), new DocxProcessingService(), new ResumeParser());
    }

    @Test
    void extractsPdfText() throws Exception {
        Path pdf = temp.resolve("candidate.pdf");
        createPdf(pdf, "Candidate with Java and Spring Boot experience");

        String text = processing.process(pdf, "pdf");

        assertTrue(text.contains("Java"));
        assertTrue(text.contains("Spring Boot"));
    }

    @Test
    void extractsDocxParagraphsAndTableCells() throws Exception {
        Path docx = temp.resolve("candidate.docx");
        try (XWPFDocument document = new XWPFDocument(); OutputStream output = Files.newOutputStream(docx)) {
            document.createParagraph().createRun().setText("Candidate experienced in data engineering");
            var table = document.createTable(1, 2);
            table.getRow(0).getCell(0).setText("Education");
            table.getRow(0).getCell(1).setText("Computer Science");
            document.write(output);
        }

        String text = processing.process(docx, ".DOCX");

        assertTrue(text.contains("data engineering"));
        assertTrue(text.contains("Education | Computer Science"));
    }

    @Test
    void rejectsCorruptedPdf() throws Exception {
        Path pdf = temp.resolve("corrupt.pdf");
        Files.write(pdf, "%PDF-this-is-not-a-pdf".getBytes());

        ResumeProcessingException error = assertThrows(ResumeProcessingException.class,
                () -> processing.process(pdf, "pdf"));

        assertTrue(error.getMessage().contains("PDF"));
    }

    @Test
    void rejectsPdfWithNoReadableText() throws Exception {
        Path pdf = temp.resolve("blank.pdf");
        try (PDDocument document = new PDDocument()) {
            document.addPage(new PDPage());
            document.save(pdf.toFile());
        }

        ResumeProcessingException error = assertThrows(ResumeProcessingException.class,
                () -> processing.process(pdf, "pdf"));

        assertTrue(error.getMessage().contains("could not read text"));
    }

    @Test
    void rejectsInvalidDocx() throws Exception {
        Path docx = temp.resolve("invalid.docx");
        Files.write(docx, new byte[]{'P', 'K', 3, 4, 0, 1, 2, 3});

        assertThrows(ResumeProcessingException.class, () -> processing.process(docx, "docx"));
    }

    private void createPdf(Path target, String text) throws Exception {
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
            document.save(target.toFile());
        }
    }
}
