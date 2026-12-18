package com.career.controller;

import com.career.matching.CareerMatchingService;
import com.career.matching.OnnxSbertService;
import com.career.matching.RoadmapService;
import com.career.matching.SkillGapService;
import com.career.repository.SqlAccess;
import com.career.service.ProfileService;
import com.career.util.PageSupport;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.junit.jupiter.api.Test;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

class HomeControllerTest {
    @Test void dashboardUsesAuthenticatedUsersDataAndShowsCompletedResumeAndCareerReadyAction() {
        PageSupport pages=mock(PageSupport.class); SqlAccess sql=mock(SqlAccess.class); ProfileService profiles=mock(ProfileService.class);
        CareerMatchingService matching=mock(CareerMatchingService.class); OnnxSbertService sbert=mock(OnnxSbertService.class);
        SkillGapService gaps=mock(SkillGapService.class); RoadmapService roadmaps=mock(RoadmapService.class);
        Map<String,Object> profile=Map.of("username","candidate","full_name","Candidate");
        when(sql.one("SELECT id FROM users WHERE LOWER(email)=LOWER(?)","candidate@example.invalid")).thenReturn(Map.of("id",33L));
        when(sql.list(anyString(),eq(33L))).thenReturn(List.of());
        when(profiles.profile(33L)).thenReturn(profile); when(profiles.skills(33L)).thenReturn(List.of());
        when(profiles.education(33L)).thenReturn(List.of()); when(profiles.experience(33L)).thenReturn(List.of());
        when(profiles.projects(33L)).thenReturn(List.of()); when(profiles.completion(33L)).thenReturn(Map.of("percentage",90));
        when(profiles.latestResume(33L)).thenReturn(Map.of("original_filename","resume.pdf","uploaded_at","today","processing_status","completed","extracted_text","resume text"));
        when(matching.evaluate(33L,5,false,false)).thenReturn(Map.of("recommendations",List.of(Map.of("career_id",1L,"career_name","Engineer","match_score",85))));
        when(gaps.analyze(33L,1L)).thenReturn(Map.of("career_name","Engineer","skill_coverage",100,"gap_percentage",0,"missing_count",0));
        when(roadmaps.generate(33L,1L)).thenReturn(Map.of("completion_percentage",100,"nodes",List.of()));
        @SuppressWarnings("unchecked") Map<String,Object>[] modelHolder=new Map[1];
        when(pages.page(eq("dashboard.html"),any(),any(),any(),anyMap())).thenAnswer(call->{modelHolder[0]=call.getArgument(4);return "dashboard";});
        HomeController controller=new HomeController(pages,sql,profiles,matching,sbert,gaps,roadmaps);

        String page=controller.dashboard(mock(HttpServletRequest.class),mock(HttpSession.class),
                new UsernamePasswordAuthenticationToken("candidate@example.invalid","",List.of()));

        assertEquals("dashboard",page); assertNotNull(modelHolder[0]);
        Map<?,?> stats=(Map<?,?>)modelHolder[0].get("stats");
        assertEquals("Analysis Complete",stats.get("resume_status"));
        assertEquals("candidate",((Map<?,?>)modelHolder[0].get("user")).get("username"));
        assertEquals("Review Career Progress",((Map<?,?>)modelHolder[0].get("next_step")).get("action"));
        verify(profiles,atLeastOnce()).profile(33L); verify(roadmaps).generate(33L,1L);
    }
}
