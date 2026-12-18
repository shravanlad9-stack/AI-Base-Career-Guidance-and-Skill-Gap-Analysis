package com.career.security;

import com.career.entity.UserEntity;
import com.career.repository.UserRepository;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.security.core.userdetails.UserDetailsPasswordService;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class DatabaseUserDetailsService implements UserDetailsService, UserDetailsPasswordService {
    private final UserRepository users;

    public DatabaseUserDetailsService(UserRepository users) { this.users = users; }

    @Override
    @Transactional(readOnly = true)
    public UserDetails loadUserByUsername(String email) throws UsernameNotFoundException {
        UserEntity account = users.findByEmailIgnoreCase(email)
                .orElseThrow(() -> new UsernameNotFoundException("Invalid email or password"));
        String role = "admin".equalsIgnoreCase(account.getRole()) ? "ADMIN" : "STUDENT";
        return User.withUsername(account.getEmail())
                .password(account.getPasswordHash())
                .roles(role)
                .disabled(!account.isActive())
                .build();
    }

    @Override
    @Transactional
    public UserDetails updatePassword(UserDetails user, String newPassword) {
        UserEntity account = users.findByEmailIgnoreCase(user.getUsername())
                .orElseThrow(() -> new UsernameNotFoundException("Account not found"));
        account.setPasswordHash(newPassword);
        users.save(account);
        return loadUserByUsername(account.getEmail());
    }
}
