package com.career.service;

import com.career.config.CareerAiProperties;
import com.career.nlp.ResumeParser;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Arrays;
import java.util.Locale;
import java.util.UUID;

@Service
public class ResumeUploadService {
    private final CareerAiProperties properties;
    private final ResumeParser parser;

    public ResumeUploadService(CareerAiProperties properties, ResumeParser parser) {
        this.properties = properties;
        this.parser = parser;
    }

    public StoredResume store(MultipartFile file) {
        if (file == null || file.getOriginalFilename() == null || file.getOriginalFilename().isBlank()) {
            throw new UploadException("Please upload a PDF or DOCX resume.");
        }
        if (file.isEmpty() || file.getSize() == 0) {
            throw new UploadException("Uploaded resume file is empty or corrupted.");
        }
        if (file.getSize() > properties.getMaxResumeBytes()) {
            throw new UploadException("Resume file is too large. Maximum size is 5 MB.");
        }

        String original = safeFilename(file.getOriginalFilename());
        String extension = extension(original);
        if (!"pdf".equals(extension) && !"docx".equals(extension)) {
            throw new UploadException("Please upload a PDF or DOCX resume.");
        }

        byte[] bytes;
        try {
            bytes = file.getBytes();
        } catch (IOException e) {
            throw new UploadException("Unable to read the uploaded resume.", e);
        }
        if (bytes.length == 0) throw new UploadException("Uploaded resume file is empty or corrupted.");
        if (bytes.length > properties.getMaxResumeBytes()) {
            throw new UploadException("Resume file is too large. Maximum size is 5 MB.");
        }
        if (!parser.validateMagicBytes(Arrays.copyOf(bytes, Math.min(512, bytes.length)), extension)) {
            throw new UploadException("Please upload a valid PDF or DOCX resume.");
        }

        Path root = properties.getUploadDirectory().toAbsolutePath().normalize();
        try {
            Files.createDirectories(root);
            Path realRoot = root.toRealPath();
            String storedName = UUID.randomUUID().toString().replace("-", "") + "_" + original;
            Path destination = realRoot.resolve(storedName).normalize();
            if (!destination.startsWith(realRoot)) throw new UploadException("Invalid filename.");
            Files.write(destination, bytes, StandardOpenOption.CREATE_NEW, StandardOpenOption.WRITE);
            return new StoredResume(original, storedName, extension, bytes.length, destination, realRoot);
        } catch (UploadException e) {
            throw e;
        } catch (IOException e) {
            throw new UploadException("Failed to save file to server storage.", e);
        }
    }

    public void deleteStoredFile(StoredResume stored) {
        if (stored == null) return;
        try {
            Path path = stored.path().toAbsolutePath().normalize();
            if (path.startsWith(stored.root())) Files.deleteIfExists(path);
        } catch (IOException ignored) {
            // The database operation remains authoritative; orphan cleanup can be retried operationally.
        }
    }

    private String safeFilename(String value) {
        String input = value.replace('\\', '/');
        input = input.substring(input.lastIndexOf('/') + 1);
        input = input.replaceAll("[^A-Za-z0-9._ -]", "_").replaceAll("\\s+", "_").replaceAll("\\.{2,}", ".");
        if (input.isBlank()) return "resume_" + UUID.randomUUID().toString().substring(0, 8) + ".pdf";
        if (input.length() > 222) {
            int dot = input.lastIndexOf('.');
            String suffix = dot > 0 ? input.substring(dot) : "";
            input = input.substring(0, 222 - suffix.length()) + suffix;
        }
        return input;
    }

    private String extension(String filename) {
        int dot = filename.lastIndexOf('.');
        return dot < 0 ? "" : filename.substring(dot + 1).toLowerCase(Locale.ROOT);
    }

    public record StoredResume(String originalFilename, String storedFilename, String extension,
                               int size, Path path, Path root) { }

    public static class UploadException extends RuntimeException {
        public UploadException(String message) { super(message); }
        public UploadException(String message, Throwable cause) { super(message, cause); }
    }
}
