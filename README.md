# OPT - OpenPenTest v4.0

**AI-powered vulnerability scanner with 15+ security tools and 9,000+ Nuclei templates.**

## Quick Start

```bash
# Prerequisites: Python 3.11+, Node.js 18+, MySQL 8.0+, Redis

git clone <repository-url> && cd vulnerabilidades
./scripts/install_tools.sh

# Backend
cd backend && python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt && cd ..

# Frontend
cd frontend && npm install && cd ..

# Configure
cp .env.example .env && nano .env

# Run
./scripts/run_services.sh
```

## Environment Variables

```bash
# Database
DB_HOST=localhost
DB_PORT=3306
DB_USER=openpentest
DB_PASSWORD=your_password
DB_NAME=openpentest

# Security (generate with: openssl rand -hex 32)
SECRET_KEY=<generate>
NEXTAUTH_SECRET=<generate>  # Used for JWT signing - CRITICAL
ENCRYPTION_KEY=<generate>  # python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# URLs
NEXTAUTH_URL=http://localhost:3000
NEXT_PUBLIC_API_URL=http://localhost:8000

# AI Self-Refine (optional)
AI_SELF_REFINE_ENABLED=true          # Enable Generate→Critique→Refine loop
AI_SELF_REFINE_MAX_ITER=2            # Max refinement iterations
AI_SELF_REFINE_MAX_FINDINGS=30       # Max findings to analyze
AI_TOKEN_BUDGET_PER_FINDING=4000     # Token budget per finding
AI_MAX_TOKENS_PER_SCAN=100000        # Total token budget per scan
```

## Features

- **11 Scan Phases** - OWASP Top 10 2021 coverage
- **15+ Tools** - nmap, nikto, nuclei, ZAP, sqlmap, wpscan
- **Multi-AI** - OpenAI, Anthropic, Gemini with encrypted key storage
- **JWT Security** - Cryptographic authentication between frontend/backend
- **Two-Factor Authentication (2FA)** - TOTP-based MFA with QR code setup
- **Self-Refine** - Iterative AI analysis with critique loop
- **Smart Dedup** - 89 → 11 unique vulnerabilities
- **Evidence-Based** - Each finding includes evidence + confidence score
- **PDF Reports** - Detailed exports with recommendations
- **Zero Vulnerabilities** - Updated Next.js 14.2.35, eslint 9, jspdf 3.0.4

## Services

```bash
./scripts/run_services.sh     # Start all
./scripts/stop_services.sh    # Stop all
./scripts/restart_services.sh # Restart all
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |
| Flower | http://localhost:5555 |

## Architecture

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
├── lib/
│   ├── auth.ts        # NextAuth configuration
│   └── jwt.ts         # JWT token generation
├── components/        # shadcn/ui components
└── prisma/            # DB schema
```

## Scanner Evidence

All scanners output findings with:
- `evidence`: Raw data proving the finding
- `confidence`: `high` | `medium` | `low`
- `source`: How it was detected

This ensures AI receives quality data with no false positives.

## Security

### Authentication & Authorization
- **JWT Tokens**: HS256 algorithm with `NEXTAUTH_SECRET`
- **Backend Validation**: FastAPI dependencies verify cryptographic signatures
- **Two-Factor Authentication**: TOTP-based (RFC 6238) with 30-second time window
  - Compatible with Google Authenticator, Microsoft Authenticator, Authy
  - Encrypted secrets stored in database with Fernet encryption
  - Temporary one-time tokens (2-minute TTL) for secure session creation
  - QR code generation for easy mobile app setup
- **Username/Email Login**: Support for authentication with username or email
- **Role-Based Access**: `SUPER_ADMIN`, `ADMIN`, `USER` roles enforced at API level
- **No Forgeable Parameters**: All permissions extracted from signed JWT

### Encryption
- **API Keys**: Fernet symmetric encryption with `ENCRYPTION_KEY`
- **Passwords**: bcrypt hashing with cost factor 12
- **SSL/TLS**: HTTPS enforced in production with Nginx

### Dependencies
- **Zero npm vulnerabilities** (as of 2026-01-01)
- **PyJWT 2.8.0** for secure token handling
- **Next.js 14.2.35** with latest security patches

## License

MIT - See LICENSE file
