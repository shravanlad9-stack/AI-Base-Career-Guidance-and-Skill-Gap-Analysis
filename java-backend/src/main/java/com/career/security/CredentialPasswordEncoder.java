package com.career.security;

import com.lambdaworks.crypto.SCrypt;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

/**
 * Writes BCrypt hashes and verifies the BCrypt, Werkzeug scrypt, and Werkzeug
 * PBKDF2 formats used by the existing Flask database. New credentials are always
 * written using BCrypt. A legacy literal value is accepted only to preserve
 * accounts created by early versions of the Flask app and is upgraded on login.
 */
public final class CredentialPasswordEncoder implements PasswordEncoder {
    private static final String LONG_BCRYPT_PREFIX = "{bcrypt-sha256}";
    private static final Pattern SCRYPT = Pattern.compile("^scrypt:(\\d+):(\\d+):(\\d+)\\$([^$]+)\\$([0-9a-fA-F]+)$");
    private static final Pattern PBKDF2 = Pattern.compile("^pbkdf2:(sha1|sha256|sha512):(\\d+)\\$([^$]+)\\$([0-9a-fA-F]+)$");
    private final BCryptPasswordEncoder bcrypt = new BCryptPasswordEncoder(12);

    @Override
    public String encode(CharSequence rawPassword) {
        if (rawPassword == null) throw new IllegalArgumentException("Password cannot be null");
        if (rawPassword.toString().getBytes(StandardCharsets.UTF_8).length > 72) {
            return LONG_BCRYPT_PREFIX + bcrypt.encode(sha256Hex(rawPassword));
        }
        return bcrypt.encode(rawPassword);
    }

    @Override
    public boolean matches(CharSequence rawPassword, String encodedPassword) {
        if (rawPassword == null || encodedPassword == null) return false;
        if (encodedPassword.startsWith(LONG_BCRYPT_PREFIX)) {
            return bcrypt.matches(sha256Hex(rawPassword), encodedPassword.substring(LONG_BCRYPT_PREFIX.length()));
        }
        if (encodedPassword.startsWith("$2a$") || encodedPassword.startsWith("$2b$") || encodedPassword.startsWith("$2y$")) {
            return bcrypt.matches(rawPassword, encodedPassword);
        }
        try {
            Matcher scrypt = SCRYPT.matcher(encodedPassword);
            if (scrypt.matches()) {
                int n = Integer.parseInt(scrypt.group(1));
                int r = Integer.parseInt(scrypt.group(2));
                int p = Integer.parseInt(scrypt.group(3));
                if (n < 2 || n > (1 << 20) || Integer.bitCount(n) != 1 || r < 1 || r > 32 || p < 1 || p > 16
                        || (long) n * r > (1 << 20) || (long) n * r * p > (1 << 21)) {
                    return false;
                }
                byte[] salt = scrypt.group(4).getBytes(StandardCharsets.UTF_8);
                byte[] expected = HexFormat.of().parseHex(scrypt.group(5));
                if (expected.length < 16 || expected.length > 128) return false;
                byte[] actual = SCrypt.scrypt(rawPassword.toString().getBytes(StandardCharsets.UTF_8), salt, n, r, p, expected.length);
                return MessageDigest.isEqual(expected, actual);
            }
            Matcher pbkdf2 = PBKDF2.matcher(encodedPassword);
            if (pbkdf2.matches()) {
                String digest = pbkdf2.group(1).toUpperCase(java.util.Locale.ROOT);
                int iterations = Integer.parseInt(pbkdf2.group(2));
                if (iterations < 1 || iterations > 10_000_000) return false;
                byte[] salt = pbkdf2.group(3).getBytes(StandardCharsets.UTF_8);
                byte[] expected = HexFormat.of().parseHex(pbkdf2.group(4));
                if (expected.length < 16 || expected.length > 128) return false;
                PBEKeySpec spec = new PBEKeySpec(rawPassword.toString().toCharArray(), salt, iterations, expected.length * 8);
                byte[] actual = SecretKeyFactory.getInstance("PBKDF2WithHmac" + digest).generateSecret(spec).getEncoded();
                spec.clearPassword();
                return MessageDigest.isEqual(expected, actual);
            }
        } catch (Exception ignored) {
            return false;
        }
        // Early database versions permitted literal stored passwords. Verify once
        // and let Spring replace the value with BCrypt after successful login.
        byte[] raw = rawPassword.toString().getBytes(StandardCharsets.UTF_8);
        byte[] legacy = encodedPassword.getBytes(StandardCharsets.UTF_8);
        return MessageDigest.isEqual(raw, legacy);
    }

    @Override
    public boolean upgradeEncoding(String encodedPassword) {
        if (encodedPassword == null || encodedPassword.isBlank()) return true;
        if (encodedPassword.startsWith(LONG_BCRYPT_PREFIX)) return false;
        if (encodedPassword.startsWith("$2a$") || encodedPassword.startsWith("$2b$") || encodedPassword.startsWith("$2y$")) {
            return false;
        }
        // Werkzeug's scrypt and PBKDF2 values are already salted, one-way hashes.
        // Keep those long-password-compatible hashes instead of truncating them to BCrypt's 72-byte limit.
        return !SCRYPT.matcher(encodedPassword).matches() && !PBKDF2.matcher(encodedPassword).matches();
    }

    private String sha256Hex(CharSequence rawPassword) {
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256")
                    .digest(rawPassword.toString().getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(digest);
        } catch (Exception exception) {
            throw new IllegalStateException("SHA-256 is not available", exception);
        }
    }
}
