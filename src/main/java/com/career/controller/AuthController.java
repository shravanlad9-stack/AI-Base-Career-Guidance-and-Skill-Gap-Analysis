package com.career.controller;

import com.career.repository.SqlAccess;
import com.career.util.PageSupport;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.security.core.Authentication;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Controller;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.util.*;

@Controller
public class AuthController {
    private final PageSupport pages; private final SqlAccess sql; private final PasswordEncoder passwords;
    public AuthController(PageSupport pages, SqlAccess sql, PasswordEncoder passwords){this.pages=pages;this.sql=sql;this.passwords=passwords;}

    @GetMapping("/login") @ResponseBody
    public String login(HttpServletRequest request,HttpSession session,Authentication auth,@RequestParam(required=false) String error,
                        @RequestParam(required=false) String logout,@RequestParam(required=false) String next){
        if(auth!=null&&auth.isAuthenticated()&&!"anonymousUser".equals(auth.getPrincipal())) return "<script>location.href='/dashboard'</script>";
        Map<String,Object> model=new HashMap<>(); model.put("email",request.getParameter("email"));
        if(error!=null) pages.flash(session,"error","Invalid email or password."); if(logout!=null) pages.flash(session,"success","You have been signed out.");
        return pages.page("login.html",request,session,auth,model);
    }

    @GetMapping("/register") @ResponseBody
    public String registerPage(HttpServletRequest request,HttpSession session,Authentication auth){return pages.page("register.html",request,session,auth,Map.of());}

    @PostMapping("/register")
    @Transactional
    public String register(@RequestParam Map<String,String> form,HttpSession session){
        String fullName=trim(form.get("full_name")), email=trim(form.get("email")), password=form.getOrDefault("password","");
        if(fullName.isBlank()||fullName.length()>100||email.isBlank()||email.length()>100||!email.matches("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$")||password.length()<8||password.length()>72||!password.equals(form.get("confirm_password"))){
            pages.flash(session,"error","Enter a valid name and email, use a password between 8 and 72 characters, and confirm it."); return "redirect:/register";
        }
        if(sql.one("SELECT id FROM users WHERE LOWER(email)=LOWER(?)",email)!=null){pages.flash(session,"error","An account with that email already exists.");return "redirect:/register";}
        String username=fullName.toLowerCase(Locale.ROOT).replaceAll("[^a-z0-9]+",".").replaceAll("^\\.|\\.$","");
        if(username.isBlank()) username="candidate";
        if(sql.one("SELECT id FROM users WHERE username=?",username)!=null) username=username+"."+UUID.randomUUID().toString().substring(0,6);
        long id=sql.insert("INSERT INTO users (username,email,password_hash,role,is_active) VALUES (?,?,?,'student',1)",username,email,passwords.encode(password));
        if(id>0) sql.update("INSERT INTO profiles (user_id,full_name,phone) VALUES (?,?,?)",id,fullName,emptyNull(form.get("phone")));
        pages.flash(session,"success","Account created. Sign in to continue."); return "redirect:/login";
    }
    private String trim(String s){return s==null?"":s.trim();} private String emptyNull(String s){return s==null||s.isBlank()?null:s.trim();}
}
