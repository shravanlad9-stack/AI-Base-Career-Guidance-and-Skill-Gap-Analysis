package com.career.service;

import org.apache.poi.xwpf.usermodel.XWPFDocument;
import org.apache.poi.xwpf.usermodel.XWPFParagraph;
import org.apache.poi.xwpf.usermodel.XWPFTable;
import org.apache.poi.xwpf.usermodel.XWPFTableCell;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

@Service
public class DocxProcessingService {
    public String extractText(Path file) {
        if (file == null || !Files.isRegularFile(file)) {
            throw new ResumeProcessingException("The uploaded DOCX file is unavailable.");
        }
        try (InputStream input = Files.newInputStream(file); XWPFDocument document = new XWPFDocument(input)) {
            List<String> chunks = new ArrayList<>();
            for (XWPFParagraph paragraph : document.getParagraphs()) {
                String text = paragraph.getText();
                if (text != null && !text.isBlank()) chunks.add(text.trim());
            }
            for (XWPFTable table : document.getTables()) {
                for (var row : table.getRows()) {
                    List<String> cells = new ArrayList<>();
                    for (XWPFTableCell cell : row.getTableCells()) {
                        String value = cell.getText().trim();
                        if (!value.isBlank() && (cells.isEmpty() || !cells.get(cells.size() - 1).equals(value))) {
                            cells.add(value);
                        }
                    }
                    if (!cells.isEmpty()) chunks.add(String.join(" | ", cells));
                }
            }
            return String.join("\n\n", chunks);
        } catch (IOException | RuntimeException e) {
            throw new ResumeProcessingException("The DOCX document is invalid or could not be read.", e);
        }
    }
}
