package com.career.security;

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

    @Test void rejectsLegacyPlaintextPasswordsWhenDisabledForProduction() {
        CredentialPasswordEncoder strictEncoder = new CredentialPasswordEncoder(false);
        assertFalse(strictEncoder.matches("plain-password", "plain-password"));
        String bcryptHash = strictEncoder.encode("plain-password");
        assertTrue(strictEncoder.matches("plain-password", bcryptHash));
    }
}
