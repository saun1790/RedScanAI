# OPT - OpenPenTest

**Enterprise-grade AI-powered vulnerability scanner with automated penetration testing, intelligent analysis, and comprehensive security reporting.**

## 🎯 What is OpenPenTest?

OpenPenTest is a complete security testing platform that combines **15+ industry-standard security tools** with **Multi-AI analysis** to automatically discover, analyze, and report vulnerabilities in web applications. Built for security professionals, DevOps teams, and organizations requiring continuous security testing.

### Key Capabilities

- **🤖 Automated Pen Testing**: 12-phase scan workflow covering reconnaissance, vulnerability detection, exploitation validation, and AI-powered analysis
- **🧠 Multi-AI Intelligence**: Integrates OpenAI GPT-4, Anthropic Claude, and Google Gemini for advanced vulnerability analysis with self-refining capability
- **📊 Smart Deduplication**: Advanced fingerprinting reduces 89 findings to 11 unique vulnerabilities with confidence scoring
- **🔐 Enterprise Security**: JWT authentication, 2FA support, role-based access, encrypted API key storage, and comprehensive audit logging
- **📅 Scheduled Scanning**: Automated recurring scans with cron expressions for continuous monitoring
- **📄 Professional Reports**: Detailed PDF exports with CVSS scores, exploitation evidence, and remediation recommendations
- **🎯 Interactive Console**: Built-in terminal for manual security reconnaissance with 7 whitelisted commands

## 📖 Documentation

- **[Installation Guide](INSTALLATION.md)** - Complete setup instructions
- **[API Docs](http://localhost:8000/docs)** - Interactive API documentation (after installation)

## ✨ Features Overview

### 🔍 **Scanning & Detection**
- **12 Scan Phases** - Phase 0-11: Intelligent Detection → AI Analysis
- **15+ Security Tools** - nmap, nikto, nuclei (9,000+ templates), ZAP, sqlmap, wpscan, testssl, whatweb, subfinder, httpx
- **Evidence-Based** - Each finding includes raw evidence + confidence score (high/medium/low)
- **Real-time Progress** - Live updates with current phase, completion percentage, and estimated time

### 🤖 **AI-Powered Analysis**
- **Multi-AI Support** - OpenAI GPT-4, Anthropic Claude 3.5 Sonnet, Google Gemini Pro
- **Self-Refine** - Iterative AI analysis with critique loop for improved accuracy
- **Encrypted Keys** - Fernet symmetric encryption with per-user API key storage
- **Cost Control** - Token usage tracking and configurable limits per scan

### 🛡️ **Security & Authentication**
- **JWT Authentication** - HS256 cryptographic signatures with `NEXTAUTH_SECRET`
- **Two-Factor Authentication (2FA)** - TOTP-based (RFC 6238) compatible with Google Authenticator, Microsoft Authenticator, Authy
- **Role-Based Access** - 4 roles: SUPER_ADMIN, ADMIN, USER, VIEWER with granular permissions
- **Username/Email Login** - Flexible authentication methods
- **Encrypted Storage** - bcrypt password hashing (cost factor 12) + Fernet API key encryption
- **Audit Logging** - System-wide activity tracking with detailed action logs (SUPER_ADMIN only)

### 📋 **Audit Logs & Compliance**
- **Complete Activity Trail** - Tracks all user actions including logins, scans, configuration changes, console commands
- **Detailed Context** - Captures user identity, IP address, action type, affected resources, execution time
- **Advanced Filtering** - Search by user, action type, status, date range (Last 7 Days, 30 Days, 3 Months)
- **Expandable Details** - Click-to-expand IDs, inline display of URLs, endpoints, commands
- **Real-time Stats** - Total actions, today's activity, failed actions, active users (7d)
- **Paginated View** - Configurable page size (10, 20, 50, 100 records per page)
- **SUPER_ADMIN Access** - Restricted visibility for security and compliance auditing

### 📊 **Reporting & Analytics**
- **PDF Export** - Professional reports with executive summary, CVSS scores, and remediation steps
- **Smart Dedup** - 89 → 11 unique vulnerabilities through advanced fingerprinting
- **Dual Scoring** - AI confidence scores + CVSS severity ratings
- **Historical Data** - Scan history with trend analysis and comparison

### ⚙️ **Management & Operations**
- **Scheduled Scans** - Cron-based automated recurring scans
- **Interactive Console** - Terminal with 7 whitelisted security commands (ping, nslookup, dig, host, whois, traceroute, telnet)
- **User Management** - Multi-user support with permission management
- **Audit Logging** - Comprehensive activity tracking
- **Rate Limiting** - Per-user/IP protection against abuse

### 💻 **Developer Experience**
- **Zero npm Vulnerabilities** - Next.js 14.2.35, jspdf 3.0.4, bcrypt 4.2.1
- **Modern Stack** - Next.js 14 + FastAPI + Celery + Redis + MySQL
- **REST API** - Comprehensive API with interactive Swagger docs
- **Docker Support** - Full containerization with docker-compose

## 🏗️ System Architecture

### High-Level Overview

```
Frontend (Next.js) ──JWT Token──> Backend (FastAPI) ──> Celery Worker ──> Security Scanners
       ↑                  │                    ↓              ↓                 ↓
   NextAuth JWT          MySQL              Redis Queue    Encrypted Keys    15+ Tools
   (HS256)                ↓                    ↓              ↓                 ↓
                    Validates JWT       Scan Results → AI Analysis ──> Dedup → PDF
```

**Security Flow:**
1. User logs in → NextAuth creates JWT with user data
2. Frontend API routes generate JWT signed with `NEXTAUTH_SECRET`
3. Backend validates JWT signature with FastAPI dependencies
4. Role-based access enforced via `require_admin()` / `require_super_admin()`
5. No forgeable URL parameters - all permissions from verified token

**AI Flow:**
1. User saves encrypted API key per provider (OpenAI/Anthropic/Gemini)
2. `POST /scans` decrypts key, validates target, enqueues Celery task
3. Worker executes 12-phase scan (Reconnaissance → Detection → Analysis)
4. Self-Refine loop: Generate → Critique → Refine (if enabled)
5. Smart deduplication merges similar findings with fingerprinting
6. Results saved to MySQL + JSON files, PDF report generated

**Scan Workflow (12 Phases):**
```
Phase 0:  DNS Resolution & Port Discovery (nmap)
Phase 1:  Service Detection & Version Scanning (nmap -sV)
Phase 2:  SSL/TLS Analysis (testssl.sh)
Phase 3:  Web Technology Detection (whatweb, httpx)
Phase 4:  Directory & File Enumeration (ffuf, gobuster)
Phase 5:  Subdomain Discovery (subfinder, amass)
Phase 6:  Web Vulnerability Scanning (nikto, nuclei 9k+ templates)
Phase 7:  OWASP Testing (ZAP active scan)
Phase 8:  SQL Injection Testing (sqlmap)
Phase 9:  WordPress Scanning (wpscan) - if detected
Phase 10: AI-Powered Analysis (Multi-AI with self-refine)
Phase 11: Smart Deduplication & Report Generation
```

### Component Communication

**Frontend ↔ Backend:**
- REST API over HTTP/HTTPS
- JWT Bearer authentication in headers
- CORS restricted to localhost:3000 (dev) / domain (prod)
- Auto-retry with exponential backoff on failures

**Backend ↔ Workers:**
- Redis as message broker (Celery)
- Task states: PENDING → STARTED → SUCCESS/FAILURE
- Real-time progress updates via polling
- Task result persistence in Redis (7 days TTL)

**Backend ↔ Database:**
- MySQL for persistent storage (users, scans, vulnerabilities)
- Async queries with aiomysql
- Connection pooling for performance
- Automatic schema migrations with Alembic

**Backend ↔ AI Providers:**
- HTTPS API calls to OpenAI/Anthropic/Gemini
- Encrypted API keys retrieved on-demand
- Token usage tracking per scan
- Fallback to alternative provider on failure

## Project Structure

```
backend/
├── api_server.py      # FastAPI endpoints
├── auth_jwt.py         # JWT authentication & validation
├── celery_app.py      # Task execution
├── encryption.py      # Fernet encryption
├── scanners/          # 20+ scanner modules
├── ai/                # Self-refine, prompts, cost control
└── scans/             # Results per scan ID

frontend/
├── app/               # Next.js 14 App Router
├──📁  lib/
│   ├── auth.ts        # NextAuth configuration
│   └── jwt.ts         # JWT token generation
├── components/        # shadcn/ui components
└── prisma/            # DB schema
```

## 🔐 Security Features

### Authentication & Authorization
- **JWT Tokens**: HS256 algorithm with `NEXTAUTH_SECRET`
- **Backend Validation**: FastAPI dependencies verify cryptographic signatures
- **Two-Factor Authentication**: TOTP-based (RFC 6238) with 30-second time window
  - Compatible with Google Authenticator, Microsoft Authenticator, Authy
- **Audit Logging**: Comprehensive activity tracking with MySQL storage
  - All user actions logged with timestamp, IP, user details, and action context
  - `audit_logs` table: 14 fields including action_type, entity_type, success status, execution_time
  - Automatic cleanup of old logs (configurable retention period)
  - Real-time statistics and filtering for security analysis
  - Encrypted secrets stored in database with Fernet encryption
  - Temporary one-time tokens (2-minute TTL) for secure session creation
  - QR code generation for easy mobile app setup
- **Username/Email Login**: Support for authentication with username or email
- **Role-Based Access**: 4 roles enforced at API level
  - `SUPER_ADMIN`: Full system access + user management
  - `ADMIN`: Unlimited scans + full scan access (no user management)
  - `USER`: Personal scans only (10/day limit)
  - `VIEWER`: Read-only access to shared scans
- **No Forgeable Parameters**: All permissions extracted from signed JWT

### Encryption
- **API Keys**: Fernet symmetric encryption with `ENCRYPTION_KEY`
- **Passwords**: bcrypt hashing with cost factor 12
- **SSL/TLS**: HTTPS enforced in production with Nginx

### Dependencies
- **Zero npm vulnerabilities** (as of 2026-01-02)
- **Python 3.11+** with FastAPI 0.115.5, Celery 5.6.0
- **PyJWT 2.8.0** for secure token handling
- **Next.js 14.2.35** with latest security patches
- **OpenAI SDK 1.57.2**, Anthropic 0.40.0, Gemini 0.8.3

## License

**GNU Affero General Public License v3.0 (AGPL-3.0)**

OpenPenTest is free and open-source software licensed under AGPL-3.0. This means:

✅ **You CAN:**
- Use it for personal or commercial purposes
- Modify and distribute the code
- Use it to provide security services

⚠️ **You MUST:**
- Share your modifications under AGPL-3.0
- If you run it as a web service, provide source code to users
- Preserve copyright and attribution notices
- Document your changes

❌ **You CANNOT:**
- Create a proprietary closed-source derivative
- Use it in a SaaS without releasing your modifications
- Remove or modify copyright notices

**Why AGPL?** To ensure that improvements to this security tool benefit the entire community, especially when used in network services.

See [LICENSE](LICENSE) and [COPYRIGHT](COPYRIGHT) for full details.

---

📊 Scanner Evidence

All scanners output findings with:
- `evidence`: Raw data proving the finding
- `confidence`: `high` | `medium` | `low`
- `source`: How it was detected

This ensures AI receives quality data with no false positives.

## 🛠️ Management Scripts

```bash
./scripts/run_services.sh     # Start all services
./scripts/stop_services.sh    # Stop all services
./scripts/restart_services.sh # Restart all services
```

**Services:**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Flower (Celery): http://localhost:5555

## 📝 