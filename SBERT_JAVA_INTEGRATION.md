# SBERT Java ONNX Integration Architecture

**Model:** `sentence-transformers/all-MiniLM-L6-v2`  
**Java Service:** [OnnxSbertService.java](file:///d:/Recharch%20Project/src/main/java/com/career/matching/OnnxSbertService.java)  
**Runtime Library:** `com.microsoft.onnxruntime:onnxruntime:1.25.0` (CPU execution in Java — zero Python dependency)

---

## 1. Python Original vs. Java ONNX Comparison

| Aspect | Python (`ml/semantic_matcher.py`) | Java (`OnnxSbertService.java`) |
|---|---|---|
| **Model** | `sentence-transformers/all-MiniLM-L6-v2` | `sentence-transformers/all-MiniLM-L6-v2` ONNX export (`models/all-MiniLM-L6-v2/model.onnx`) |
| **Tokenizer** | HuggingFace BERT WordPiece | Java WordPiece tokenizer loading `models/all-MiniLM-L6-v2/vocab.txt` (`231,508` bytes, 30,522 tokens) |
| **Max Sequence Length** | 256 tokens | `MAX_TOKENS = 256` (`[CLS]` ... `[SEP]`) |
| **Preprocessing** | Lowercasing, punctuation/whitespace tokenization | NFD Unicode normalization, diacritic stripping (`\p{M}+`), control-char cleanup, `##` subword greedy longest-match, `[UNK]` fallback |
| **Input Tensors** | `input_ids`, `attention_mask`, `token_type_ids` | `OnnxTensor` `long[1][len]` for `input_ids`, `attention_mask`, and optional `token_type_ids` |
| **Pooling Strategy** | Attention-masked mean pooling | Attention-masked mean pooling across `last_hidden_state` / `token_embeddings` (`selectEmbedding`) |
| **Normalization** | L2 unit norm | L2 unit normalization (`normalize`) |
| **Embedding Dimension** | `384` | `EXPECTED_DIMENSION = 384` (verified on startup via self-probe) |
| **Cosine Similarity** | Normalized dot product clamped `[0, 1]` | `cosineSimilarity(float[] left, float[] right)` clamped `[0.0, 1.0]` |
| **Hybrid Combination** | `0.70 * rule + 0.30 * semantic` | `0.70 * rule + 0.30 * semantic` (`RULE_MATCH_WEIGHT` / `SEMANTIC_MATCH_WEIGHT`) |
| **Fallback Behavior** | Rule-only when SentenceTransformer fails to load | Rule-only (`100%` rule coverage) when model file is missing or disabled |

---

## 2. Verified Model Artifacts (`models/all-MiniLM-L6-v2/`)
- `model.onnx`: `86.21 MB` — verified SHA-256 `6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452`
- `vocab.txt`: `231,508` bytes — verified presence of `[PAD]`, `[UNK]`, `[CLS]`, `[SEP]`

---

## 3. Caching, Telemetry & Health Endpoints
- Bounded in-memory embedding cache (`MAX_CACHE_ENTRIES = 2048`).
- Runtime telemetry exposed via `OnnxSbertService.getMetrics()`: `load_time_ms`, `inference_count`, `failure_count`, `cache_hits`, `cache_size`, `last_latency_ms`, `avg_latency_ms`.
- Startup self-test in `initialize()` verifies `probe.length == 384` and `cosineSimilarity(probe, probe) >= 0.999`.
- Exposed via `GET /health`, Actuator `/actuator/health` ([SbertHealthIndicator.java](file:///d:/Recharch%20Project/src/main/java/com/career/monitoring/SbertHealthIndicator.java)), `GET /api/admin/monitoring`, and `POST /api/admin/sbert/reload`.

---

## 4. Runtime Verification Observed
- `OnnxSbertIntegrationTest` passes cleanly against `models/all-MiniLM-L6-v2/model.onnx`, confirming `384`-d embeddings and higher semantic similarity for `"Backend Software Engineer"` than `"Graphic Designer"` given a Java/Spring Boot/MySQL resume profile.
- Live Spring Boot `/health` check on port `8080` reported: `"sbert_available": true`, `"sbert_status": "ready"`, `"sbert_model": "sentence-transformers/all-MiniLM-L6-v2"`, `"embedding_dimension": 384`, `"load_time_ms": 1869`.
