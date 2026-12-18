package com.career.nlp;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class ResumeParserTest {
    private final ResumeParser parser = new ResumeParser();

    @Test void validatesPdfAndDocxMagicBytes() {
        assertTrue(parser.validateMagicBytes(new byte[]{'%', 'P', 'D', 'F', '-'}, "pdf"));
        assertTrue(parser.validateMagicBytes(new byte[]{'P', 'K', 3, 4}, "docx"));
        assertFalse(parser.validateMagicBytes(new byte[]{'P', 'K', 3, 4}, "pdf"));
        assertFalse(parser.validateMagicBytes(new byte[]{'%', 'P', 'D', 'F'}, "docx"));
    }

    @Test void cleansAndNormalizesExtractedText() {
        assertEquals("Career AI\n\nResume", parser.cleanText("  Career   AI\r\n\r\n\tResume  "));
        assertEquals("AI", parser.cleanText("ＡＩ"));
    }
}
