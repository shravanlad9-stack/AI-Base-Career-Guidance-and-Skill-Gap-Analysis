package com.career.nlp;

import org.springframework.stereotype.Component;

import java.text.Normalizer;
import java.util.ArrayList;
import java.util.List;

/** Shared resume file validation and extracted-text cleanup utilities. */
@Component
public class ResumeParser {
    public boolean validateMagicBytes(byte[] header, String extension) {
        if (header == null || header.length < 4) return false;
        if ("pdf".equalsIgnoreCase(extension)) {
            return header[0] == '%' && header[1] == 'P' && header[2] == 'D' && header[3] == 'F';
        }
        return "docx".equalsIgnoreCase(extension)
                && header[0] == 'P' && header[1] == 'K' && header[2] == 3 && header[3] == 4;
    }

    public String cleanText(String text) {
        if (text == null || text.isBlank()) return "";
        String normalized = Normalizer.normalize(text, Normalizer.Form.NFKC)
                .replace("\r\n", "\n").replace('\r', '\n').replace('\t', ' ')
                .replaceAll("[\\x00-\\x08\\x0B\\x0C\\x0E-\\x1F\\x7F-\\x9F]", "");
        List<String> cleaned = new ArrayList<>();
        boolean previousBlank = false;
        for (String rawLine : normalized.split("\n", -1)) {
            String line = rawLine.replaceAll("[^\\S\\n]+", " ").trim();
            if (!line.isEmpty()) {
                cleaned.add(line);
                previousBlank = false;
            } else if (!previousBlank && !cleaned.isEmpty()) {
                cleaned.add("");
                previousBlank = true;
            }
        }
        while (!cleaned.isEmpty() && cleaned.get(0).isEmpty()) cleaned.remove(0);
        while (!cleaned.isEmpty() && cleaned.get(cleaned.size() - 1).isEmpty()) cleaned.remove(cleaned.size() - 1);
        return String.join("\n", cleaned);
    }
}
