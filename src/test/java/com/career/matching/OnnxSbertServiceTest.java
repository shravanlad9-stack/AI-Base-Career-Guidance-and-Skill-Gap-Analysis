package com.career.matching;

import com.career.config.CareerAiProperties;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class OnnxSbertServiceTest {
    @Test void reportsDisabledModelAndCalculatesCosineSimilarity() {
        CareerAiProperties properties = new CareerAiProperties();
        properties.getSbert().setEnabled(false);
        OnnxSbertService service = new OnnxSbertService(properties);
        assertFalse(service.isAvailable());
        assertEquals(0.6, service.cosineSimilarity(new float[]{1, 0}, new float[]{0.6f, 0.8f}), 0.0001);
        assertEquals(0.0, service.cosineSimilarity(new float[]{1}, new float[]{-1}), 0.0001);
    }
}
