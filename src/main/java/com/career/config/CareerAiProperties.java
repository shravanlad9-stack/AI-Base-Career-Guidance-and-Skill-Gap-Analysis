package com.career.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

import java.nio.file.Path;

@ConfigurationProperties(prefix = "careerai")
public class CareerAiProperties {
    private Path uploadDirectory = Path.of("uploads", "resumes");
    private long maxResumeBytes = 5L * 1024 * 1024;
    private final Sbert sbert = new Sbert();
    private final Matching matching = new Matching();

    public Path getUploadDirectory() { return uploadDirectory; }
    public void setUploadDirectory(Path uploadDirectory) { this.uploadDirectory = uploadDirectory; }
    public long getMaxResumeBytes() { return maxResumeBytes; }
    public void setMaxResumeBytes(long maxResumeBytes) { this.maxResumeBytes = maxResumeBytes; }
    public Sbert getSbert() { return sbert; }
    public Matching getMatching() { return matching; }

    public static class Sbert {
        private Path modelPath = Path.of("models", "all-MiniLM-L6-v2", "model.onnx");
        private Path vocabPath = Path.of("models", "all-MiniLM-L6-v2", "vocab.txt");
        private boolean enabled = true;
        public Path getModelPath() { return modelPath; }
        public void setModelPath(Path modelPath) { this.modelPath = modelPath; }
        public Path getVocabPath() { return vocabPath; }
        public void setVocabPath(Path vocabPath) { this.vocabPath = vocabPath; }
        public boolean isEnabled() { return enabled; }
        public void setEnabled(boolean enabled) { this.enabled = enabled; }
    }

    public static class Matching {
        private double ruleWeight = 0.70;
        private double semanticWeight = 0.30;
        public double getRuleWeight() { return ruleWeight; }
        public void setRuleWeight(double ruleWeight) { this.ruleWeight = ruleWeight; }
        public double getSemanticWeight() { return semanticWeight; }
        public void setSemanticWeight(double semanticWeight) { this.semanticWeight = semanticWeight; }
    }
}
