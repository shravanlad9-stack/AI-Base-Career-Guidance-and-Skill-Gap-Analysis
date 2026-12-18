package com.career;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.autoconfigure.security.servlet.UserDetailsServiceAutoConfiguration;
import org.springframework.boot.autoconfigure.domain.EntityScan;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;

@SpringBootApplication(exclude = UserDetailsServiceAutoConfiguration.class)
@EntityScan(basePackages = "com.career.entity")
@EnableJpaRepositories(basePackages = "com.career.repository")
public class CareerGuidanceApplication {
    public static void main(String[] args) {
        SpringApplication.run(CareerGuidanceApplication.class, args);
    }
}
