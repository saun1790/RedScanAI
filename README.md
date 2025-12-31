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
NEXTAUTH_SECRET=<generate>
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
- **Self-Refine** - Iterative AI analysis with critique loop
- **Smart Dedup** - 89 → 11 unique vulnerabilities
- **Evidence-Based** - Each finding includes evidence + confidence score
- **PDF Reports** - Detailed exports with recommendations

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
Frontend (Next.js) → Backend (FastAPI) → Celery Worker → Scanners
                          ↓                    ↓
                        MySQL              Redis Queue
                          ↓                    ↓
                    Encrypted Keys      Scan Results → AI Analysis
```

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
├── celery_app.py      # Task execution
├── encryption.py      # Fernet encryption
├── scanners/          # 20+ scanner modules
├── ai/                # Self-refine, prompts, cost control
└── scans/             # Results per scan ID

frontend/
├── app/               # Next.js 14 App Router
├── components/        # shadcn/ui components
└── prisma/            # DB schema
```

## Scanner Evidence

All scanners output findings with:
- `evidence`: Raw data proving the finding
- `confidence`: `high` | `medium` | `low`
- `source`: How it was detected

This ensures AI receives quality data with no false positives.

## License

MIT - See LICENSE file
