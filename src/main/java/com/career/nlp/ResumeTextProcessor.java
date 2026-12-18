package com.career.nlp;

import org.springframework.stereotype.Component;

/** Reuses the resume text cleanup rules before NLP matching. */
@Component
public class ResumeTextProcessor {
    private final ResumeParser parser;

    public ResumeTextProcessor(ResumeParser parser) { this.parser = parser; }

    public String clean(String text) { return parser.cleanText(text); }
}
