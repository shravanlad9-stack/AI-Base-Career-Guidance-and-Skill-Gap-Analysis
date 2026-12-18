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
 * PBKDF2 formats used by the existing Flask database. Legacy hashes are upgraded
 * by DaoAuthenticationProvider after a successful login.
 */
public final class CredentialPasswordEncoder implements PasswordEncoder {
    private static final Pattern SCRYPT = Pattern.compile("^scrypt:(\\d+):(\\d+):(\\d+)\\$([^$]+)\\$([0-9a-fA-F]+)$");
    private static final Pattern PBKDF2 = Pattern.compile("^pbkdf2:sha256:(\\d+)\\$([^$]+)\\$([0-9a-fA-F]+)$");
    private final BCryptPasswordEncoder bcrypt = new BCryptPasswordEncoder(12);
    private final boolean allowLegacyPlaintext;

    public CredentialPasswordEncoder() {
        this(true);
    }

    public CredentialPasswordEncoder(boolean allowLegacyPlaintext) {
        this.allowLegacyPlaintext = allowLegacyPlaintext;
    }

    @Override
    public String encode(CharSequence rawPassword) {
        return bcrypt.encode(rawPassword);
    }

    @Override
    public boolean matches(CharSequence rawPassword, String encodedPassword) {
        if (rawPassword == null || encodedPassword == null) return false;
        if (encodedPassword.startsWith("$2a$") || encodedPassword.startsWith("$2b$") || encodedPassword.startsWith("$2y$")) {
            return bcrypt.matches(rawPassword, encodedPassword);
        }
        try {
            Matcher scrypt = SCRYPT.matcher(encodedPassword);
            if (scrypt.matches()) {
                int n = Integer.parseInt(scrypt.group(1));
                int r = Integer.parseInt(scrypt.group(2));
                int p = Integer.parseInt(scrypt.group(3));
                byte[] salt = scrypt.group(4).getBytes(StandardCharsets.UTF_8);
                byte[] expected = HexFormat.of().parseHex(scrypt.group(5));
                byte[] actual = SCrypt.scrypt(rawPassword.toString().getBytes(StandardCharsets.UTF_8), salt, n, r, p, expected.length);
                return MessageDigest.isEqual(expected, actual);
            }
            Matcher pbkdf2 = PBKDF2.matcher(encodedPassword);
            if (pbkdf2.matches()) {
                int iterations = Integer.parseInt(pbkdf2.group(1));
                byte[] salt = pbkdf2.group(2).getBytes(StandardCharsets.UTF_8);
                byte[] expected = HexFormat.of().parseHex(pbkdf2.group(3));
                PBEKeySpec spec = new PBEKeySpec(rawPassword.toString().toCharArray(), salt, iterations, expected.length * 8);
                byte[] actual = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
                spec.clearPassword();
                return MessageDigest.isEqual(expected, actual);
            }
        } catch (Exception ignored) {
            return false;
        }
        // Early database versions permitted literal stored passwords. Disabled in production via
        // careerai.security.allow-legacy-plaintext=false; when enabled, verify once and upgrade to BCrypt.
        if (!allowLegacyPlaintext) {
            return false;
        }
        return MessageDigest.isEqual(rawPassword.toString().getBytes(StandardCharsets.UTF_8), encodedPassword.getBytes(StandardCharsets.UTF_8));
    }

    @Override
    public boolean upgradeEncoding(String encodedPassword) {
        return encodedPassword == null || !encodedPassword.startsWith("$2");
    }
}
