package com.career.service;

import org.apache.pdfbox.Loader;
import org.apache.pdfbox.pdmodel.PDDocument;
import org.apache.pdfbox.text.PDFTextStripper;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

@Service
public class PdfProcessingService {
    public String extractText(Path file) {
        if (file == null || !Files.isRegularFile(file)) {
            throw new ResumeProcessingException("The uploaded PDF is unavailable.");
        }
        try (PDDocument document = Loader.loadPDF(file.toFile())) {
            if (document.isEncrypted()) {
                throw new ResumeProcessingException("Encrypted or password-protected PDFs cannot be processed.");
            }
            if (document.getNumberOfPages() == 0) {
                throw new ResumeProcessingException("The uploaded PDF has no pages.");
            }
            PDFTextStripper stripper = new PDFTextStripper();
            stripper.setPageEnd("\n\n");
            String text = stripper.getText(document);
            return text == null ? "" : text;
        } catch (ResumeProcessingException e) {
            throw e;
        } catch (IOException | RuntimeException e) {
            throw new ResumeProcessingException("The PDF is invalid or could not be read.", e);
        }
    }
}
