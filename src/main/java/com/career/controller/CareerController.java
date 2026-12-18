package com.career.controller;

import com.career.matching.CareerMatchingService;
import com.career.matching.SkillGapService;
import com.career.repository.SqlAccess;
import com.career.util.PageSupport;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

import java.util.*;

@Controller
public class CareerController {
    private final CareerMatchingService matching; private final SkillGapService gaps; private final SqlAccess sql; private final PageSupport pages;
    public CareerController(CareerMatchingService matching,SkillGapService gaps,SqlAccess sql,PageSupport pages){this.matching=matching;this.gaps=gaps;this.sql=sql;this.pages=pages;}

    @GetMapping("/careers") @ResponseBody
    public String careers(HttpServletRequest req,HttpSession session,Authentication auth,@RequestParam(required=false) String q,
                          @RequestParam(required=false) String category,@RequestParam(required=false) String demand,@RequestParam(required=false) String growth){
        List<Map<String,Object>> rows=matching.listCareers(q,category,demand,growth,null);
        List<String> categories=sql.list("SELECT DISTINCT category FROM careers WHERE is_active=1 AND category IS NOT NULL ORDER BY category").stream().map(r->Objects.toString(r.get("category"),"")).toList();
        return pages.page("careers.html",req,session,auth,Map.of("careers",rows,"categories",categories,"search",q==null?"":q,"selected_category",category==null?"":category,"selected_demand",demand==null?"":demand,"selected_growth",growth==null?"":growth));
    }

    @GetMapping("/career/{id}") @ResponseBody
    public String career(@PathVariable long id,HttpServletRequest req,HttpSession session,Authentication auth){
        Map<String,Object> career=matching.getCareer(id); if(career==null)throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        Map<String,Object> model=new HashMap<>();model.put("career",career);
        if(auth!=null&&auth.isAuthenticated()&&sql.one("SELECT id FROM users WHERE LOWER(email)=LOWER(?)",auth.getName())!=null){
            long uid=asLong(sql.one("SELECT id FROM users WHERE LOWER(email)=LOWER(?)",auth.getName()).get("id"));
            model.put("match",matching.scoreSkills(userSkillNames(uid),career));
        }
        return pages.page("career_detail.html",req,session,auth,model);
    }

    @GetMapping({"/api/careers","/api/careers/{id}","/api/career/{id}","/api/careers/{id}/skills"}) @ResponseBody
    public Object careerApi(@PathVariable(required=false) Long id,HttpServletRequest req){
        if(req.getRequestURI().endsWith("/skills")&&id!=null){Map<String,Object> c=matching.getCareer(id);if(c==null)throw new ResponseStatusException(HttpStatus.NOT_FOUND);String type=req.getParameter("type");List<Map<String,Object>> skills=matching.careerSkills(id).stream().filter(s->type==null||type.isBlank()||("Required".equalsIgnoreCase(type)?asLong(s.get("is_required"))==1:asLong(s.get("is_required"))==0)).toList();return Map.of("success",true,"career_id",id,"career_name",c.get("career_name"),"count",skills.size(),"skills",skills);}
        if(id!=null){Map<String,Object> c=matching.getCareer(id);if(c==null)throw new ResponseStatusException(HttpStatus.NOT_FOUND);List<?> required=(List<?>)c.get("required_skills"),preferred=(List<?>)c.get("preferred_skills");return Map.of("success",true,"career",c,"required_skills",required,"preferred_skills",preferred,"all_skills",c.get("skills"),"summary",Map.of("required_skills_count",required.size(),"preferred_skills_count",preferred.size(),"total_skills_count",((List<?>)c.get("skills")).size()));}
        List<Map<String,Object>> careers=matching.listCareers(req.getParameter("q")==null?req.getParameter("search"):req.getParameter("q"),req.getParameter("category"),req.getParameter("demand"),req.getParameter("growth"),req.getParameter("skill"));return Map.of("success",true,"count",careers.size(),"careers",careers);
    }

    @GetMapping({"/recommendations","/career/recommendations"}) @ResponseBody
    public String recommendations(HttpServletRequest req,HttpSession session,Authentication auth){
        long uid=currentId(auth);Map<String,Object> result=matching.evaluate(uid,20,false);
        Map<String,Object> model=new HashMap<>(result);model.put("recommendations",result.getOrDefault("recommendations",List.of()));
        model.put("skills_count",result.getOrDefault("skills_count",0));model.put("model_name",result.getOrDefault("model_name","Rule based matcher"));model.put("model_version",result.getOrDefault("model_version","career-matcher-v1.0"));
        model.put("is_stale",false);model.put("semantic_available",result.getOrDefault("semantic_available",false));model.put("semantic_status",result.getOrDefault("semantic_status","Unavailable"));
        return pages.page("recommendations.html",req,session,auth,model);
    }

    @PostMapping("/recommendations/recalculate") public String recalculate(Authentication auth,HttpSession session){
        Map<String,Object> result=matching.evaluate(currentId(auth),20,true);pages.flash(session,Boolean.TRUE.equals(result.get("success"))?"success":"warning",Objects.toString(result.get("message"),"Career analysis completed."));return "redirect:/recommendations";
    }

    @GetMapping("/career/recommendation-history") @ResponseBody
    public String history(HttpServletRequest req,HttpSession session,Authentication auth){long uid=currentId(auth);return pages.page("recommendation_history.html",req,session,auth,Map.of("history",sql.list("SELECT r.*,r.created_at AS date,c.career_name,c.category FROM recommendations r JOIN careers c ON c.id=r.career_id WHERE r.user_id=? ORDER BY r.created_at DESC,r.recommendation_rank",uid)));}

    @GetMapping({"/career-matches","/api/career-matches","/api/career/recommendations"}) @ResponseBody
    public Object matchApi(Authentication auth){return matching.evaluate(currentId(auth),20,false);}

    @GetMapping("/career/compare") @ResponseBody
    public String compare(@RequestParam(name="id",required=false) List<Long> ids,HttpServletRequest req,HttpSession session,Authentication auth){
        List<Map<String,Object>> all=matching.listCareers(null,null,null);
        List<Long> selected=ids==null||ids.isEmpty()?all.stream().limit(3).map(c->asLong(c.get("id"))).toList():ids.stream().filter(Objects::nonNull).distinct().limit(3).toList();
        long uid=currentId(auth);Map<String,Object> recResult=matching.evaluate(uid,20,false);
        @SuppressWarnings("unchecked") List<Map<String,Object>> recs=(List<Map<String,Object>>)recResult.getOrDefault("recommendations",List.of());
        List<Map<String,Object>> compared=new ArrayList<>();
        for(Long id:selected){Map<String,Object> career=matching.getCareer(id);if(career==null)continue;Map<String,Object> gap=gaps.analyze(uid,id);
            Map<String,Object> item=new LinkedHashMap<>();item.put("career",career);item.put("match_score",recs.stream().filter(r->asLong(r.get("career_id"))==id).map(r->r.get("match_score")).findFirst().orElse(0.0));item.put("skill_coverage",gap.getOrDefault("skill_coverage",0));item.put("matched_count",gap.getOrDefault("matched_count",0));item.put("missing_count",gap.getOrDefault("missing_count",0));item.put("matched_skills",gap.getOrDefault("matched_skills",List.of()));item.put("missing_skills",gap.getOrDefault("missing_skills",List.of()));compared.add(item);}
        Comparator<Map<String,Object>> score=Comparator.comparingDouble(i->number(i.get("match_score")));Comparator<Map<String,Object>> coverage=Comparator.comparingDouble(i->number(i.get("skill_coverage")));
        Map<String,Object> best=compared.stream().max(score).orElse(null),strong=compared.stream().max(coverage).orElse(null),largest=compared.stream().min(coverage).orElse(null);
        Map<String,Object> model=new HashMap<>();model.put("compared",compared);model.put("best_match",best);model.put("strongest_alignment",strong);model.put("largest_gap",largest);model.put("all_careers",all);model.put("selected_ids",selected);
        return pages.page("career_compare.html",req,session,auth,model);
    }

    private List<String> userSkillNames(long uid){return sql.list("SELECT s.name FROM user_skills us JOIN skills s ON s.id=us.skill_id WHERE us.user_id=?",uid).stream().map(r->Objects.toString(r.get("name"),"")).toList();}
    private long currentId(Authentication a){if(a==null)throw new IllegalStateException("Authentication required");Map<String,Object> row=sql.one("SELECT id FROM users WHERE LOWER(email)=LOWER(?)",a.getName());if(row==null)throw new IllegalStateException("Account not found");return asLong(row.get("id"));}
    private long asLong(Object n){if(n instanceof Boolean b)return b?1:0;return n instanceof Number x?x.longValue():0;}
    private double number(Object n){return n instanceof Number x?x.doubleValue():0;}
}
