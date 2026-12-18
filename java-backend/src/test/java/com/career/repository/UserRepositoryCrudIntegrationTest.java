package com.career.repository;

import com.career.entity.ProfileEntity;
import com.career.entity.UserEntity;
import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.jdbc.AutoConfigureTestDatabase;
import org.springframework.boot.test.autoconfigure.orm.jpa.DataJpaTest;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;

import java.util.Locale;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/**
 * MySQL CRUD and FK check. All writes run in the transaction supplied by
 * @DataJpaTest and are rolled back. DML is permitted only on a *_test schema.
 */
@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
class UserRepositoryCrudIntegrationTest {
    @Autowired
    private UserRepository userRepository;

    @Autowired
    private ProfileRepository profileRepository;

    @PersistenceContext
    private EntityManager entityManager;

    @BeforeEach
    void requireDedicatedTestSchema() {
        String databaseName = (String) entityManager.createNativeQuery("SELECT DATABASE()").getSingleResult();
        Assumptions.assumeTrue(databaseName != null && databaseName.toLowerCase(Locale.ROOT).endsWith("_test"),
                "CRUD integration test writes are allowed only to a MySQL database whose name ends in _test");
    }

    @Test
    void insertReadUpdateAndDeleteUserWithProfileForeignKey() {
        String token = UUID.randomUUID().toString().replace("-", "");
        UserEntity user = new UserEntity();
        user.setUsername("jpa-it-" + token.substring(0, 30));
        user.setEmail("jpa-it-" + token + "@example.invalid");
        user.setPasswordHash(new BCryptPasswordEncoder(4).encode("integration-test-only"));
        user.setRole("student");
        user.setIsActive((byte) 1);

        UserEntity savedUser = userRepository.saveAndFlush(user);
        Integer userId = savedUser.getId();
        assertNotNull(userId);
        assertEquals(user.getEmail(), userRepository.findById(userId).orElseThrow().getEmail());

        ProfileEntity profile = new ProfileEntity();
        profile.setUser(savedUser);
        profile.setFullName("Repository Integration Test");
        savedUser.setProfile(profile);
        ProfileEntity savedProfile = profileRepository.saveAndFlush(profile);
        Integer profileId = savedProfile.getId();
        assertNotNull(profileId);

        entityManager.clear();
        UserEntity loadedUser = userRepository.findById(userId).orElseThrow();
        assertEquals("Repository Integration Test", loadedUser.getProfile().getFullName());

        String updatedUsername = "jpa-updated-" + token.substring(0, 28);
        loadedUser.setUsername(updatedUsername);
        userRepository.saveAndFlush(loadedUser);
        entityManager.clear();
        assertEquals(updatedUsername, userRepository.findById(userId).orElseThrow().getUsername());

        UserEntity userToDelete = userRepository.findById(userId).orElseThrow();
        userRepository.delete(userToDelete);
        userRepository.flush();
        entityManager.clear();

        assertFalse(userRepository.findById(userId).isPresent());
        assertFalse(profileRepository.findById(profileId).isPresent());
    }
}
