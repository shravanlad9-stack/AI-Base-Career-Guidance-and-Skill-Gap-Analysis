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
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ResponseBody;

import java.util.*;

@Controller
public class HomeController {
    private final PageSupport pages;
    private final SqlAccess sql;
    private final ProfileService profiles;
    private final CareerMatchingService matching;
    private final OnnxSbertService sbert;
    private final SkillGapService gaps;
    private final RoadmapService roadmaps;

    public HomeController(PageSupport pages, SqlAccess sql, ProfileService profiles, CareerMatchingService matching, OnnxSbertService sbert,
                          SkillGapService gaps, RoadmapService roadmaps) {
        this.pages=pages; this.sql=sql; this.profiles=profiles; this.matching=matching; this.sbert=sbert; this.gaps=gaps; this.roadmaps=roadmaps;
    }

    @GetMapping("/") @ResponseBody
    public String index(HttpServletRequest request, HttpSession session, Authentication auth) {
        return pages.page("index.html", request, session, auth, Map.of());
    }

    @GetMapping("/presentation") @ResponseBody
    public String presentation(HttpServletRequest request, HttpSession session, Authentication auth) {
        return pages.page("presentation.html", request, session, auth, Map.of());
    }

    @GetMapping("/dashboard") @ResponseBody
    public String dashboard(HttpServletRequest request, HttpSession session, Authentication auth) {
        long userId = currentUserId(auth);
        Map<String,Object> stats = dashboardStats(userId);
        @SuppressWarnings("unchecked")
        Map<String,Object> profile = (Map<String,Object>) stats.get("profile");
        Map<String,Object> user = new LinkedHashMap<>();
        user.put("user_id", userId); user.put("username", Objects.toString(profile == null ? null : profile.get("username"), "Student"));
        user.put("role", Objects.toString(profile == null ? null : profile.get("role"), "student")); user.put("profile", profile);
        user.put("top_skills", stats.get("skills_list") instanceof List<?> list ? list.stream().limit(5).toList() : List.of());
        user.put("top_recommendations", stats.get("top_recommendations")); user.put("gap_analysis", stats.get("gap_analysis"));
        Map<String,Object> next = nextAction(stats);
        Map<String,Object> model = new HashMap<>(); model.put("stats",stats); model.put("user",user); model.put("next_step",next);
        model.put("activities",sql.list("SELECT * FROM activity_logs WHERE user_id=? ORDER BY created_at DESC,id DESC LIMIT 5",userId));
        return pages.page("dashboard.html",request,session,auth,model);
    }

    private Map<String,Object> dashboardStats(long uid) {
        List<Map<String,Object>> skills=profiles.skills(uid), education=profiles.education(uid), experience=profiles.experience(uid), projects=profiles.projects(uid);
        Map<String,Object> completion=profiles.completion(uid), resume=profiles.latestResume(uid);
        Map<String,Object> recResult=matching.evaluate(uid,5,false,false);
        @SuppressWarnings("unchecked") List<Map<String,Object>> recs=(List<Map<String,Object>>)recResult.getOrDefault("recommendations",List.of());
        long target=recs.isEmpty()?1:asLong(recs.get(0).get("career_id"));
        Map<String,Object> gap=gaps.analyze(uid,target), roadmap=roadmaps.generate(uid,target);
        List<Map<String,Object>> nodes=(List<Map<String,Object>>)roadmap.getOrDefault("nodes",List.of());
        int completed=(int)nodes.stream().filter(n->"Completed".equals(n.get("status"))).count();
        Map<String,Object> resumeDetails=new LinkedHashMap<>(); boolean has=resume!=null;
        resumeDetails.put("has_resume",has); resumeDetails.put("filename",has?resume.get("original_filename"):"");
        long resumeSkillCount=skills.stream().filter(s->"Resume".equalsIgnoreCase(Objects.toString(s.get("source"),""))).count();
        String processingStatus=has?Objects.toString(resume.get("processing_status"),"uploaded"):"";
        String statusText=switch(processingStatus.toLowerCase(Locale.ROOT)){case "completed"->"Analysis Complete";case "failed"->"Analysis Failed";case "uploaded","processing"->"Uploaded";default->"No resume uploaded";};
        resumeDetails.put("uploaded_at",has?Objects.toString(resume.get("uploaded_at"),""):""); resumeDetails.put("text_extracted",has&&resume.get("extracted_text")!=null&&!Objects.toString(resume.get("extracted_text"),"").isBlank());
        resumeDetails.put("skills_detected",resumeSkillCount>0||!skills.isEmpty()); resumeDetails.put("skills_count",resumeSkillCount);
        resumeDetails.put("status_text",has?statusText:"No resume uploaded");
        Map<String,Object> stats=new LinkedHashMap<>(); stats.put("profile",profiles.profile(uid)); stats.put("profile_completion",completion.get("percentage"));
        stats.put("completion_details",completion); stats.put("skills_count",skills.size()); stats.put("skills_list",skills);
        stats.put("education_count",education.size()); stats.put("experience_count",experience.size()); stats.put("projects_count",projects.size());
        stats.put("resume_status",has?statusText:"Not Uploaded"); stats.put("resume_details",resumeDetails); stats.put("has_resume",has);
        stats.put("top_recommendations",recs); stats.put("top_match_score",recs.isEmpty()?0:recs.get(0).get("match_score"));
        stats.put("gap_analysis",gap); stats.put("skill_coverage",gap.getOrDefault("skill_coverage",0)); stats.put("gap_percentage",gap.getOrDefault("gap_percentage",100));
        stats.put("missing_skills_count",gap.getOrDefault("missing_count",0)); stats.put("roadmap",roadmap); stats.put("roadmap_nodes",nodes);
        stats.put("roadmap_completed_count",completed); stats.put("roadmap_total_count",nodes.size()); stats.put("roadmap_completion",roadmap.getOrDefault("completion_percentage",0));
        stats.put("target_career_id",target); stats.put("target_career_name",gap.getOrDefault("career_name",recs.isEmpty()?"Software Developer":recs.get(0).get("career_name")));
        stats.put("semantic_available",sbert.isAvailable());stats.put("semantic_status",sbert.getStatus());
        return stats;
    }
    private Map<String,Object> nextAction(Map<String,Object> stats) {
        if(asLong(stats.get("profile_completion"))<80)return Map.of("action","Complete Profile","button_text","Update Profile Details","url","/profile","badge","Step 1: Setup","reason","Complete education and career goals to improve recommendation accuracy.");
        if(!Boolean.TRUE.equals(stats.get("has_resume")))return Map.of("action","Upload Resume","button_text","Upload Resume (PDF/DOCX)","url","/resume","badge","Step 2: Resume Intelligence","reason","Upload your resume to extract skills automatically.");
        if(((List<?>)stats.get("top_recommendations")).isEmpty())return Map.of("action","Analyze Career Matches","button_text","Run AI Career Matching","url","/recommendations","badge","Step 3: AI Matching","reason","Evaluate your profile against career requirements.");
        if(asLong(stats.get("roadmap_completion"))<100)return Map.of("action","Continue Learning Roadmap","button_text","View Interactive Roadmap","url","/roadmap/"+stats.get("target_career_id"),"badge","Step 4: Learning Path","reason","Complete skill milestones to improve your career coverage.");
        return Map.of("action","Review Career Progress","button_text","View Skill Analytics","url","/analytics","badge","Career Ready","reason","Track your skill distribution and market alignment metrics.");
    }
    private long currentUserId(Authentication auth) {
        if(auth==null) throw new IllegalStateException("Authentication required");
        Map<String,Object> row=sql.one("SELECT id FROM users WHERE LOWER(email)=LOWER(?)",auth.getName());
        return row==null?0:asLong(row.get("id"));
    }
    private long asLong(Object value){return value instanceof Number n?n.longValue():0;}
}
