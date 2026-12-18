package com.career.security;

import com.lambdaworks.crypto.SCrypt;
import org.junit.jupiter.api.Test;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;
import java.nio.charset.StandardCharsets;
import java.util.HexFormat;
import static org.junit.jupiter.api.Assertions.*;

class CredentialPasswordEncoderTest {
    private final CredentialPasswordEncoder encoder = new CredentialPasswordEncoder();

    @Test void writesBcryptAndVerifiesIt() {
        String encoded = encoder.encode("CareerAI-Secure-2026");
        assertTrue(encoded.startsWith("$2"));
        assertTrue(encoder.matches("CareerAI-Secure-2026", encoded));
        assertFalse(encoder.matches("wrong-password", encoded));
    }

    @Test void verifiesWerkzeugPbkdf2Hash() throws Exception {
        String password = "legacy-password";
        byte[] salt = "legacy-salt".getBytes(StandardCharsets.UTF_8);
        PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, 1000, 256);
        byte[] derived = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
        String stored = "pbkdf2:sha256:1000$legacy-salt$" + HexFormat.of().formatHex(derived);
        assertTrue(encoder.matches(password, stored));
        assertFalse(encoder.matches("bad-password", stored));
    }

    @Test void verifiesWerkzeugScryptHash() throws Exception {
        String password = "legacy-scrypt-password";
        byte[] salt = "legacy-scrypt-salt".getBytes(StandardCharsets.UTF_8);
        byte[] derived = SCrypt.scrypt(password.getBytes(StandardCharsets.UTF_8), salt, 1024, 8, 1, 32);
        String stored = "scrypt:1024:8:1$legacy-scrypt-salt$" + HexFormat.of().formatHex(derived);
        assertTrue(encoder.matches(password, stored));
        assertFalse(encoder.matches("bad-password", stored));
        assertFalse(encoder.upgradeEncoding(stored));
    }

    @Test void legacyLiteralPasswordIsMatchedAndScheduledForBcryptUpgrade() {
        String stored = "legacy-pass";
        assertTrue(encoder.matches(stored, stored));
        assertFalse(encoder.matches("wrong-pass", stored));
        assertTrue(encoder.upgradeEncoding(stored));
        assertTrue(encoder.encode(stored).startsWith("$2"));
    }

    @Test void longPasswordsUseBcryptWithSha256PrehashWithoutTruncation() {
        String password = "p".repeat(100);
        String encoded = encoder.encode(password);
        assertTrue(encoded.startsWith("{bcrypt-sha256}$2"));
        assertTrue(encoder.matches(password, encoded));
        assertFalse(encoder.matches(password.substring(1), encoded));
        assertFalse(encoder.upgradeEncoding(encoded));
    }
}
