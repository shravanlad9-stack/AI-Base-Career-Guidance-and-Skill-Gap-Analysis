package com.career.controller;

import com.career.matching.RoadmapService;
import com.career.matching.SkillGapService;
import com.career.repository.SqlAccess;
import com.career.util.PageSupport;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.*;

import java.util.*;

@Controller
public class SkillGapRoadmapController {
    private final SkillGapService gaps;private final RoadmapService roadmaps;private final SqlAccess sql;private final PageSupport pages;private final ObjectMapper json;
    public SkillGapRoadmapController(SkillGapService gaps,RoadmapService roadmaps,SqlAccess sql,PageSupport pages,ObjectMapper json){this.gaps=gaps;this.roadmaps=roadmaps;this.sql=sql;this.pages=pages;this.json=json;}

    @GetMapping({"/skill-gap","/skill-gap/"}) @ResponseBody public String gapDefault(@RequestParam(required=false) Long career_id,HttpServletRequest req,HttpSession session,Authentication auth){long uid=uid(auth);List<Map<String,Object>> careers=sql.list("SELECT id,career_name,category FROM careers WHERE is_active=1 ORDER BY career_name");long id=career_id!=null?career_id:careers.isEmpty()?0:num(careers.get(0).get("id"));return gapPage(id,careers,req,session,auth,uid);}
    @GetMapping({"/skill-gap/analyze/{id}","/skill-gap/{id}"}) @ResponseBody public String gapPageRoute(@PathVariable long id,HttpServletRequest req,HttpSession session,Authentication auth){return gapPage(id,sql.list("SELECT id,career_name,category FROM careers WHERE is_active=1 ORDER BY career_name"),req,session,auth,uid(auth));}
    @GetMapping("/skill-gap/api/{id}") @ResponseBody public Object gapApi(@PathVariable long id,Authentication auth){return gaps.analyze(uid(auth),id);}
    @PostMapping("/skill-gap/{id}/analyze") public String forceGap(@PathVariable long id,Authentication auth,HttpSession session){gaps.analyze(uid(auth),id);pages.flash(session,"success","Skill gap analysis refreshed.");return "redirect:/skill-gap/"+id;}
    @GetMapping("/skill-gap/history") @ResponseBody public String gapHistory(HttpServletRequest req,HttpSession session,Authentication auth){return pages.page("skill_gap_history.html",req,session,auth,Map.of("history",sql.list("SELECT a.*,c.career_name FROM skill_gap_analysis a JOIN careers c ON c.id=a.career_id WHERE a.user_id=? ORDER BY a.analyzed_at DESC",uid(auth))));}

    @GetMapping({"/roadmap","/roadmap/"}) @ResponseBody public String roadmapDefault(@RequestParam(required=false) Long career_id,HttpServletRequest req,HttpSession session,Authentication auth){long uid=uid(auth);List<Map<String,Object>> rows=sql.list("SELECT id,career_id FROM roadmaps WHERE user_id=? ORDER BY updated_at DESC LIMIT 1",uid);long id=career_id!=null?career_id:rows.isEmpty()?firstCareer():num(rows.get(0).get("career_id"));return roadmapPage(id,req,session,auth,uid);}
    @GetMapping({"/career/{id}/learning-roadmap","/roadmap/{id}"}) @ResponseBody public String roadmapPageRoute(@PathVariable long id,HttpServletRequest req,HttpSession session,Authentication auth){return roadmapPage(id,req,session,auth,uid(auth));}
    @GetMapping("/api/career/{id}/learning-roadmap") @ResponseBody public Object roadmapApi(@PathVariable long id,Authentication auth){return roadmaps.generate(uid(auth),id);}
    @PostMapping({"/roadmap/{id}/generate","/roadmap/generate/{id}"}) public String regenerate(@PathVariable long id,Authentication auth,HttpSession session){roadmaps.generate(uid(auth),id);pages.flash(session,"success","Your personalized learning roadmap was refreshed.");return "redirect:/roadmap/"+id;}
    @RequestMapping(value={"/roadmap/node/{id}/status","/learning-roadmap/{id}/progress"},method={RequestMethod.POST,RequestMethod.PUT}) @ResponseBody public Object updateNode(@PathVariable long id,HttpServletRequest request,Authentication auth){String value=request.getParameter("status");if(value==null&&request.getContentType()!=null&&request.getContentType().toLowerCase(Locale.ROOT).contains("application/json")){try{Map<String,Object> body=json.readValue(request.getInputStream(),new TypeReference<>(){});value=Objects.toString(body.get("status"),"");}catch(Exception ignored){value="";}}if(value==null)value="";boolean ok=roadmaps.updateNodeStatus(uid(auth),id,value);return Map.of("success",ok,"status",value);}
    @GetMapping("/roadmap/history") @ResponseBody public String roadmapHistory(HttpServletRequest req,HttpSession session,Authentication auth){return pages.page("roadmap_history.html",req,session,auth,Map.of("history",roadmaps.history(uid(auth))));}

    private String gapPage(long id,List<Map<String,Object>> careers,HttpServletRequest req,HttpSession session,Authentication auth,long uid){Map<String,Object> model=new HashMap<>();model.put("careers",careers);model.put("current_career_id",id);model.put("analysis",id>0?gaps.analyze(uid,id):Map.of());model.put("has_skills",sql.count("SELECT COUNT(*) FROM user_skills WHERE user_id=?",uid)>0);return pages.page("skill_gap.html",req,session,auth,model);}
    private String roadmapPage(long id,HttpServletRequest req,HttpSession session,Authentication auth,long uid){Map<String,Object> roadmap=roadmaps.generate(uid,id);return pages.page("roadmap.html",req,session,auth,Map.of("roadmap",roadmap,"phases",roadmap.getOrDefault("phases",List.of()),"nodes",roadmap.getOrDefault("nodes",List.of()),"current_career_id",id,"careers",sql.list("SELECT id,career_name,category FROM careers WHERE is_active=1 ORDER BY career_name")));}
    private long firstCareer(){Map<String,Object> row=sql.one("SELECT id FROM careers WHERE is_active=1 ORDER BY id LIMIT 1");return row==null?0:num(row.get("id"));}
    private long uid(Authentication a){Map<String,Object> row=sql.one("SELECT id FROM users WHERE LOWER(email)=LOWER(?)",a.getName());if(row==null)throw new IllegalStateException("Account not found");return num(row.get("id"));}
    private long num(Object value){return value instanceof Number n?n.longValue():0;}
}
