package com.career.matching;

import ai.onnxruntime.*;
import com.career.config.CareerAiProperties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.nio.file.Files;
import java.text.Normalizer;
import java.time.Instant;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** CPU Sentence-BERT inference for the pinned all-MiniLM-L6-v2 ONNX export. */
@Service
public class OnnxSbertService implements AutoCloseable {
    private static final Logger log = LoggerFactory.getLogger(OnnxSbertService.class);
    private static final int EXPECTED_DIMENSION = 384;
    private static final int MAX_TOKENS = 256;
    private static final int MAX_CACHE_ENTRIES = 2048;
    private final CareerAiProperties properties;
    private final Map<String, Integer> vocabulary = new HashMap<>();
    private final Map<String, float[]> embeddingCache = new ConcurrentHashMap<>();
    private final AtomicLong inferenceCount = new AtomicLong();
    private final AtomicLong failureCount = new AtomicLong();
    private final AtomicLong cacheHits = new AtomicLong();
    private final AtomicLong totalLatencyNanos = new AtomicLong();
    private final AtomicLong lastLatencyNanos = new AtomicLong();
    private volatile OrtEnvironment environment;
    private volatile OrtSession session;
    private volatile String status = "disabled";
    private volatile String lastError = "";
    private volatile long loadTimeMs = 0L;
    private volatile Instant loadedAt;

    public OnnxSbertService(CareerAiProperties properties) {
        this.properties = properties;
        initialize();
    }

    public boolean isAvailable() { return session != null && "ready".equals(status); }
    public String getStatus() { return status; }
    public String getModelName() { return "sentence-transformers/all-MiniLM-L6-v2"; }
    public int getEmbeddingDimension() { return EXPECTED_DIMENSION; }

    public synchronized boolean reload() {
        closeSession();
        vocabulary.clear();
        embeddingCache.clear();
        initialize();
        return isAvailable();
    }

    public Map<String, Object> getMetrics() {
        long count = inferenceCount.get();
        double avgMs = count == 0 ? 0.0 : (totalLatencyNanos.get() / 1_000_000.0) / count;
        double lastMs = lastLatencyNanos.get() / 1_000_000.0;
        Map<String, Object> metrics = new LinkedHashMap<>();
        metrics.put("available", isAvailable());
        metrics.put("status", status);
        metrics.put("model_name", getModelName());
        metrics.put("embedding_dimension", EXPECTED_DIMENSION);
        metrics.put("load_time_ms", loadTimeMs);
        metrics.put("loaded_at", loadedAt == null ? null : loadedAt.toString());
        metrics.put("inference_count", count);
        metrics.put("failure_count", failureCount.get());
        metrics.put("cache_hits", cacheHits.get());
        metrics.put("cache_size", embeddingCache.size());
        metrics.put("last_latency_ms", Math.round(lastMs * 100.0) / 100.0);
        metrics.put("avg_latency_ms", Math.round(avgMs * 100.0) / 100.0);
        metrics.put("last_error", lastError == null || lastError.isBlank() ? null : lastError);
        return metrics;
    }

    public float[] embed(String text) {
        if (!isAvailable() || text == null || text.isBlank()) return null;
        String key = text.trim();
        float[] cached = embeddingCache.get(key);
        if (cached != null) {
            cacheHits.incrementAndGet();
            return cached.clone();
        }
        long startNanos = System.nanoTime();
        try {
            long[] ids = tokenIds(key);
            long[] mask = new long[ids.length];
            Arrays.fill(mask, 1L);
            Map<String, OnnxTensor> inputs = new HashMap<>();
            inputs.put("input_ids", OnnxTensor.createTensor(environment, new long[][]{ids}));
            if (session.getInputNames().contains("attention_mask")) {
                inputs.put("attention_mask", OnnxTensor.createTensor(environment, new long[][]{mask}));
            }
            if (session.getInputNames().contains("token_type_ids")) {
                inputs.put("token_type_ids", OnnxTensor.createTensor(environment, new long[][]{new long[ids.length]}));
            }
            try (OrtSession.Result result = session.run(inputs)) {
                float[] vector = selectEmbedding(result, mask);
                if (vector == null || vector.length != EXPECTED_DIMENSION) {
                    failureCount.incrementAndGet();
                    lastError = "Unexpected embedding dimension";
                    log.error("SBERT ONNX inference failed: unexpected embedding dimension");
                    return null;
                }
                normalize(vector);
                long elapsedNanos = System.nanoTime() - startNanos;
                inferenceCount.incrementAndGet();
                totalLatencyNanos.addAndGet(elapsedNanos);
                lastLatencyNanos.set(elapsedNanos);
                if (embeddingCache.size() >= MAX_CACHE_ENTRIES) {
                    embeddingCache.clear();
                }
                embeddingCache.put(key, vector.clone());
                return vector;
            } finally {
                for (OnnxTensor tensor : inputs.values()) tensor.close();
            }
        } catch (Exception e) {
            long elapsedNanos = System.nanoTime() - startNanos;
            lastLatencyNanos.set(elapsedNanos);
            failureCount.incrementAndGet();
            lastError = e.getMessage();
            log.error("SBERT ONNX inference failed: {}", e.getMessage());
            return null;
        }
    }

    public double cosineSimilarity(float[] left, float[] right) {
        if (left == null || right == null || left.length != right.length || left.length == 0) return 0.0;
        double dot = 0.0, normLeft = 0.0, normRight = 0.0;
        for (int i = 0; i < left.length; i++) {
            dot += left[i] * right[i];
            normLeft += left[i] * left[i];
            normRight += right[i] * right[i];
        }
        if (normLeft == 0 || normRight == 0) return 0.0;
        return Math.max(0.0, Math.min(1.0, dot / (Math.sqrt(normLeft) * Math.sqrt(normRight))));
    }

    private void initialize() {
        long startNanos = System.nanoTime();
        if (!properties.getSbert().isEnabled()) {
            status = "disabled by configuration";
            lastError = "";
            loadTimeMs = 0L;
            return;
        }
        try {
            if (!Files.isRegularFile(properties.getSbert().getModelPath())) {
                status = "model file missing: " + properties.getSbert().getModelPath();
                lastError = status;
                log.warn("SBERT is unavailable: {}. See models/all-MiniLM-L6-v2/README.md.", status);
                return;
            }
            if (!Files.isRegularFile(properties.getSbert().getVocabPath())) {
                status = "WordPiece vocabulary missing: " + properties.getSbert().getVocabPath();
                lastError = status;
                log.warn("SBERT is unavailable: {}.", status);
                return;
            }
            loadVocabulary(properties.getSbert().getVocabPath());
            environment = OrtEnvironment.getEnvironment();
            try (OrtSession.SessionOptions options = new OrtSession.SessionOptions()) {
                session = environment.createSession(properties.getSbert().getModelPath().toString(), options);
            }
            Set<String> inputNames = session.getInputNames();
            if (!inputNames.contains("input_ids")) throw new IllegalStateException("ONNX graph does not expose input_ids");
            if (!inputNames.contains("attention_mask")) throw new IllegalStateException("ONNX graph does not expose attention_mask");
            status = "ready";
            float[] probe = embed("A candidate develops software using Java and SQL.");
            if (probe == null || probe.length != EXPECTED_DIMENSION || cosineSimilarity(probe, probe) < 0.999) {
                throw new IllegalStateException("ONNX model did not produce a valid 384-dimensional embedding");
            }
            embeddingCache.clear();
            inferenceCount.set(0);
            totalLatencyNanos.set(0);
            lastLatencyNanos.set(0);
            cacheHits.set(0);
            failureCount.set(0);
            lastError = "";
            loadedAt = Instant.now();
            loadTimeMs = (System.nanoTime() - startNanos) / 1_000_000L;
            log.info("Loaded {} with verified {}-dimension normalized embeddings from {} in {} ms.", getModelName(), EXPECTED_DIMENSION,
                    properties.getSbert().getModelPath(), loadTimeMs);
        } catch (Exception e) {
            status = "model validation failed: " + e.getMessage();
            lastError = status;
            loadTimeMs = (System.nanoTime() - startNanos) / 1_000_000L;
            log.error("SBERT is unavailable: {}", status);
            closeSession();
        }
    }

    private void loadVocabulary(java.nio.file.Path path) throws IOException {
        List<String> lines = Files.readAllLines(path);
        for (int i = 0; i < lines.size(); i++) vocabulary.put(lines.get(i), i);
        for (String token : List.of("[PAD]", "[UNK]", "[CLS]", "[SEP]")) {
            if (!vocabulary.containsKey(token)) throw new IllegalStateException("vocab.txt is missing " + token);
        }
    }

    private long[] tokenIds(String text) {
        List<String> pieces = new ArrayList<>();
        pieces.add("[CLS]");
        for (String token : basicTokens(text)) {
            if (pieces.size() >= MAX_TOKENS - 1) break;
            pieces.addAll(wordPieces(token, MAX_TOKENS - pieces.size() - 1));
        }
        pieces.add("[SEP]");
        long[] ids = new long[pieces.size()];
        for (int i = 0; i < pieces.size(); i++) ids[i] = vocabulary.getOrDefault(pieces.get(i), vocabulary.get("[UNK]"));
        return ids;
    }

    private List<String> basicTokens(String text) {
        String lower = Normalizer.normalize(text.toLowerCase(Locale.ROOT), Normalizer.Form.NFD)
                .replaceAll("\\p{M}+", "").replaceAll("[\\p{Cc}\\p{Cf}]", " ");
        Matcher matcher = Pattern.compile("[\\p{L}\\p{N}]+|[^\\s\\p{L}\\p{N}]").matcher(lower);
        List<String> result = new ArrayList<>();
        while (matcher.find()) result.add(matcher.group());
        return result;
    }

    private List<String> wordPieces(String token, int remaining) {
        if (token.isBlank() || remaining <= 0) return List.of();
        if (vocabulary.containsKey(token)) return List.of(token);
        if (token.codePointCount(0, token.length()) > 100) return List.of("[UNK]");
        List<String> output = new ArrayList<>();
        int start = 0;
        while (start < token.length()) {
            int end = token.length();
            String matched = null;
            while (start < end) {
                String subword = token.substring(start, end);
                if (start > 0) subword = "##" + subword;
                if (vocabulary.containsKey(subword)) { matched = subword; break; }
                end -= Character.charCount(token.codePointBefore(end));
            }
            if (matched == null) return List.of("[UNK]");
            output.add(matched);
            if (output.size() >= remaining) break;
            start = end;
        }
        return output;
    }

    private float[] selectEmbedding(OrtSession.Result result, long[] mask) throws OrtException {
        String chosen = null;
        for (String preferred : List.of("sentence_embedding", "sentence_embeddings", "embeddings", "last_hidden_state", "token_embeddings")) {
            if (result.get(preferred).isPresent()) { chosen = preferred; break; }
        }
        if (chosen == null) chosen = session.getOutputNames().iterator().next();
        Object value = result.get(chosen).orElseThrow().getValue();
        if (value instanceof float[][][] sequence) {
            if (sequence.length == 0 || sequence[0].length == 0) return null;
            int dimensions = sequence[0][0].length;
            float[] pooled = new float[dimensions];
            long count = 0;
            for (int token = 0; token < Math.min(sequence[0].length, mask.length); token++) {
                if (mask[token] == 0) continue;
                for (int d = 0; d < dimensions; d++) pooled[d] += sequence[0][token][d];
                count++;
            }
            if (count == 0) return null;
            for (int d = 0; d < dimensions; d++) pooled[d] /= count;
            return pooled;
        }
        if (value instanceof float[][] matrix && matrix.length > 0) return matrix[0].clone();
        if (value instanceof float[] vector) return vector.clone();
        throw new IllegalStateException("Unsupported SBERT output type: " + value.getClass().getName());
    }

    private void normalize(float[] vector) {
        double squared = 0.0;
        for (float value : vector) squared += value * value;
        double norm = Math.sqrt(squared);
        if (norm == 0.0) throw new IllegalStateException("SBERT returned a zero vector");
        for (int i = 0; i < vector.length; i++) vector[i] /= (float) norm;
    }

    private void closeSession() {
        if (session != null) try { session.close(); } catch (Exception ignored) { }
        session = null;
    }

    @Override public void close() { closeSession(); }
}
