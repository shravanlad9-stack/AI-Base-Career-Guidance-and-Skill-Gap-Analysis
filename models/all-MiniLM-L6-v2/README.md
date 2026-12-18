# Sentence-BERT model files

Run `powershell -ExecutionPolicy Bypass -File scripts/download_sbert_model.ps1` from the project root. The script fetches the ONNX model and matching WordPiece vocabulary from the pinned `sentence-transformers/all-MiniLM-L6-v2` revision and checks the model SHA-256 before accepting it.

The application reports SBERT as unavailable until both `model.onnx` and `vocab.txt` exist. While unavailable, recommendations explicitly identify that only rule-based scores are being used; the application does not call those semantic scores.
