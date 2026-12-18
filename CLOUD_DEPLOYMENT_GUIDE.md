# Cloud Deployment & Live Hosting Guide

**Project:** AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
**Deployment Files:** [Dockerfile](file:///d:/Recharch%20Project/Dockerfile), [docker-compose.yml](file:///d:/Recharch%20Project/docker-compose.yml), [deploy/docker-compose.cloud.yml](file:///d:/Recharch%20Project/deploy/docker-compose.cloud.yml), [deploy/nginx/careerai.conf](file:///d:/Recharch%20Project/deploy/nginx/careerai.conf), [scripts/cloud_deploy.sh](file:///d:/Recharch%20Project/scripts/cloud_deploy.sh), [scripts/cloud_backup.sh](file:///d:/Recharch%20Project/scripts/cloud_backup.sh)

> [!IMPORTANT]
> **Live Hosting & Verification Status:**
> - **No cloud VM or paid cloud resource was provisioned**, no domain/TLS certificate is live yet, and **no public URL exists yet** (cloud deployment requires your cloud account, domain, and explicit authorization).
> - **Java Version Alignment:** Root [pom.xml](file:///d:/Recharch%20Project/pom.xml) currently targets **Java 25** (`<java.version>25</java.version>`), so `Dockerfile` uses `maven:3.9-eclipse-temurin-25` and `eclipse-temurin:25-jre`. (If you downgrade `pom.xml` to Java 21, update both images in `Dockerfile` to `21`.)

---

## 1. Cloud Platform Assessment & Selection

| Platform | Recommended Instance | Pros | Considerations & Estimated Cost (Reference Only) |
|---|---|---|---|
| **AWS EC2 (Recommended for Cloud Portfolio/MCA Demo)** | `t3.medium` (2 vCPU, 4 GB RAM, 30 GB gp3 EBS, Ubuntu 24.04) | Industry standard, easy security groups, optional RDS MySQL upgrade path, EBS snapshots | ~\$30–\$38/month on-demand (or AWS Free Tier `t2.micro`/`t3.micro` 1 GB RAM is **too small** for MySQL 8 + Spring Boot + ONNX without heavy swap) |
| **Azure Virtual Machines** | `Standard_B2s` (2 vCPU, 4 GB RAM, Ubuntu 24.04) | Good Azure student credit support, integrated Network Security Groups | ~\$30–\$38/month; student credits reduce out-of-pocket cost |
| **Google Cloud Compute Engine** | `e2-medium` (2 vCPU, 4 GB RAM, Ubuntu 24.04) | Simple VPC firewall rules, smooth Container/Cloud SQL path | ~\$25–\$35/month |
| **DigitalOcean / Hetzner Cloud (Best Budget Option)** | 2 vCPU, 4 GB RAM VPS | Predictable flat pricing, fast setup for Docker Compose + Nginx + Certbot | ~\$6–\$24/month depending on provider |

**Recommended Selection:** A **2 vCPU / 4 GB RAM / 30 GB SSD Ubuntu 24.04 LTS** cloud VM running Docker Compose + Nginx + Let's Encrypt Certbot. *(Why 4 GB RAM? MySQL 8.0 + JVM heap + ONNX Runtime with the 86 MB `all-MiniLM-L6-v2` model + multi-stage Maven build comfortably fit in 4 GB RAM without OOM kills.)*

---

## 2. Server Requirements
- **OS:** Ubuntu 24.04 LTS (64-bit x86_64)
- **CPU / RAM / Disk:** 2 vCPU, 4 GB RAM (minimum 2 GB RAM + 2 GB swap if building JAR elsewhere), 30 GB SSD
- **Open Inbound Firewall Ports:** `22/tcp` (SSH — restrict to your IP), `80/tcp` (HTTP redirect + Let's Encrypt verification), `443/tcp` (HTTPS public access). **Never open `3306` or `8080` publicly.**

---

## 3. Cloud Deployment Architecture

```text
User Browser (HTTPS :443)
        │
        ▼
[Cloud Firewall / Security Group: allow 80, 443; restrict 22]
        │
        ▼
[Host Nginx Reverse Proxy]  (TLS 1.2/1.3 Let's Encrypt, HSTS, X-Forwarded-Proto=https, max 16M)
        │  proxy_pass http://127.0.0.1:8080
        ▼
[Docker: app container (Spring Boot 3.5.16, non-root careerai, prod profile)]
        │                                  │
        ├── ./models:/app/models:ro        ├── uploads_data volume (/app/uploads/resumes)
        │                                  └── app_logs volume (/app/logs)
        ▼  (private bridge network: careerai-net)
[Docker: db container (MySQL 8.0, no public port)]
        └── mysql_data volume (/var/lib/mysql)
```

---

## 4. Linux Server Setup (Ubuntu 24.04 LTS)

```bash
# 1. Update packages and configure UFW firewall
sudo apt update && sudo apt upgrade -y
sudo apt install -y ufw curl git nginx certbot python3-certbot-nginx
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable

# 2. Install Docker Engine & Docker Compose v2 (official Docker repository)
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker "$USER"
newgrp docker
docker --version && docker compose version
```

*(Optional if building directly on host instead of Docker multi-stage build: install Temurin JDK 25 / 21 via Adoptium apt repository and Maven 3.9+.)*

---

## 5. Docker & Application Deployment

```bash
# 1. Clone your repository on the server
git clone https://github.com/<your-username>/<your-repo>.git /opt/careerai
cd /opt/careerai

# 2. Create .env from .env.example and set strong secrets
cp .env.example .env
chmod 600 .env
nano .env
```

In `.env`, set:
- `DB_USER`, `DB_PASSWORD`, `MYSQL_ROOT_PASSWORD` (strong unique passwords)
- `CAREERAI_DATASET_SEEDER_ENABLED=true` for **first startup only** on an empty database (then change to `false` for future restarts)
- `ALLOW_LEGACY_PLAINTEXT=false`
- `SESSION_COOKIE_SECURE=true` (used by `deploy/docker-compose.cloud.yml` behind HTTPS)

Run the deployment script:
```bash
chmod +x scripts/cloud_deploy.sh scripts/cloud_backup.sh
./scripts/cloud_deploy.sh
```
This downloads/verifies the pinned `all-MiniLM-L6-v2` ONNX model (`SHA-256`), builds the Docker image, starts `db` and `app` bound strictly to `127.0.0.1:8080`, and verifies `http://127.0.0.1:8080/health`.

---

## 6. Database Configuration
- **Internal Container DB (`db`):** Persists all 24 tables in `mysql_data` volume; `3306` is reachable **only** by `app` inside `careerai-net`.
- **Managed Cloud DB (Optional Alternative — AWS RDS / Azure MySQL / Cloud SQL):** Set `DB_URL`, `DB_USER`, `DB_PASSWORD`, `DB_SSL_MODE=REQUIRED` in `.env`, run `database/schema.sql` + migrations (`001`, `002`) once, and start only the `app` service without overwriting existing records.

---

## 7. SBERT Model Configuration
- `scripts/cloud_deploy.sh` checks `models/all-MiniLM-L6-v2/model.onnx` against SHA-256 `6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452` and `vocab.txt`.
- `docker-compose.yml` mounts `./models:/app/models:ro` and sets `SBERT_MODEL_PATH=/app/models/all-MiniLM-L6-v2/model.onnx` and `SBERT_VOCAB_PATH=/app/models/all-MiniLM-L6-v2/vocab.txt`.

---

## 8. Domain Setup
1. Buy or configure a domain (e.g., `careerai.example.com`).
2. Add a DNS **`A` record** pointing `careerai.example.com` → `<YOUR_CLOUD_VM_PUBLIC_IP>` (TTL 300s).
3. Verify propagation: `dig +short careerai.example.com`.

---

## 9. HTTPS Configuration (Nginx + Let's Encrypt)

```bash
# 1. Copy and customize Nginx config (replace YOUR_DOMAIN with your real domain)
sudo cp deploy/nginx/careerai.conf /etc/nginx/sites-available/careerai.conf
sudo sed -i 's/YOUR_DOMAIN/careerai.example.com/g' /etc/nginx/sites-available/careerai.conf
sudo mkdir -p /var/www/certbot
sudo ln -sf /etc/nginx/sites-available/careerai.conf /etc/nginx/sites-enabled/careerai.conf
sudo rm -f /etc/nginx/sites-enabled/default

# 2. Obtain trusted TLS certificate via Certbot (temporarily comment ssl_ lines before first cert if needed, or run certbot --nginx)
sudo certbot --nginx -d careerai.example.com
sudo nginx -t && sudo systemctl reload nginx

# 3. Verify auto-renewal
sudo certbot renew --dry-run
```

---

## 10. Application Update Procedure (Zero Data Loss)
```bash
cd /opt/careerai
./scripts/cloud_backup.sh            # Always back up DB + resumes first
git pull origin main
./scripts/cloud_deploy.sh            # Rebuilds and recreates app without -v
```
*(Never run `docker compose down -v` during updates.)*

---

## 11. Backup and Recovery
- **Automated Daily Cron (02:00 AM):**
  ```bash
  (crontab -l 2>/dev/null; echo "0 2 * * * cd /opt/careerai && ./scripts/cloud_backup.sh /var/backups/careerai >> /var/log/careerai-backup.log 2>&1") | crontab -
  ```
- **Restore DB from `.sql.gz`:**
  ```bash
  gunzip -c /var/backups/careerai/db/career_guidance_db_YYYYMMDD_HHMMSS.sql.gz \
    | docker compose exec -T -e MYSQL_PWD="$DB_PASSWORD" db mysql -u"$DB_USER" "$DB_NAME"
  ```

---

## 12. Common Cloud Deployment Errors & Fixes

| Error | Cause | Fix |
|---|---|---|
| Login keeps redirecting back to `/login` | `SESSION_COOKIE_SECURE=true` accessed over plain HTTP | Configure HTTPS via Nginx/Certbot, or set `SESSION_COOKIE_SECURE=false` only for temporary HTTP tests. |
| `413 Request Entity Too Large` on resume upload | Nginx default `client_max_body_size` is `1M` | Keep `client_max_body_size 16M;` in `deploy/nginx/careerai.conf`. |
| `502 Bad Gateway` from Nginx | `app` container still starting (~30–45s) or crashed | Check `docker compose ps` and `docker compose logs -f app`. |
| Container killed (Exit `137` OOM) | 1 GB RAM instance without swap | Use a 4 GB RAM VM (`t3.medium`/`B2s`/`e2-medium`) or add 2 GB swap. |
| `sbert_available: false` in `/health` | Missing `model.onnx`/`vocab.txt` in `./models/all-MiniLM-L6-v2` | Re-run `./scripts/cloud_deploy.sh` or `scripts/download_sbert_model.ps1`. |
