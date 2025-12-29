# OPT - OpenPenTest v4.0

```
╔═══════════════════════════════════════════════════════════════════╗
║           OPT - OPENPENTEST v4.0                                 ║
║         🧠 AI Analysis + Nuclei (9,000+ Templates) + ZAP          ║
║                    Comprehensive Web Security Testing             ║
╚═══════════════════════════════════════════════════════════════════╝
```

**Complete security auditing platform with AI-powered vulnerability analysis**

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- MySQL 8.0+
- Redis

### Installation

```bash
# Clone repository
git clone <repository-url>
cd vulnerabilidades

# Install security tools
cd scripts && chmod +x install_tools.sh && ./install_tools.sh

# Setup Backend
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cd ..

# Configure environment (single .env in root)
cp .env.example .env
nano .env  # Edit with your MySQL credentials and generate secret keys

# Setup Frontend
cd frontend
npm install
cd ..

# Start all services (Backend API + Celery Worker + Frontend)
./scripts/run_services.sh
```

### Environment Variables

**Single `.env` file in root (used by both backend and frontend):**

```bash
# Database Configuration - MySQL 8
DB_HOST=localhost
DB_PORT=3306
DB_USER=openpentest
DB_PASSWORD=your_secure_password
DB_NAME=openpentest

# API Security (Generate with: openssl rand -hex 32)
SECRET_KEY=<generate>
NEXTAUTH_SECRET=<generate>

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# URLs
NEXTAUTH_URL=http://localhost:3000
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_FRONTEND_URL=http://localhost:3000
ALLOWED_ORIGINS=http://localhost:3000,http://localhost

# Scan Configuration
SCAN_RESULTS_DIR=./backend/scans
MAX_CONCURRENT_SCANS=3
SCAN_TIMEOUT=3600

# Encryption Key (Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
ENCRYPTION_KEY=<generate>
```

**Note:** The system automatically constructs `DATABASE_URL` from individual database variables. This makes it easier to change database host for remote deployments.

---

## ✨ Features

### Security Testing
- **11 Scan Phases** - Complete OWASP Top 10 2021 coverage
- **15+ Security Tools** - nmap, nikto, nuclei, ZAP, sqlmap, wpscan, and more
- **9,000+ Nuclei Templates** - Latest CVE and vulnerability detection
- **Smart Deduplication** - Reduces 89 → 11 unique vulnerabilities
- **Comprehensive Reports** - PDF exports with detailed findings

### AI Integration
- **Multi-Provider Support** - OpenAI GPT-4, Anthropic Claude, Google Gemini
- **Encrypted Storage** - API keys stored encrypted in database per user
- **Intelligent Analysis** - Automatic vulnerability assessment and recommendations
- **Context-Aware** - Analyzes vulnerabilities with target-specific context

### User Management
- **Role-Based Access** - SUPER_ADMIN, ADMIN, USER, VIEWER roles
- **Multi-Tenancy** - Organization-based isolation
- **Per-User API Keys** - Each user manages their own encrypted AI API keys
- **Scan Isolation** - Users see only their scans (except SUPER_ADMIN)

### Modern Interface
- **Next.js 14** - React Server Components with App Router
- **Real-time Updates** - Live scan progress and notifications
- **Advanced Filters** - Search by URL, tags, status, date range
- **Responsive Design** - Mobile-friendly with Tailwind CSS
- **Dark Mode Ready** - Modern UI with shadcn/ui components

---

## 🎯 Usage

### Managing Services

```bash
# Start all services (backend, frontend, celery workers, redis)
./scripts/run_services.sh

# Stop all services
./scripts/stop_services.sh
```

**Services:**
- Backend API: http://localhost:8000
- Frontend: http://localhost:3000
- API Docs: http://localhost:8000/docs
- Flower (Celery Monitor): http://localhost:5555

### Creating a Scan

1. Navigate to http://localhost:3000
2. Login with your credentials
3. Go to "New Scan"
4. Enter target URL
5. Select AI provider (optional)
6. Click "Start Scan"

### Endpoints Management

1. Go to "Endpoints" section
2. Add your target endpoints (name + URL)
3. Use "Scan Now" for quick testing
4. Schedule recurring scans

---

## 🔐 Security Features

### API Key Encryption
- **Fernet Encryption** - Symmetric encryption for API keys
- **Per-User Storage** - Each user has isolated encrypted keys
- **Environment Key** - Master encryption key in environment variable
- **No Plain Text** - Keys never stored in plain text

### Access Control
- **Role Hierarchy** - SUPER_ADMIN > ADMIN > USER > VIEWER
- **Scan Isolation** - Users only access their own scans
- **Endpoint Isolation** - Per-user endpoint management
- **Report Access** - Role-based report visibility

### Authentication
- **NextAuth.js** - Secure session management
- **bcrypt** - Password hashing
- **JWT Tokens** - Stateless authentication
- **CSRF Protection** - Built-in security

---

## 📊 Database Schema

### Key Tables
- **User** - Authentication, roles, encrypted API keys
- **Scan** - Scan records with user isolation
- **Endpoint** - Managed targets per user
- **ScheduledScan** - Recurring scan configuration

### Migrations
Database migrations are in `/backend/migrations/`:
- `001_add_api_keys_to_user.sql` - API key encryption support

To apply manually:
```bash
mysql -u openpentest -p openpentest < migrations/001_add_api_keys_to_user.sql
```

---

## 🛠️ Development

### Project Structure
```
vulnerabilidades/
├── .env                 # Single environment config (root)
├── backend/             # FastAPI + Celery
│   ├── api_server.py   # Main API server
│   ├── celery_app.py   # Background task workers
│   ├── encryption.py   # API key encryption (Fernet)
│   ├── database.py     # SQLAlchemy models + DB connection
│   ├── scanners/       # Security tool integrations (15+)
│   ├── scans/          # Scan results storage
│   └── logs/           # Application logs
├── frontend/           # Next.js 14 + TypeScript
│   ├── app/           # App router pages
│   ├── components/    # React components (shadcn/ui)
│   ├── lib/           # Utilities + AI models config
│   └── prisma/        # Database schema + migrations
└── scripts/           # Automation scripts
    ├── install_tools.sh   # Install security tools
    ├── run_services.sh    # Start all services
    └── stop_services.sh   # Stop all services
```

### Services Architecture

The platform runs 3 main services:

1. **Backend API** (port 8000) - FastAPI REST API
2. **Celery Worker** - Background scan execution
3. **Frontend** (port 3000) - Next.js web interface

**Important:** Celery worker must be running for scans to execute. Use `./scripts/run_services.sh` to start all services automatically.

### Adding a New Scanner

1. Create scanner in `/backend/scanners/`
2. Implement scan logic
3. Register in scan phases
4. Update documentation

### API Documentation

Interactive API docs available at: http://localhost:8000/docs

Key endpoints:
- `POST /scans` - Create new scan
- `GET /scans` - List scans (filtered by user)
- `GET /scans/{id}` - Get scan details
- `PUT /users/{id}/api-keys` - Update encrypted API keys

---

## 📝 License

MIT License - See LICENSE file for details

---

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request with clear description

---

## 📞 Support

For issues or questions:
- Check API documentation: http://localhost:8000/docs
- Review logs in `/backend/logs/`
- Verify service status with `./scripts/run_services.sh`

---

**Built with ❤️ for security professionals**
