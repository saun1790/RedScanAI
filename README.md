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
cd ../backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure database
cp .env.example .env
# Edit .env with your MySQL credentials and API keys

# Setup Frontend
cd ../frontend
npm install
cp .env.example .env.local
# Edit .env.local with your configuration

# Start all services
cd ..
./scripts/run_services.sh
```

### Environment Variables

**Backend (.env):**
```bash
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/openpentest
REDIS_URL=redis://localhost:6379/0
ENCRYPTION_KEY=<generate-with-fernet>
```

**Frontend (.env.local):**
```bash
DATABASE_URL=mysql://user:password@localhost:3306/openpentest
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=<random-secret>
NEXT_PUBLIC_API_URL=http://localhost:8000
```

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
├── backend/              # FastAPI + Celery
│   ├── api_server.py    # Main API server
│   ├── celery_app.py    # Background workers
│   ├── encryption.py    # API key encryption
│   ├── database.py      # SQLAlchemy models
│   ├── scanners/        # Security tool integrations
│   └── migrations/      # Database migrations
├── frontend/            # Next.js 14
│   ├── app/            # App router pages
│   ├── components/     # React components
│   └── lib/            # Utilities
├── scripts/            # Installation scripts
├── run_services.sh     # Start all services
└── stop_services.sh    # Stop all services
```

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
