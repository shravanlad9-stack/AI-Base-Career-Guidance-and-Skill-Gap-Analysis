package com.career.service;

import com.career.entity.SkillEntity;
import com.career.entity.UserEntity;
import com.career.entity.UserSkillEntity;
import com.career.nlp.SkillNormalizer;
import com.career.repository.SkillRepository;
import com.career.repository.SqlAccess;
import com.career.repository.UserRepository;
import com.career.repository.UserSkillRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

class SkillPersistenceServiceTest {
    private SkillRepository skills;
    private UserSkillRepository userSkills;
    private UserRepository users;
    private SkillPersistenceService service;
    private UserEntity user;

    @BeforeEach
    void setUp() {
        skills = mock(SkillRepository.class);
        userSkills = mock(UserSkillRepository.class);
        users = mock(UserRepository.class);
        user = new UserEntity("candidate", "candidate@example.invalid", "hash", "student");
        when(users.findById(10L)).thenReturn(Optional.of(user));
        when(userSkills.findByUser_IdAndSource(10L, "Resume")).thenReturn(List.of());
        service = new SkillPersistenceService(skills, userSkills, users, new SkillNormalizer(mock(SqlAccess.class)));
    }

    @Test
    void preservesManualProfileSourceWhenExtractedInResume() {
        SkillEntity python = new SkillEntity("Python", "Programming");
        UserSkillEntity existingProfileSkill = new UserSkillEntity(user, python, "Advanced", "Profile");
        when(skills.findByNameIgnoreCase("Python")).thenReturn(Optional.of(python));
        when(userSkills.findByUser_IdAndSkill_Id(10L, python.getId())).thenReturn(Optional.of(existingProfileSkill));

        service.synchronizeResumeSkills(10L, List.of(Map.of("canonical_name", "Python", "category", "Programming")));

        assertEquals("Profile", existingProfileSkill.getSource());
        assertEquals("Advanced", existingProfileSkill.getSkillLevel());
        verify(userSkills, never()).save(any(UserSkillEntity.class));
    }

    @Test
    void createsResumeSourcedSkillWhenNotAlreadyPresent() {
        SkillEntity docker = new SkillEntity("Docker", "DevOps");
        when(skills.findByNameIgnoreCase("Docker")).thenReturn(Optional.of(docker));
        when(userSkills.findByUser_IdAndSkill_Id(10L, docker.getId())).thenReturn(Optional.empty());

        service.synchronizeResumeSkills(10L, List.of(Map.of("canonical_name", "Docker", "category", "DevOps")));

        var captor = org.mockito.ArgumentCaptor.forClass(UserSkillEntity.class);
        verify(userSkills).save(captor.capture());
        assertEquals("Resume", captor.getValue().getSource());
        assertEquals("Intermediate", captor.getValue().getSkillLevel());
    }
}
