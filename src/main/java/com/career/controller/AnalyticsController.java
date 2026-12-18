package com.career.controller;

import com.career.matching.CareerMatchingService;
import com.career.repository.SqlAccess;
import com.career.util.PageSupport;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import org.springframework.stereotype.Controller;
import java.util.*;

@Controller
public class AnalyticsController {
    private final SqlAccess sql;private final CareerMatchingService matching;private final PageSupport pages;
    public AnalyticsController(SqlAccess sql,CareerMatchingService matching,PageSupport pages){this.sql=sql;this.matching=matching;this.pages=pages;}
    @GetMapping("/analytics") @ResponseBody public String page(HttpServletRequest req,HttpSession session,Authentication auth){long uid=uid(auth);return pages.page("analytics.html",req,session,auth,Map.of("skills_dist",skillDistribution(uid),"matches",matchData(uid),"gap_summary",gapSummary(uid),"learning",learning(uid)));}
    @GetMapping("/api/analytics/skills") @ResponseBody public Object skills(Authentication auth){return Map.of("success",true,"data",skillDistribution(uid(auth)));}
    @GetMapping("/api/analytics/career-matches") @ResponseBody public Object matches(Authentication auth){return Map.of("success",true,"data",matchData(uid(auth)));}
    @GetMapping("/api/analytics/skill-gap") @ResponseBody public Object gap(Authentication auth){return Map.of("success",true,"data",gapSummary(uid(auth)));}
    @GetMapping("/api/analytics/learning-progress") @ResponseBody public Object progress(Authentication auth){return Map.of("success",true,"data",learning(uid(auth)));}
    @GetMapping("/api/admin/analytics") @ResponseBody public Object admin(){return Map.of("success",true,"stats",adminStats(),"popular_careers",sql.list("SELECT c.career_name,COUNT(*) AS count FROM recommendations r JOIN careers c ON c.id=r.career_id GROUP BY c.id ORDER BY count DESC LIMIT 5"),"popular_skills",sql.list("SELECT s.name,COUNT(*) AS count FROM user_skills u JOIN skills s ON s.id=u.skill_id GROUP BY s.id ORDER BY count DESC LIMIT 10"),"common_gaps",sql.list("SELECT s.name AS skill_name,COUNT(*) AS count FROM skill_gaps g JOIN skills s ON s.id=g.skill_id GROUP BY s.id ORDER BY count DESC LIMIT 10"));}
    private Map<String,Object> skillDistribution(long uid){List<Map<String,Object>> rows=sql.list("SELECT s.category,COUNT(*) AS count FROM user_skills us JOIN skills s ON s.id=us.skill_id WHERE us.user_id=? GROUP BY s.category ORDER BY count DESC,s.category",uid);return Map.of("labels",rows.stream().map(r->Objects.toString(r.get("category"),"Other")).toList(),"counts",rows.stream().map(r->r.get("count")).toList(),"total",sql.count("SELECT COUNT(*) FROM user_skills WHERE user_id=?",uid));}
    private Map<String,Object> matchData(long uid){List<Map<String,Object>> rows=sql.list("SELECT c.career_name,r.match_score FROM recommendations r JOIN careers c ON c.id=r.career_id WHERE r.user_id=? ORDER BY r.recommendation_rank LIMIT 10",uid);if(rows.isEmpty()){Map<String,Object> r=matching.evaluate(uid,5,false);@SuppressWarnings("unchecked") List<Map<String,Object>> recs=(List<Map<String,Object>>)r.getOrDefault("recommendations",List.of());rows=recs.stream().map(x->Map.<String,Object>of("career_name",x.get("career_name"),"match_score",x.get("match_score"))).toList();}return Map.of("labels",rows.stream().map(r->Objects.toString(r.get("career_name"),"")).toList(),"scores",rows.stream().map(r->r.get("match_score")).toList());}
    private Map<String,Object> gapSummary(long uid){Map<String,Object> row=sql.one("SELECT a.*,c.career_name FROM skill_gap_analysis a JOIN careers c ON c.id=a.career_id WHERE a.user_id=? ORDER BY analyzed_at DESC LIMIT 1",uid);if(row==null)return Map.of("career_name","No analysis yet","matched_count",0,"partial_count",0,"missing_count",0,"skill_coverage",0);return row;}
    private Map<String,Object> learning(long uid){Map<String,Object> row=sql.one("SELECT COALESCE(SUM(completed_skills),0) completed,COALESCE(SUM(total_skills-completed_skills),0) remaining FROM roadmaps WHERE user_id=?",uid);long completed=num(row==null?null:row.get("completed")),remaining=num(row==null?null:row.get("remaining"));long inProgress=sql.count("SELECT COUNT(*) FROM roadmap_nodes n JOIN roadmaps r ON r.id=n.roadmap_id WHERE r.user_id=? AND n.status='In Progress'",uid);long notStarted=Math.max(0,remaining-inProgress);return Map.of("completed",completed,"in_progress",inProgress,"not_started",notStarted);}
    private Map<String,Object> adminStats(){return Map.of("total_users",sql.count("SELECT COUNT(*) FROM users"),"active_users",sql.count("SELECT COUNT(*) FROM users WHERE is_active=1"),"total_careers",sql.count("SELECT COUNT(*) FROM careers WHERE is_active=1"),"total_skills",sql.count("SELECT COUNT(*) FROM skills WHERE is_active=1"),"total_resumes",sql.count("SELECT COUNT(*) FROM resumes"),"total_recommendations",sql.count("SELECT COUNT(*) FROM recommendations"));}
    private long uid(Authentication a){Map<String,Object> r=sql.one("SELECT id FROM users WHERE LOWER(email)=LOWER(?)",a.getName());return r==null?0:num(r.get("id"));}private long num(Object x){return x instanceof Number n?n.longValue():0;}
}
