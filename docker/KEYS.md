# 🔐 Security Keys Management

OpenPenTest requires 3 secure keys for encryption and authentication:

1. **SECRET_KEY**: Backend API authentication and session management
2. **NEXTAUTH_SECRET**: NextAuth JWT token signing
3. **ENCRYPTION_KEY**: Fernet encryption for sensitive data (API keys, passwords)

## 🎯 Three Options to Generate Keys

### Option 1: Automatic Generation (Easiest - Recommended for First Time)

The `start.sh` script automatically generates all keys and starts the services:

```bash
cd docker
./start.sh
```

**What it does:**
- Copies `.env.example` → `.env`
- Generates all 3 keys securely
- Saves them to `.env`
- Builds and starts Docker containers

**When to use:** First-time setup or fresh installation

---

### Option 2: Generate Keys Only (Manual Control)

Generate keys without starting Docker (review before using):

```bash
cd docker
./generate-keys.sh
```

**Output:**
```
🔐 Generating secure keys for OpenPenTest...

1. SECRET_KEY (Backend API):
   a1b2c3d4e5f6...

2. NEXTAUTH_SECRET (NextAuth JWT):
   f6e5d4c3b2a1...

3. ENCRYPTION_KEY (Data encryption):
   xyzABC123...

📝 Next steps:
   1. Copy docker/.env.example to docker/.env
   2. Replace the placeholder keys with the values above
   3. Run: cd docker && docker-compose up -d
```

Then manually copy the keys to your `.env` file.

---

### Option 3: Generate and Save Automatically

Generate keys and automatically save them to `.env`:

```bash
cd docker
./generate-keys.sh --save
```

**What it does:**
- Creates `.env` from `.env.example` (if not exists)
- Generates all keys
- Automatically updates `.env` with new keys
- Sets secure permissions (chmod 600)

**When to use:** Quick setup with automatic configuration

---

## 🔄 Regenerating Keys (Security Rotation)

To rotate keys for security (recommended every 90 days):

```bash
cd docker

# Backup current .env
cp .env .env.backup

# Generate new keys and update .env
./generate-keys.sh --save

# Restart services with new keys
docker-compose restart
```

⚠️ **Warning:** Changing keys will:
- Invalidate all existing user sessions (force re-login)
- Invalidate stored JWT tokens
- Require re-encryption of sensitive data

---

## 🔒 Security Best Practices

### 1. File Permissions

```bash
chmod 600 docker/.env
```

Only the owner can read/write the `.env` file.

### 2. Never Commit Keys

The `.env` file is in `.gitignore`. **Never** commit it to git!

```bash
# Check that .env is ignored
git status  # .env should NOT appear
```

### 3. Different Keys per Environment

Use different keys for development, staging, and production:

```
development/.env    → Keys for local dev
staging/.env        → Keys for staging server
production/.env     → Keys for production server
```

### 4. Secure Storage in Production

For production deployments, consider using:

- **Docker Secrets** (Docker Swarm):
  ```bash
  echo "$SECRET_KEY" | docker secret create secret_key -
  ```

- **Kubernetes Secrets**:
  ```bash
  kubectl create secret generic openpentest-keys \
    --from-literal=secret-key=$SECRET_KEY \
    --from-literal=nextauth-secret=$NEXTAUTH_SECRET \
    --from-literal=encryption-key=$ENCRYPTION_KEY
  ```

- **Cloud Provider Secrets Manager**:
  - AWS Secrets Manager
  - Google Cloud Secret Manager
  - Azure Key Vault

### 5. Key Rotation Schedule

| Environment | Rotation Frequency |
|-------------|-------------------|
| Development | As needed |
| Staging | Every 90 days |
| Production | Every 60-90 days |

---

## 🛠️ Manual Key Generation (Without Scripts)

If you prefer to generate keys manually:

### SECRET_KEY (OpenSSL)

```bash
openssl rand -hex 32
```

Output: `a1b2c3d4e5f6...` (64 characters)

### NEXTAUTH_SECRET (OpenSSL)

```bash
openssl rand -hex 32
```

Output: `f6e5d4c3b2a1...` (64 characters)

### ENCRYPTION_KEY (Python Fernet)

```bash
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Output: `xyzABC123==` (Fernet key format)

Then manually edit `.env`:

```env
SECRET_KEY=a1b2c3d4e5f6...
NEXTAUTH_SECRET=f6e5d4c3b2a1...
ENCRYPTION_KEY=xyzABC123==
```

---

## 🐳 Using Keys in Docker

Keys are automatically passed to containers via `docker-compose.yml`:

```yaml
services:
  backend:
    environment:
      SECRET_KEY: ${SECRET_KEY}
      ENCRYPTION_KEY: ${ENCRYPTION_KEY}

  frontend:
    environment:
      NEXTAUTH_SECRET: ${NEXTAUTH_SECRET}
```

Docker Compose reads `.env` and injects the values at runtime.

---

## ❓ FAQ

**Q: Can I use the same key for all 3 variables?**
A: No. Each key serves a different purpose and should be unique.

**Q: What happens if I lose my ENCRYPTION_KEY?**
A: All encrypted data (stored API keys, passwords) becomes unrecoverable. Always backup your `.env` file securely.

**Q: Can I change keys after users have registered?**
A: Yes, but:
- SECRET_KEY change → All users must re-login
- NEXTAUTH_SECRET change → All JWT sessions invalidated
- ENCRYPTION_KEY change → Encrypted data must be re-encrypted with new key

**Q: How do I backup my keys?**
A:
```bash
# Backup .env securely
cp docker/.env docker/.env.backup.$(date +%Y%m%d)

# Encrypt backup (recommended)
gpg -c docker/.env.backup.20260106
```

**Q: Can I use the same keys in multiple OpenPenTest instances?**
A: Only if they share the same database and users. Otherwise, use different keys per instance.

---

## 📚 Related Documentation

- [Docker Deployment Guide](README.md)
- [Production Security Best Practices](README.md#-security-best-practices)
- [Environment Variables Reference](README.md#-environment-variables-reference)
