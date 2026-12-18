package com.career.service;

import com.career.dto.RegistrationForm;
import com.career.entity.ActivityLogEntity;
import com.career.entity.ProfileEntity;
import com.career.entity.UserEntity;
import com.career.exception.AuthBusinessException;
import com.career.repository.ActivityLogRepository;
import com.career.repository.ProfileRepository;
import com.career.repository.UserRepository;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Locale;
import java.util.regex.Pattern;

@Service
public class AuthService {
    private static final Pattern EMAIL = Pattern.compile("^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$");

    private final UserRepository users;
    private final ProfileRepository profiles;
    private final ActivityLogRepository activityLogs;
    private final PasswordEncoder passwordEncoder;

    public AuthService(UserRepository users, ProfileRepository profiles,
                       ActivityLogRepository activityLogs, PasswordEncoder passwordEncoder) {
        this.users = users;
        this.profiles = profiles;
        this.activityLogs = activityLogs;
        this.passwordEncoder = passwordEncoder;
    }

    @Transactional
    public UserEntity register(RegistrationForm form) {
        validate(form);

        String fullName = form.getFull_name().strip();
        String email = form.getEmail().strip().toLowerCase(Locale.ROOT);
        String username = email.substring(0, email.indexOf('@')).toLowerCase(Locale.ROOT);
        if (username.length() > 50) {
            throw new AuthBusinessException("The part of the email before @ must be 50 characters or fewer.");
        }
        if (users.existsByEmailIgnoreCase(email)) {
            throw new AuthBusinessException("An account with this email already exists.");
        }
        if (users.existsByUsernameIgnoreCase(username)) {
            throw new AuthBusinessException("An account already uses this email name. Please use a different email.");
        }

        try {
            UserEntity user = new UserEntity();
            user.setUsername(username);
            user.setEmail(email);
            user.setPasswordHash(passwordEncoder.encode(form.getPassword()));
            user.setRole("student");
            user.setIsActive((byte) 1);
            UserEntity saved = users.saveAndFlush(user);

            ProfileEntity profile = new ProfileEntity();
            profile.setUser(saved);
            profile.setFullName(fullName);
            profile.setPhone(form.getPhone());
            profiles.save(profile);

            ActivityLogEntity activity = new ActivityLogEntity();
            activity.setUser(saved);
            activity.setActivityType("USER_REGISTERED");
            activity.setTitle("New User Registration");
            activity.setDescription("Account created for " + username + " (" + email + ").");
            activityLogs.save(activity);
            return saved;
        } catch (DataIntegrityViolationException exception) {
            // The unique indexes remain the final protection against concurrent duplicate submissions.
            if (isDuplicateKey(exception)) {
                throw new AuthBusinessException("Account details already exist. Please check your email and try again.");
            }
            throw exception;
        }
    }

    @Transactional
    public String recordSuccessfulLogin(String email, boolean admin) {
        UserEntity user = users.findByEmailIgnoreCase(email)
                .orElseThrow(() -> new AuthBusinessException("Authenticated account no longer exists."));
        String displayName = profiles.findByUser_Id(user.getId())
                .map(ProfileEntity::getFullName)
                .filter(name -> name != null && !name.isBlank())
                .orElse(user.getUsername());

        if (admin) {
            ActivityLogEntity activity = new ActivityLogEntity();
            activity.setUser(user);
            activity.setActivityType("ADMIN_LOGIN");
            activity.setTitle("Administrator Logged In");
            activity.setDescription("Admin " + displayName + " accessed the administrative console.");
            activityLogs.save(activity);
        }
        return displayName;
    }

    private void validate(RegistrationForm form) {
        if (form == null || form.getFull_name() == null || form.getFull_name().isBlank()) {
            throw new AuthBusinessException("Please enter your full name.");
        }
        if (form.getFull_name().strip().length() > 100) {
            throw new AuthBusinessException("Full name must be 100 characters or fewer.");
        }
        String email = form.getEmail();
        if (email == null || email.length() > 100 || !EMAIL.matcher(email).matches()) {
            throw new AuthBusinessException("Please enter a valid email address.");
        }
        String password = form.getPassword();
        if (password == null || password.length() < 8) {
            throw new AuthBusinessException("Password must contain at least 8 characters.");
        }
        if (password.length() > 4096) {
            throw new AuthBusinessException("Password must be no longer than 4096 characters.");
        }
        if (!password.equals(form.getConfirm_password())) {
            throw new AuthBusinessException("Passwords do not match.");
        }
        if (form.getPhone() != null && form.getPhone().length() > 20) {
            throw new AuthBusinessException("Phone number must be 20 characters or fewer.");
        }
    }

    private boolean isDuplicateKey(DataIntegrityViolationException exception) {
        if (exception instanceof DuplicateKeyException) return true;
        Throwable cause = exception;
        while (cause != null) {
            if (cause instanceof java.sql.SQLException sqlException && sqlException.getErrorCode() == 1062) return true;
            cause = cause.getCause();
        }
        return false;
    }
}
