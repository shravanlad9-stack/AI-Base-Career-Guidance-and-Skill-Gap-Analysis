package com.career.controller;

import com.career.repository.SqlAccess;
import com.career.nlp.SkillNormalizer;
import com.career.service.ResumeService;
import com.career.util.PageSupport;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.core.io.InputStreamResource;
import org.springframework.http.*;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MaxUploadSizeExceededException;
import org.springframework.web.multipart.MultipartFile;

import java.nio.file.Files;
import java.util.*;

@Controller
public class ResumeController {
    private static final int MAX_EXTRACT_CHARS = 200_000;
    private static final int MAX_NORMALIZE_ITEMS = 500;
    private final ResumeService resumes;private final SqlAccess sql;private final PageSupport pages;private final SkillNormalizer normalizer;private final ObjectMapper json;
    public ResumeController(ResumeService resumes,SqlAccess sql,PageSupport pages,SkillNormalizer normalizer,ObjectMapper json){this.resumes=resumes;this.sql=sql;this.pages=pages;this.normalizer=normalizer;this.json=json;}

    @GetMapping("/resume") @ResponseBody
    public String page(HttpServletRequest req,HttpSession session,Authentication auth){return pages.page("upload_resume.html",req,session,auth,Map.of("resumes",resumes.listOwned(uid(auth))));}
    @PostMapping("/resume/upload")
    public Object upload(@RequestParam(name="resume_file",required=false) MultipartFile file,Authentication auth,HttpServletRequest req,HttpSession session){
        ResumeService.UploadResult result=resumes.upload(uid(auth),file);
        if(wantsJson(req))return result.success()?ResponseEntity.ok(Map.of("success",true,"message",result.message(),"resume",viewResult(result.resume()))):ResponseEntity.badRequest().body(Map.of("success",false,"message",result.message(),"error",result.message()));
        if(!result.success()){pages.flash(session,"error",result.message());return "redirect:/resume";}
        session.setAttribute("careerai.resume_result",viewResult(result.resume()));return "redirect:/resume/result/"+result.resume().get("id");
    }
    @PostMapping("/api/resume/upload") @ResponseBody public ResponseEntity<Map<String,Object>> uploadApi(@RequestParam(name="resume_file",required=false) MultipartFile file,Authentication auth){ResumeService.UploadResult result=resumes.upload(uid(auth),file);return result.success()?ResponseEntity.ok(Map.of("success",true,"message",result.message(),"resume",viewResult(result.resume()))):ResponseEntity.badRequest().body(Map.of("success",false,"message",result.message(),"error",result.message()));}
    @ExceptionHandler(MaxUploadSizeExceededException.class)
    public Object uploadTooLarge(MaxUploadSizeExceededException ignored,HttpServletRequest request,HttpSession session){
        String message="Resume file is too large. Maximum size is 5 MB.";
        if(wantsJson(request))return ResponseEntity.status(HttpStatus.PAYLOAD_TOO_LARGE).body(Map.of("success",false,"message",message,"error",message));
        pages.flash(session,"error",message);return "redirect:/resume";
    }
    @PostMapping("/api/extract-skills") @ResponseBody public Object extract(HttpServletRequest request,Authentication auth){
        Map<String,Object> body=body(request);String text=Objects.toString(body.getOrDefault("text",request.getParameter("text")),"");Object resumeId=body.getOrDefault("resume_id",request.getParameter("resume_id"));
        Map<String,Object> resume=null;if(resumeId!=null)try{resume=resumes.getOwned(uid(auth),Long.parseLong(resumeId.toString()));}catch(NumberFormatException ignored){}
        if((text==null||text.isBlank())&&resume!=null)text=Objects.toString(resume.get("extracted_text"),"");
        if(text==null||text.isBlank()){resume=sql.one("SELECT extracted_text FROM resumes WHERE user_id=? ORDER BY uploaded_at DESC,id DESC LIMIT 1",uid(auth));text=resume==null?"":Objects.toString(resume.get("extracted_text"),"");}
        if(text.isBlank())return ResponseEntity.badRequest().body(Map.of("success",false,"error","No resume text available for skill extraction."));
        if(text.length()>MAX_EXTRACT_CHARS)return ResponseEntity.badRequest().body(Map.of("success",false,"error","Resume text exceeds maximum allowed length."));
        List<Map<String,Object>> skills=resumes.extractTextSkills(text);Map<String,List<Map<String,Object>>> categories=new TreeMap<>();for(Map<String,Object> skill:skills)categories.computeIfAbsent(Objects.toString(skill.get("category"),"Technical"),k->new ArrayList<>()).add(skill);
        return Map.of("success",true,"skill_count",skills.size(),"skills",skills,"categories",categories);
    }
    @PostMapping("/api/normalize-skills") @ResponseBody public Object normalize(HttpServletRequest request){
        Object value=body(request).getOrDefault("skills",request.getParameterValues("skills"));List<?> raw=value instanceof List<?> list?list:value instanceof String[] array?Arrays.asList(array):List.of();if(raw.isEmpty())return ResponseEntity.badRequest().body(Map.of("success",false,"error","Please provide a skills array of strings."));
        if(raw.size()>MAX_NORMALIZE_ITEMS)return ResponseEntity.badRequest().body(Map.of("success",false,"error","Too many skill items supplied in a single request."));
        List<String> names=raw.stream().map(Objects::toString).toList();List<Map<String,Object>> items=new ArrayList<>();for(String name:names)items.add(Map.of("skill_name",name,"category","Technical"));
        List<Map<String,Object>> normalized=normalizer.normalizeExtractedSkills(items);List<String> canonical=normalized.stream().map(s->Objects.toString(s.get("canonical_name"),"")).toList();return Map.of("success",true,"raw_count",names.size(),"canonical_count",canonical.size(),"canonical_skills",canonical,"normalized_items",normalized);
    }
    @GetMapping("/api/resume/{id}") @ResponseBody public Object get(@PathVariable long id,Authentication auth){Map<String,Object> row=resumes.getOwned(uid(auth),id);if(row==null)return ResponseEntity.status(HttpStatus.NOT_FOUND).body(Map.of("success",false,"message","Resume not found."));row.put("skills",resumes.extractTextSkills(Objects.toString(row.get("extracted_text"),"")));return Map.of("success",true,"resume",row);}
    @GetMapping("/resume/result/{id}") @ResponseBody public String result(@PathVariable long id,HttpServletRequest req,HttpSession session,Authentication auth){
        long uid=uid(auth);Map<String,Object> raw=resumes.getOwned(uid,id);if(raw==null)return "<script>location.href='/resume'</script>";
        @SuppressWarnings("unchecked") Map<String,Object> cached=(Map<String,Object>)session.getAttribute("careerai.resume_result");
        Map<String,Object> result=cached!=null&&Objects.equals(Objects.toString(cached.get("id")),Objects.toString(id))?cached:viewResult(raw);
        if(result.get("extracted_skills") instanceof List<?> skills&&skills.isEmpty()&&raw.get("extracted_text")!=null){
            result=viewResult(raw);result.put("skills",resumes.extractTextSkills(Objects.toString(raw.get("extracted_text"),"")));result=viewResult(result);
        }
        Map<String,Object> model=new HashMap<>();model.put("result",result);
        session.removeAttribute("careerai.resume_result");return pages.page("resume_result.html",req,session,auth,model);
    }
    @PostMapping("/resume/confirm-skills") public String confirm(@RequestParam(name="confirmed_skills",required=false) List<String> names,Authentication auth,HttpSession session){try{resumes.synchronizeConfirmedSkills(uid(auth),names);pages.flash(session,"success","Your confirmed skills were saved to your profile.");}catch(RuntimeException e){pages.flash(session,"error","Unable to save confirmed skills.");}return "redirect:/profile";}
    @GetMapping("/resume/preview/{id}") public ResponseEntity<?> preview(@PathVariable long id,Authentication auth){Map<String,Object> row=resumes.getOwned(uid(auth),id);if(row==null)return ResponseEntity.notFound().build();return fileResponse(row);}
    @GetMapping("/admin/resumes/{id}/view") @ResponseBody public String adminPreview(@PathVariable long id,HttpServletRequest request,HttpSession session,Authentication auth){Map<String,Object> row=resumes.getAny(id);if(row==null)return "<script>location.href='/admin/resumes'</script>";Map<String,Object> user=sql.one("SELECT id,username,email,role,is_active FROM users WHERE id=?",row.get("user_id"));Map<String,Object> profile=sql.one("SELECT * FROM profiles WHERE user_id=?",row.get("user_id"));if(profile==null)profile=Map.of();List<Map<String,Object>> skills=sql.list("SELECT us.*,s.name AS skill_name,s.category AS skill_category FROM user_skills us JOIN skills s ON s.id=us.skill_id WHERE us.user_id=? AND us.source='Resume' ORDER BY s.name",row.get("user_id"));return pages.page("admin/resume_view.html",request,session,auth,Map.of("resume",row,"user",user==null?Map.of():user,"profile",profile,"skills",skills));}
    @PostMapping("/resume/delete/{id}") public String delete(@PathVariable long id,Authentication auth,HttpSession session){pages.flash(session,resumes.delete(uid(auth),id)?"success":"warning", "Resume deleted or was not found.");return "redirect:/resume";}
    @PostMapping("/resume/reprocess/{id}") public String reprocess(@PathVariable long id,Authentication auth,HttpSession session){ResumeService.UploadResult r=resumes.reprocess(uid(auth),id);if(r.success()){session.setAttribute("careerai.resume_result",viewResult(r.resume()));return "redirect:/resume/result/"+id;}pages.flash(session,"error",r.message());return "redirect:/resume";}

    private ResponseEntity<?> fileResponse(Map<String,Object> row){try{var path=resumes.filePath(Objects.toString(row.get("stored_filename"),""));if(!Files.isRegularFile(path))return ResponseEntity.notFound().build();String ext=Objects.toString(row.get("file_type"),"");MediaType type="pdf".equalsIgnoreCase(ext)?MediaType.APPLICATION_PDF:MediaType.parseMediaType("application/vnd.openxmlformats-officedocument.wordprocessingml.document");return ResponseEntity.ok().contentType(type).header("X-Content-Type-Options","nosniff").header("Content-Security-Policy","sandbox").header(HttpHeaders.CONTENT_DISPOSITION,"inline; filename=\""+Objects.toString(row.get("original_filename"),"resume").replace("\"","")+"\"").body(new InputStreamResource(Files.newInputStream(path)));}catch(Exception e){return ResponseEntity.status(HttpStatus.NOT_FOUND).build();}}
    @SuppressWarnings("unchecked") private Map<String,Object> viewResult(Map<String,Object> source){Map<String,Object> m=new LinkedHashMap<>(source);Object skillsObj=source.getOrDefault("skills",List.of());List<Map<String,Object>> skills=skillsObj instanceof List<?> l?(List<Map<String,Object>>)l:List.of();Map<String,List<Map<String,Object>>> categories=new TreeMap<>();for(Map<String,Object> s:skills)categories.computeIfAbsent(Objects.toString(s.get("category"),"Technical"),x->new ArrayList<>()).add(s);m.put("extracted_skills",skills);m.put("categories_dict",categories);m.put("skill_count",skills.size());m.putIfAbsent("filename",m.get("original_filename"));m.putIfAbsent("file_size",0);m.putIfAbsent("file_type","");m.putIfAbsent("extracted_text","");String text=Objects.toString(m.get("extracted_text"),"");m.putIfAbsent("word_count",text.isBlank()?0:text.trim().split("\\s+").length);m.putIfAbsent("character_count",text.length());return m;}
    private boolean wantsJson(HttpServletRequest r){return "application/json".equalsIgnoreCase(r.getContentType())||r.getHeader("Accept")!=null&&r.getHeader("Accept").contains("application/json");}
    private Map<String,Object> body(HttpServletRequest request){if(request.getContentType()==null||!request.getContentType().toLowerCase(Locale.ROOT).contains("application/json"))return Map.of();try{return json.readValue(request.getInputStream(),new TypeReference<>(){});}catch(Exception e){return Map.of();}}
    private long uid(Authentication a){Map<String,Object> row=sql.one("SELECT id FROM users WHERE LOWER(email)=LOWER(?)",a.getName());if(row==null)throw new IllegalStateException("Account not found");return ((Number)row.get("id")).longValue();}
}
