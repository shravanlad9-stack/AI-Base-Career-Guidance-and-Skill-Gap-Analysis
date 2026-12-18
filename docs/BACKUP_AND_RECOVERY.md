# Backup & Disaster Recovery Guide

---

## 1. MySQL Database Backup Command
```bash
mysqldump -u root -p career_guidance_db > backup_career_guidance_db.sql
```

## 2. MySQL Database Restore Command
```bash
mysql -u root -p career_guidance_db < backup_career_guidance_db.sql
```

## 3. Dataset & Model Snapshot Backup
The offline dataset fallback files and research evaluation results can be archived via zip:
```powershell
Compress-Archive -Path dataset/, results/, paper_results/ -DestinationPath backup_research_data.zip
```
