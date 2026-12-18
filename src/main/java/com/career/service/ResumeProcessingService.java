package com.career.service;

import com.career.nlp.ResumeParser;
import org.springframework.stereotype.Service;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Locale;

@Service
public class ResumeProcessingService {
    private static final int MIN_READABLE_CHARACTERS = 10;

    private final PdfProcessingService pdfProcessing;
    private final DocxProcessingService docxProcessing;
    private final ResumeParser parser;

    public ResumeProcessingService(PdfProcessingService pdfProcessing,
                                   DocxProcessingService docxProcessing,
                                   ResumeParser parser) {
        this.pdfProcessing = pdfProcessing;
        this.docxProcessing = docxProcessing;
        this.parser = parser;
    }

    public String process(Path file, String extension) {
        if (file == null || !Files.isRegularFile(file)) {
            throw new ResumeProcessingException("The stored resume file is unavailable.");
        }
        String format = extension == null ? "" : extension.toLowerCase(Locale.ROOT).replaceFirst("^\\.", "");
        String raw = switch (format) {
            case "pdf" -> pdfProcessing.extractText(file);
            case "docx" -> docxProcessing.extractText(file);
            default -> throw new ResumeProcessingException("Only PDF and DOCX resumes are supported.");
        };
        String cleaned = parser.cleanText(raw);
        if (cleaned.length() < MIN_READABLE_CHARACTERS) {
            throw new ResumeProcessingException("We could not read text from this resume. Please upload another file.");
        }
        return cleaned;
    }
}
