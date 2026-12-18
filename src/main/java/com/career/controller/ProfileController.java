package com.career.controller;

import com.career.repository.SqlAccess;
import com.career.service.ProfileService;
import com.career.util.PageSupport;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.*;

import java.util.*;

@Controller
public class ProfileController {
    private final ProfileService profiles; private final SqlAccess sql; private final PageSupport pages;
    public ProfileController(ProfileService profiles,SqlAccess sql,PageSupport pages){this.profiles=profiles;this.sql=sql;this.pages=pages;}

    @GetMapping("/profile") @ResponseBody
    public String profile(HttpServletRequest req,HttpSession session,Authentication auth){
        long uid=uid(auth);Map<String,Object> model=new HashMap<>(); model.put("profile",profiles.profile(uid));model.put("skills",profiles.skills(uid));
        model.put("education",profiles.education(uid));model.put("experience",profiles.experience(uid));model.put("projects",profiles.projects(uid));
        model.put("certifications",profiles.certifications(uid));model.put("interests",profiles.interests(uid));model.put("all_skills",profiles.availableSkills());
        model.put("all_careers",sql.list("SELECT id,career_name,category FROM careers WHERE is_active=1 ORDER BY career_name"));model.put("completion",profiles.completion(uid));
        model.put("resumes",profiles.resumes(uid));return pages.page("profile.html",req,session,auth,model);
    }
    @GetMapping("/profile/api") @ResponseBody
    public Object api(Authentication auth){long uid=uid(auth);Map<String,Object> result=new LinkedHashMap<>();result.put("profile",profiles.profile(uid));result.put("skills",profiles.skills(uid));result.put("education",profiles.education(uid));result.put("experience",profiles.experience(uid));result.put("projects",profiles.projects(uid));result.put("certifications",profiles.certifications(uid));result.put("interests",profiles.interests(uid));result.put("completion",profiles.completion(uid));return result;}

    @PostMapping("/profile/update") public String update(@RequestParam Map<String,String> form,Authentication auth,HttpSession session){return action(session,"Profile updated.",()->profiles.updateProfile(uid(auth),form));}
    @PostMapping("/profile/education/add") public String addEducation(@RequestParam Map<String,String> form,Authentication auth,HttpSession session){return action(session,"Education added.",()->profiles.addEducation(uid(auth),form));}
    @PostMapping("/profile/education/delete/{id}") public String deleteEducation(@PathVariable long id,Authentication auth,HttpSession session){return delete(session,"education","id",id,uid(auth),"Education removed.");}
    @PostMapping({"/profile/skills/add","/profile/skill/add"}) public String addSkill(@RequestParam Map<String,String> form,Authentication auth,HttpSession session){
        String selected=form.get("skill_id"),custom=form.get("custom_skill_name");String value=selected==null||selected.isBlank()?custom:selected;
        if(value!=null&&value.matches("\\d+")){Map<String,Object> row=sql.one("SELECT name FROM skills WHERE id=? AND is_active=1",Long.parseLong(value));value=row==null?custom:Objects.toString(row.get("name"),custom);}
        String skill=value;return action(session,"Skill added.",()->profiles.addSkill(uid(auth),skill,form.get("skill_level"),form.get("years_experience")));
    }
    @PostMapping("/profile/skills/delete/{id}") public String deleteSkill(@PathVariable long id,Authentication auth,HttpSession session){return delete(session,"user_skills","id",id,uid(auth),"Skill removed.");}
    @PostMapping("/profile/experience/add") public String addExperience(@RequestParam Map<String,String> form,Authentication auth,HttpSession session){return action(session,"Experience added.",()->profiles.addExperience(uid(auth),form));}
    @PostMapping("/profile/experience/delete/{id}") public String deleteExperience(@PathVariable long id,Authentication auth,HttpSession session){return delete(session,"experience","id",id,uid(auth),"Experience removed.");}
    @PostMapping("/profile/projects/add") public String addProject(@RequestParam Map<String,String> form,Authentication auth,HttpSession session){return action(session,"Project added.",()->profiles.addProject(uid(auth),form));}
    @PostMapping("/profile/projects/delete/{id}") public String deleteProject(@PathVariable long id,Authentication auth,HttpSession session){return delete(session,"projects","id",id,uid(auth),"Project removed.");}
    @PostMapping("/profile/certifications/add") public String addCertification(@RequestParam Map<String,String> form,Authentication auth,HttpSession session){return action(session,"Certification added.",()->profiles.addCertification(uid(auth),form));}
    @PostMapping("/profile/certifications/delete/{id}") public String deleteCertification(@PathVariable long id,Authentication auth,HttpSession session){return delete(session,"certifications","id",id,uid(auth),"Certification removed.");}
    @PostMapping("/profile/interests/update") public String interests(@RequestParam Map<String,String> form,Authentication auth,HttpSession session){return action(session,"Career interest preference saved.",()->profiles.addInterest(uid(auth),form.get("career_name"),form.get("interest_level")));}

    private String delete(HttpSession session,String table,String column,long id,long uid,String message){if(profiles.deleteOwned(table,column,id,uid))pages.flash(session,"success",message);else pages.flash(session,"warning","The item was not found.");return "redirect:/profile";}
    private String action(HttpSession session,String message,Runnable operation){try{operation.run();pages.flash(session,"success",message);}catch(IllegalArgumentException e){pages.flash(session,"error",e.getMessage());}catch(RuntimeException e){pages.flash(session,"error","Unable to save this change. Check the submitted values.");}return "redirect:/profile";}
    private long uid(Authentication a){if(a==null)throw new IllegalStateException("Authentication required");Map<String,Object> row=sql.one("SELECT id FROM users WHERE LOWER(email)=LOWER(?)",a.getName());if(row==null)throw new IllegalStateException("Account not found");return row.get("id") instanceof Number n?n.longValue():0;}
}
