# OPT - OpenPenTest v4.0

**AI-powered vulnerability scanner with 15+ security tools and 9,000+ Nuclei templates.**

## 📖 Documentation

- **[Installation Guide](INSTALLATION.md)** - Complete setup instructions
- **[Project Plan](PROJECT_PLAN.md)** - Development roadmap
- **[API Docs](http://localhost:8000/docs)** - Interactive API documentation (after installation)

## 🚀 Quick Links

```bash
# Install dependencies
./scripts/install_tools.sh

# Start all services
./scripts/run_services.sh
```

See [INSTALLATION.md](INSTALLATION.md) for complete setup instructions.

## Features

- **12 Scan Phases** - Phase 0-11: Intelligent Detection → AI Analysis
- **15+ Tools** - nmap, nikto, nuclei, ZAP, sqlmap, wpscan
- **Multi-AI** - OpenAI, Anthropic, Gemini with encrypted key storage
- **JWT Security** - Cryptographic authentication between frontend/backend
- **Two-Factor Authentication (2FA)** - TOTP-based MFA with QR code setup
- **Self-Refine** - Iterative AI analysis with critique loop
- **Smart Dedup** - 89 → 11 unique vulnerabilities
- **Evidence-Based** - Each finding includes evidence + confidence score
- **PDF Reports** - Detailed exports with recommendations
- **Zero npm Vulnerabilities** - Next.js 14.2.35, jspdf 3.0.4, bcrypt 4.2.1
- **Scheduled Scans** - Automated recurring scans with cron expressions

## 🏗️ Architecture

```
Frontend (Next.js) → JWT Token → Backend (FastAPI) → Celery Worker → Scanners
       ↑                  │                    ↓              ↓
   NextAuth JWT          MySQL              Redis Queue    Encrypted Keys
   (HS256)                ↓                    ↓              ↓
                    Validates JWT       Scan Results → AI Analysis
```

**Security Flow:**
1. User logs in → NextAuth creates JWT with user data
2. Frontend API routes generate JWT signed with `NEXTAUTH_SECRET`
3. Backend validates JWT signature with FastAPI dependencies
4. Role-based access enforced via `require_admin()` / `require_super_admin()`
5. No forgeable URL parameters - all permissions from verified token

**AI Flow:**
1. User saves encrypted API key per provider
2. `POST /scans` decrypts key, enqueues task
3. Worker runs scan phases, collects findings
4. Self-Refine loop: Generate → Critique → Refine (if enabled)
5. Merged results saved to `final_vulnerabilities.json`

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

MIT - See LICENSE file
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