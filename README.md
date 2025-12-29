# OPT - OpenPenTest v4.0

<div align="center">

```
╔═══════════════════════════════════════════════════════════════════╗
║           OPT - OPENPENTEST v4.0                                 ║
║         🧠 AI Analysis + Nuclei (9,000+ Templates) + ZAP          ║
║                    Comprehensive Web Security Testing             ║
╚═══════════════════════════════════════════════════════════════════╝
```

**Complete security auditing platform with AI-powered analysis**

[![Docker](https://img.shields.io/badge/Docker-Ready-blue?logo=docker)](https://www.docker.com/)
[![Python](https://img.shields.io/badge/Python-3.11+-green?logo=python)](https://www.python.org/)
[![Next.js](https://img.shields.io/badge/Next.js-14-black?logo=next.js)](https://nextjs.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[Features](#-features) • [Quick Start](#-quick-start) • [AI Integration](#-ai-integration) • [Documentation](#-documentation) • [API](#-api-usage)

</div>

---

## 🚀 Features

### Core Capabilities

- ✅ **11 Scan Phases** - Complete OWASP Top 10 2021 coverage
- ✅ **15+ Security Tools** - Integrated industry-standard tools
- ✅ **9,000+ Nuclei Templates** - Latest CVE and vulnerability detection
- ✅ **AI-Powered Analysis** - Claude, GPT-4, or Gemini integration
- ✅ **Modern Web Interface** - Full-featured Next.js 14 frontend with authentication
- ✅ **REST API** - FastAPI backend with Swagger documentation
- ✅ **Docker Deployment** - One-command deployment with docker-compose
- ✅ **Vulnerability Grouping** - Smart deduplication (89 → 11 vulnerabilities)
- ✅ **Advanced Search & Filters** - Find scans instantly by URL, tags, or status
- ✅ **Real-time Notifications** - Modern toast system (no more popups!)
- ✅ **Professional PDF Reports** - Consolidated & individual scan reports
- ✅ **Scan History** - Track and compare multiple scans
- ✅ **Export Reports** - PDF, JSON formats with detailed analytics

### Integrated Security Tools

| Category | Tools |
|----------|-------|
| **Network Scanning** | nmap, subfinder, httpx |
| **Web Scanning** | nikto, wapiti, whatweb, wafw00f |
| **Vulnerability Detection** | Nuclei (9,000+ templates), OWASP ZAP |
| **Injection Testing** | sqlmap, commix |
| **Directory Discovery** | dirb, gobuster, ffuf |
| **CMS Detection** | wpscan |
| **SSL/TLS Testing** | testssl.sh, sslyze |
| **WAF Evasion** | Custom bypass techniques |
| **AI Analysis** | OpenAI, Anthropic Claude, Google Gemini |

---

## 📋 Quick Start

### Option 1: Docker Deployment (Recommended) ⚡

```bash
# 1. Navigate to project directory
cd /Users/saloaun/vulnerabilidades

# 2. Configure environment (important!)
cp .env.example .env
nano .env  # Edit API keys and secrets

# 3. Deploy with one command
./docker-deploy.sh

# 4. Access the application
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
# Frontend: http://localhost:3000 (coming soon)
```

### Option 2: Python Standalone

```bash
# Install dependencies
pip install -r requirements.txt

# Run a scan
python3 owasp_auditor.py https://example.com

# Or use the API server
python3 api_server.py
```

---

## 🎨 Frontend Features

### Dashboard & User Experience

- **🔍 Smart Search** - Search scans by URL, tags, or any text
- **📊 Real-time Statistics** - Live scan counts, vulnerability metrics, and trends
- **🎯 Advanced Filters** - Filter by status (Running, Completed, Failed, Cancelled)
- **📱 Responsive Design** - Works perfectly on desktop, tablet, and mobile
- **🌙 Dark Mode Ready** - Beautiful light and dark themes
- **🔔 Modern Notifications** - Toast notifications instead of intrusive popups
- **📄 Pagination** - Browse through scans 10 at a time or show all
- **🏷️ Tagging System** - Organize scans with custom tags
- **📁 Grouping** - Group scans by target domain or tags

### Vulnerability Management

- **🔗 Smart Grouping** - Automatically groups similar vulnerabilities
  - Example: 56 "Exposed Backup File" instances → 1 grouped entry
  - Shows all affected resources in expandable list
  - Tracks which scanners found each issue
- **📑 Detailed View** - Expand any vulnerability to see:
  - Full description and impact analysis
  - CVSS scores and CVE/CWE identifiers
  - Step-by-step remediation recommendations
  - Testing commands to verify the fix
  - References and documentation links
  - All affected URLs/files (for grouped vulnerabilities)
- **🎨 Color-Coded Severity** - Visual indicators for Critical/High/Medium/Low/Info
- **📊 Interactive Charts** - Pie charts and bar graphs for data visualization
- **🔍 Advanced Pagination** - Navigate through large result sets easily
  - 10 vulnerabilities per page by default
  - "Show All" option available
  - Maintains context when switching pages

### Reports & Export

- **📄 Individual PDF Reports** - Professional reports for each scan
- **📚 Consolidated PDF Reports** - Summary reports across multiple scans
  - Overall distribution graphs
  - Vulnerability trends over time
  - Top scanned targets with severity breakdown
  - Time range filtering (7d, 30d, 90d, all time)
- **📊 Executive Summaries** - High-level metrics for stakeholders
- **🎯 Accurate Counts** - Real-time recalculation from actual vulnerabilities

### Scan Management

- **🚀 One-Click Launch** - Start scans with a single click
- **⏸️ Scan Control** - Cancel running scans with confirmation
- **🔄 Real-time Progress** - Live updates on scan status
- **📋 Scan History** - Complete history with detailed metadata
- **🗑️ Bulk Actions** - Clean up failed/cancelled scans in bulk
- **🔐 Role-Based Access** - Admin panel for user management

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   OPT - OpenPenTest                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐         ┌──────────────┐                │
│  │   Frontend   │◄────────┤   Backend    │                │
│  │   Next.js    │         │   FastAPI    │                │
│  │  (Coming Soon│         │   Python     │                │
│  └──────────────┘         └──────┬───────┘                │
│                                   │                         │
│                          ┌────────▼────────┐               │
│                          │  Security Tools │               │
│                          ├─────────────────┤               │
│                          │ • Nuclei        │               │
│                          │ • nmap          │               │
│                          │ • SQLMap        │               │
│                          │ • OWASP ZAP     │               │
│                          │ • nikto         │               │
│                          │ • and 10+ more  │               │
│                          └────────┬────────┘               │
│                                   │                         │
│                          ┌────────▼────────┐               │
│                          │  AI Analysis    │               │
│                          ├─────────────────┤               │
│                          │ • OpenAI GPT-4  │               │
│                          │ • Claude 3.5    │               │
│                          │ • Gemini 1.5    │               │
│                          └─────────────────┘               │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 📊 Scan Phases

### Complete 11-Phase Security Audit

| Phase | Name | Tools Used | Duration |
|-------|------|------------|----------|
| **0** | Intelligent Detection | Generic scanner, Wappalyzer | ~2 min |
| **1** | Reconnaissance | nmap, subfinder, httpx | ~3 min |
| **2** | Vulnerability Scanning | nikto, wapiti | ~5 min |
| **3** | Injection Testing | sqlmap, commix | ~8 min |
| **4** | Authentication Testing | Custom scripts | ~2 min |
| **5** | Directory Enumeration | dirb, gobuster, ffuf | ~10 min |
| **6** | CMS Detection | wpscan | ~5 min |
| **7** | API Testing | Custom fuzzer | ~3 min |
| **8** | Advanced Tools | ZAP, OpenVAS, WAF evasion, SQLMap | ~15 min |
| **9** | Nuclei Scanning | Nuclei (9,000+ templates) | ~8 min |
| **10** | AI Analysis | OpenAI/Claude/Gemini | ~2 min |

**Total Duration**: ~60-90 minutes for complete scan

---

## 🤖 AI Integration

### Supported AI Providers

#### 1. **Anthropic Claude** (Recommended)
- Best for security analysis (as of 2025)
- Larger context window
- Detailed recommendations
- Get API key: https://console.anthropic.com

#### 2. **OpenAI GPT-4**
- Excellent analysis quality
- Fast response times
- Good at technical explanations
- Get API key: https://platform.openai.com

#### 3. **Google Gemini**
- Free tier available
- Fast processing
- Good technical accuracy
- Get API key: https://aistudio.google.com

### What AI Analysis Provides

✅ **Intelligent Prioritization**
- Vulnerability ranking by exploitability
- CVSS score analysis
- Business impact assessment

✅ **Attack Path Analysis**
- Identifies vulnerability chains
- Maps exploitation sequences
- Highlights critical paths

✅ **OWASP Top 10 Categorization**
- Automatic classification
- Compliance mapping
- Risk assessment

✅ **Remediation Roadmap**
- Prioritized fix timeline
- Step-by-step instructions
- Code examples

### Configuring AI

**Method 1: Environment Variables (.env)**
```bash
ANTHROPIC_API_KEY=sk-ant-...
DEFAULT_AI_PROVIDER=anthropic
AI_ANALYSIS_ENABLED=true
```

**Method 2: API Request**
```bash
curl -X POST http://localhost:8000/scans \
  -d '{"target": "https://example.com", "use_ai": true, "ai_api_key": "sk-ant-..."}'
```

**Method 3: Frontend (Coming Soon)**
- Settings → AI Configuration
- Enter API key
- Select provider
- Enable AI analysis

---

## 📖 Documentation

- **[Docker Deployment Guide](DOCKER_DEPLOYMENT.md)** - Complete Docker setup
- **[Docker Summary](DOCKER_SUMMARY.md)** - Quick Docker overview
- **[Changelog v4.0](CHANGELOG_V4.0_AI_AND_NUCLEI.md)** - Latest features
- **[Changelog v3.1](CHANGELOG_V3.1_ADVANCED_TOOLS.md)** - Advanced tools
- **[Phase 0 & nmap Fixes](FIXES_PHASE0_NMAP.md)** - Performance improvements

---

## 🎯 Use Cases

### 1. Bug Bounty Hunting
```bash
python3 owasp_auditor.py https://target.com
# Review AI_ANALYSIS_SUMMARY.txt for top priorities
```

### 2. Penetration Testing
```bash
./docker-deploy.sh
# Use API to launch scans
# Export professional reports
```

### 3. Security Audits
```bash
# Automated daily scans
0 2 * * * cd /path/to/vulnerabilidades && python3 owasp_auditor.py https://app.com
```

### 4. Continuous Security (CI/CD)
```bash
# Integrate with Jenkins/GitLab CI
curl -X POST http://localhost:8000/scans \
  -d '{"target": "https://staging.app.com", "use_ai": true}'
```

---

## 🛠️ Installation

### Requirements

**Minimum**:
- Docker 20.10+ and Docker Compose 2.0+
- OR Python 3.11+ with pip
- 4 GB RAM
- 20 GB disk space

**Recommended**:
- Docker 24.0+
- 8 GB RAM
- 50 GB SSD
- Ubuntu 22.04 LTS or macOS

### Option 1: Ubuntu/Debian Installation (Recommended for Production)

```bash
# ============================================
# STEP 1: System Update & Prerequisites
# ============================================
sudo apt update && sudo apt upgrade -y
sudo apt install -y curl git build-essential

# ============================================
# STEP 2: Install Node.js 20 (for Frontend)
# ============================================
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
node --version  # Should be v20.x

# ============================================
# STEP 3: Install Python 3.11+ (for Backend)
# ============================================
sudo apt install -y python3 python3-pip python3-venv
python3 --version  # Should be 3.11+

# ============================================
# STEP 4: Install PostgreSQL 15
# ============================================
sudo apt install -y postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Create database and user
sudo -u postgres psql << EOF
CREATE DATABASE owaspauditor;
CREATE USER owaspauditor WITH PASSWORD 'change_this_password';
GRANT ALL PRIVILEGES ON DATABASE owaspauditor TO owaspauditor;
\q
EOF

# ============================================
# STEP 5: Install Redis (for Celery)
# ============================================
sudo apt install -y redis-server
sudo systemctl start redis
sudo systemctl enable redis

# ============================================
# STEP 6: Install Security Tools
# ============================================
sudo apt install -y nmap nikto sqlmap dirb gobuster wpscan whatweb \
  wafw00f wapiti commix testssl.sh

# Install ProjectDiscovery tools (Nuclei, subfinder, httpx)
sudo apt install -y golang-go
export GOPATH=$HOME/go
export PATH=$PATH:$GOPATH/bin

go install -v github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest
go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
go install -v github.com/projectdiscovery/httpx/cmd/httpx@latest

# Add Go binaries to PATH permanently
echo 'export PATH=$PATH:$HOME/go/bin' >> ~/.bashrc
source ~/.bashrc

# Update Nuclei templates
nuclei -update-templates

# ============================================
# STEP 7: Clone Repository
# ============================================
cd ~
git clone https://github.com/saun1790/OpenPenTest.git
cd OpenPenTest

# ============================================
# STEP 8: Configure Environment
# ============================================
cp .env.example .env
nano .env  # Edit configuration

# IMPORTANT: Update these values in .env:
# - DB_PASSWORD=your_secure_password
# - SECRET_KEY=$(openssl rand -hex 32)
# - NEXTAUTH_SECRET=$(openssl rand -hex 32)
# - NEXTAUTH_URL=http://your-server-ip:3000
# - Add your AI API keys if needed

# ============================================
# STEP 9: Setup Backend
# ============================================
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run database migrations (if using Prisma)
# npx prisma migrate deploy

# ============================================
# STEP 10: Setup Frontend
# ============================================
cd ../frontend
npm install
npm run build  # Build for production

# ============================================
# STEP 11: Setup Systemd Services
# ============================================

# Backend API Service
sudo tee /etc/systemd/system/opt-backend.service > /dev/null << EOF
[Unit]
Description=OPT Backend API
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=$USER
WorkingDirectory=$HOME/OpenPenTest/backend
Environment="PATH=$HOME/OpenPenTest/backend/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=$HOME/OpenPenTest/backend/venv/bin/uvicorn api_server:app --host 0.0.0.0 --port 8000 --workers 4
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Celery Worker Service
sudo tee /etc/systemd/system/opt-celery.service > /dev/null << EOF
[Unit]
Description=OPT Celery Worker
After=network.target redis.service

[Service]
Type=simple
User=$USER
WorkingDirectory=$HOME/OpenPenTest/backend
Environment="PATH=$HOME/OpenPenTest/backend/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=$HOME/OpenPenTest/backend/venv/bin/celery -A celery_app worker --loglevel=info --concurrency=4
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Frontend Service
sudo tee /etc/systemd/system/opt-frontend.service > /dev/null << EOF
[Unit]
Description=OPT Frontend
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$HOME/OpenPenTest/frontend
Environment="PATH=/usr/bin:/bin"
Environment="NODE_ENV=production"
ExecStart=/usr/bin/npm start
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Enable and start services
sudo systemctl daemon-reload
sudo systemctl enable opt-backend opt-celery opt-frontend
sudo systemctl start opt-backend opt-celery opt-frontend

# Check status
sudo systemctl status opt-backend
sudo systemctl status opt-celery
sudo systemctl status opt-frontend

# ============================================
# STEP 12: Setup Nginx Reverse Proxy (Optional)
# ============================================
sudo apt install -y nginx

sudo tee /etc/nginx/sites-available/opt > /dev/null << EOF
server {
    listen 80;
    server_name your-domain.com;  # Change this

    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_cache_bypass \$http_upgrade;
    }

    # Backend API
    location /api {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    }
}
EOF

sudo ln -s /etc/nginx/sites-available/opt /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# ============================================
# STEP 13: Setup Firewall
# ============================================
sudo ufw allow 22/tcp   # SSH
sudo ufw allow 80/tcp   # HTTP
sudo ufw allow 443/tcp  # HTTPS (if using SSL)
sudo ufw enable

# ============================================
# STEP 14: Access Application
# ============================================
echo "=========================================="
echo "Installation complete!"
echo "=========================================="
echo "Frontend: http://your-server-ip:3000"
echo "Backend API: http://your-server-ip:8000"
echo "API Docs: http://your-server-ip:8000/docs"
echo "=========================================="
echo "Default credentials (change these!):"
echo "Email: admin@example.com"
echo "Password: admin123"
echo "=========================================="
```

**Post-Installation**:
- Change default admin password immediately
- Configure SSL certificate (Let's Encrypt recommended)
- Set up regular database backups
- Configure log rotation
- Review security settings in .env

### Option 2: Docker Installation (Development)

```bash
# 1. Install Docker
curl -fsSL https://get.docker.com | sudo sh

# 2. Install Docker Compose (if not included)
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# 3. Clone and deploy
git clone https://github.com/saun1790/OpenPenTest.git
cd OpenPenTest
./docker-deploy.sh
```

**Note**: Docker configuration needs additional adjustments before production use.

---

## 🔧 Configuration

### Environment Variables

```bash
# Database
DB_USER=owaspauditor
DB_PASSWORD=changeme123  # CHANGE THIS!

# Security (CHANGE THESE!)
SECRET_KEY=$(openssl rand -hex 32)
NEXTAUTH_SECRET=$(openssl rand -hex 32)

# AI API Keys (Optional - for AI features)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_API_KEY=AIza...

# Application
MAX_CONCURRENT_SCANS=3
AI_ANALYSIS_ENABLED=true
DEFAULT_AI_PROVIDER=anthropic
```

See [.env.example](.env.example) for complete configuration options.

---

## 📡 API Usage

### Start a Scan

```bash
curl -X POST http://localhost:8000/scans \
  -H "Content-Type: application/json" \
  -d '{
    "target": "https://example.com",
    "use_ai": true,
    "ai_provider": "anthropic",
    "ai_api_key": "sk-ant-..."
  }'
```

**Response**:
```json
{
  "scan_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "queued",
  "target": "https://example.com",
  "created_at": "2025-12-26T10:30:00Z",
  "message": "Scan queued successfully"
}
```

### Check Scan Status

```bash
curl http://localhost:8000/scans/550e8400-e29b-41d4-a716-446655440000
```

**Response**:
```json
{
  "scan_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "target": "https://example.com",
  "current_phase": "phase_09_nuclei_scanning",
  "progress": 90,
  "total_vulnerabilities": 45
}
```

### Get Scan Results

```bash
curl http://localhost:8000/scans/550e8400-e29b-41d4-a716-446655440000/results
```

### Download Report

```bash
# JSON report
curl -O http://localhost:8000/scans/550e8400-e29b-41d4-a716-446655440000/download/json

# Text summary
curl -O http://localhost:8000/scans/550e8400-e29b-41d4-a716-446655440000/download/summary
```

### API Documentation

Interactive API docs available at:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## 📊 Example Output

### AI Analysis Summary

```
══════════════════════════════════════════════════════════════════
AI-POWERED VULNERABILITY ANALYSIS SUMMARY
══════════════════════════════════════════════════════════════════

Target: https://example.com
Total Vulnerabilities: 65

SEVERITY DISTRIBUTION
──────────────────────────────────────────────────────────────────
CRITICAL: 5
HIGH: 18
MEDIUM: 32
LOW: 10

TOP 10 PRIORITY VULNERABILITIES
──────────────────────────────────────────────────────────────────

#1: SQL Injection in login parameter
  Severity: CRITICAL
  Priority Score: 15
  Description: Parameter "username" is vulnerable to SQL injection

#2: CORS Misconfiguration allows credential theft
  Severity: CRITICAL
  Priority Score: 13
  Description: CORS allows any origin with credentials

#3: Missing X-Frame-Options header (Clickjacking)
  Severity: HIGH
  Priority Score: 10

POTENTIAL ATTACK CHAINS
──────────────────────────────────────────────────────────────────

[CRITICAL] CORS Misconfiguration + XSS → Full Account Compromise
  Combined CORS and XSS allows cross-origin account takeover

[HIGH] Information Disclosure → Authentication Bypass
  Exposed information could aid authentication attacks

REMEDIATION ROADMAP
──────────────────────────────────────────────────────────────────

IMMEDIATE (0-7 days): 5 issues
  - SQL Injection in login parameter
  - CORS Misconfiguration allows credential theft
  - RCE via file upload

SHORT-TERM (1-4 weeks): 18 issues
  - Missing security headers (X-Frame-Options, CSP)
  - Weak session management

MEDIUM-TERM (1-3 months): 32 issues
LONG-TERM (3+ months): 10 issues
```

---

## ⚠️ Legal Disclaimer

**IMPORTANT**: This tool is for **authorized security testing only**.

- ✅ Use on systems you own or have **explicit written permission** to test
- ❌ **DO NOT** use on systems without authorization
- ❌ **DO NOT** use for malicious purposes
- ⚖️ Unauthorized access to computer systems is **illegal** in most jurisdictions

The developers assume **NO liability** for misuse of this software.

---

## 🙏 Credits

Built with open-source tools:

- [Nuclei](https://github.com/projectdiscovery/nuclei) - ProjectDiscovery
- [OWASP ZAP](https://www.zaproxy.org/) - OWASP Foundation
- [SQLMap](https://sqlmap.org/) - sqlmap.org
- [Next.js](https://nextjs.org/) - Vercel
- [FastAPI](https://fastapi.tiangolo.com/) - Sebastián Ramírez
- [Anthropic Claude](https://www.anthropic.com/) - Anthropic AI
- And 20+ other amazing projects

---

## 🗺️ Roadmap

### v5.0 (Completed ✅)

- [x] Docker deployment infrastructure
- [x] FastAPI backend with REST API
- [x] Complete Next.js 14 frontend with authentication
- [x] User dashboard and scan history
- [x] Real-time scan progress updates
- [x] Advanced export formats (PDF reports)
- [x] Vulnerability smart grouping and deduplication
- [x] Modern notification system (toast/sonner)
- [x] Advanced search and filtering
- [x] Consolidated PDF reports with analytics
- [x] Role-based access control (Admin panel)

### v6.0 (Planned - AI Enhancement)

**🤖 AI-Powered Features**:
- [ ] **AI Scan Analysis** - Integrate AI to analyze scan results
  - Claude/GPT-4 for intelligent vulnerability assessment
  - Automated severity re-ranking based on context
  - Business impact analysis
  - Attack chain detection

- [ ] **AI Vulnerability Testing** - Automated exploit verification
  - Generate PoC (Proof of Concept) exploits for findings
  - Test vulnerabilities automatically with AI
  - Validate false positives using AI reasoning
  - Generate custom payloads for specific contexts

- [ ] **AI Report Generation** - Intelligent documentation
  - Executive summaries tailored to stakeholders
  - Technical deep-dives for security teams
  - Remediation roadmaps with code examples
  - Compliance mapping (OWASP, PCI-DSS, etc.)

- [ ] **AI-Driven Scan Optimization** - Smart scanning
  - Predict which tools will be most effective
  - Adaptive scan profiles based on target characteristics
  - Skip redundant checks using ML predictions
  - Reduce false positives with AI filtering

**🎯 Other Planned Features**:
- [ ] Scheduled scans (cron-based automation)
- [ ] Email notifications for critical findings
- [ ] Slack/Discord/Teams webhooks
- [ ] Custom scan profiles and templates
- [ ] Comparison tool (scan A vs scan B)
- [ ] Integration with Jira/GitHub Issues
- [ ] Multi-tenant support for MSPs
- [ ] Mobile app (React Native)
- [ ] CI/CD pipeline integration (Jenkins, GitLab CI)
- [ ] CVSS score calculator
- [ ] Remediation tracking and ticketing

---

## 📞 Support & Contributing

### Getting Help

1. Check the [Documentation](#-documentation)
2. Review [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md) for deployment issues
3. Open a GitHub issue
4. Email: support@owaspauditor.local

### Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

---

## 📝 License

MIT License - see [LICENSE](LICENSE) for details

---

<div align="center">

**Made with ❤️ for the security community**

⭐ Star this repo if you find it useful!

[Docker Deployment](DOCKER_DEPLOYMENT.md) • [API Documentation](http://localhost:8000/docs) • [Changelog](CHANGELOG_V4.0_AI_AND_NUCLEI.md)

</div>
