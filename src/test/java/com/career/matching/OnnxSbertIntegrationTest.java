package com.career.matching;

import com.career.config.CareerAiProperties;
import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.Test;

import java.nio.file.Files;
import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Verifies real ONNX Runtime SBERT inference against models/all-MiniLM-L6-v2
 * when the pinned model and vocabulary files are present locally.
 */
class OnnxSbertIntegrationTest {
    @Test
    void loadsRealOnnxModelAndRanksRelevantCareerHigher() {
        Path model = Path.of("models", "all-MiniLM-L6-v2", "model.onnx");
        Path vocab = Path.of("models", "all-MiniLM-L6-v2", "vocab.txt");
        Assumptions.assumeTrue(Files.isRegularFile(model) && Files.isRegularFile(vocab),
                "SBERT ONNX artifacts missing; run scripts/download_sbert_model.ps1 first.");

        CareerAiProperties properties = new CareerAiProperties();
        properties.getSbert().setEnabled(true);
        properties.getSbert().setModelPath(model);
        properties.getSbert().setVocabPath(vocab);

        try (OnnxSbertService service = new OnnxSbertService(properties)) {
            assertTrue(service.isAvailable(), "Expected SBERT ONNX session to be ready: " + service.getStatus());
            assertEquals("ready", service.getStatus());

            float[] candidate = service.embed("Java developer experienced with Spring Boot REST APIs and MySQL databases");
            float[] backend = service.embed("Backend Software Engineer building Java microservices and SQL databases");
            float[] designer = service.embed("Graphic Designer creating brand logos and print illustrations");

            assertNotNull(candidate);
            assertNotNull(backend);
            assertNotNull(designer);
            assertEquals(384, candidate.length);

            double backendSim = service.cosineSimilarity(candidate, backend);
            double designerSim = service.cosineSimilarity(candidate, designer);
            assertTrue(backendSim > designerSim,
                    "Expected backend similarity (" + backendSim + ") > graphic designer similarity (" + designerSim + ")");
            assertTrue((long) service.getMetrics().get("inference_count") >= 3);
            assertEquals(0L, service.getMetrics().get("failure_count"));

            assertTrue(service.reload());
        }
    }
}
