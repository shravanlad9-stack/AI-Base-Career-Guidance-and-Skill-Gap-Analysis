package com.career.controller;

import com.career.repository.SqlAccess;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import java.util.*;

@RestController
@RequestMapping("/notifications")
public class NotificationController {
    private final SqlAccess sql;public NotificationController(SqlAccess sql){this.sql=sql;}
    @GetMapping("/api") public Object unread(Authentication auth){long uid=uid(auth);List<Map<String,Object>> rows=sql.list("SELECT * FROM notifications WHERE user_id=? AND is_read=0 ORDER BY created_at DESC,id DESC",uid);return Map.of("success",true,"count",rows.size(),"notifications",rows);}
    @PostMapping("/{id}/read") public Object read(@PathVariable long id,Authentication auth){sql.update("UPDATE notifications SET is_read=1,read_at=CURRENT_TIMESTAMP WHERE id=? AND user_id=?",id,uid(auth));return Map.of("success",true);}
    @PostMapping("/read-all") public Object readAll(Authentication auth){sql.update("UPDATE notifications SET is_read=1,read_at=CURRENT_TIMESTAMP WHERE user_id=? AND is_read=0",uid(auth));return Map.of("success",true);}
    private long uid(Authentication a){Map<String,Object> row=sql.one("SELECT id FROM users WHERE LOWER(email)=LOWER(?)",a.getName());return row==null?0:((Number)row.get("id")).longValue();}
}
