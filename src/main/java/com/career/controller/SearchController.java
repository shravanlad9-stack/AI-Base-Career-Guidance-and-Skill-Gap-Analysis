package com.career.controller;

import com.career.matching.CareerMatchingService;
import com.career.repository.SqlAccess;
import com.career.util.PageSupport;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.*;
import java.util.*;

@Controller
public class SearchController {
    private final CareerMatchingService matching;private final SqlAccess sql;private final PageSupport pages;
    public SearchController(CareerMatchingService matching,SqlAccess sql,PageSupport pages){this.matching=matching;this.sql=sql;this.pages=pages;}
    @GetMapping("/search") @ResponseBody public String search(@RequestParam(defaultValue="") String q,HttpServletRequest req,HttpSession session,Authentication auth){
        String query=q.trim();List<Map<String,Object>> careers=query.isBlank()?List.of():matching.listCareers(query,null,null);
        List<Map<String,Object>> skills=query.isBlank()?List.of():sql.list("SELECT id,name,category FROM skills WHERE is_active=1 AND (LOWER(name) LIKE ? OR LOWER(category) LIKE ?) ORDER BY name", "%"+query.toLowerCase(Locale.ROOT)+"%", "%"+query.toLowerCase(Locale.ROOT)+"%");
        return pages.page("search_results.html",req,session,auth,Map.of("query",query,"careers",careers,"skills",skills));
    }
}
