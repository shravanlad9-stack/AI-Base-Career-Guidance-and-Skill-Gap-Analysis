package com.career.service;

import com.career.nlp.ResumeTextProcessor;
import com.career.nlp.SkillExtractor;
import com.career.nlp.SkillNormalizer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;

/** Complete reusable resume text to normalized skills pipeline. */
@Service
public class SkillExtractionService {
    private static final Logger log = LoggerFactory.getLogger(SkillExtractionService.class);
    private final ResumeTextProcessor textProcessor;
    private final SkillExtractor extractor;
    private final SkillNormalizer normalizer;

    public SkillExtractionService(ResumeTextProcessor textProcessor, SkillExtractor extractor, SkillNormalizer normalizer) {
        this.textProcessor = textProcessor;
        this.extractor = extractor;
        this.normalizer = normalizer;
    }

    public List<Map<String, Object>> extractAndNormalize(String resumeText) {
        try {
            String cleaned = textProcessor.clean(resumeText);
            if (cleaned.isBlank()) return List.of();
            return normalizer.normalizeExtractedSkills(extractor.extractSkillsStructured(cleaned));
        } catch (RuntimeException ex) {
            log.error("NLP skill extraction pipeline failed (inputLength={}): {}",
                    resumeText == null ? 0 : resumeText.length(), ex.getMessage(), ex);
            throw ex;
        }
    }
}
