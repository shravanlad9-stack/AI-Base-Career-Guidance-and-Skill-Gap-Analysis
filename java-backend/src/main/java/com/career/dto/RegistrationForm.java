package com.career.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

/** Form names intentionally match the existing Flask HTML field names. */
public class RegistrationForm {
    @NotBlank(message = "Please enter your full name.")
    @Size(max = 100, message = "Full name must be 100 characters or fewer.")
    private String full_name;

    @NotBlank(message = "Please enter a valid email address.")
    @Size(max = 100, message = "Email address must be 100 characters or fewer.")
    @Pattern(regexp = "^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$",
            message = "Please enter a valid email address.")
    private String email;

    @NotBlank(message = "Password cannot be empty.")
    @Size(min = 8, max = 4096, message = "Password must contain at least 8 characters and no more than 4096 characters.")
    private String password;

    @NotBlank(message = "Please confirm your password.")
    @Size(min = 8, max = 4096, message = "Password confirmation is invalid.")
    private String confirm_password;

    @Size(max = 20, message = "Phone number must be 20 characters or fewer.")
    private String phone;

    public String getFull_name() { return full_name; }
    public void setFull_name(String full_name) { this.full_name = trimToNull(full_name); }

    public String getEmail() { return email; }
    public void setEmail(String email) { this.email = trimToNull(email); }

    public String getPassword() { return password; }
    public void setPassword(String password) { this.password = password; }

    public String getConfirm_password() { return confirm_password; }
    public void setConfirm_password(String confirm_password) { this.confirm_password = confirm_password; }

    public String getPhone() { return phone; }
    public void setPhone(String phone) { this.phone = trimToNull(phone); }

    private String trimToNull(String value) {
        if (value == null) return null;
        String trimmed = value.strip();
        return trimmed.isEmpty() ? null : trimmed;
    }
}
