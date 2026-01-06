#!/bin/bash
# Generate secure keys for OpenPenTest
# Run this before starting Docker if you want to manually review keys

set -e

echo "🔐 Generating secure keys for OpenPenTest..."
echo ""

# Generate SECRET_KEY (64 character hex string)
echo "1. SECRET_KEY (Backend API):"
SECRET_KEY=$(openssl rand -hex 32)
echo "   $SECRET_KEY"
echo ""

# Generate NEXTAUTH_SECRET (64 character hex string)
echo "2. NEXTAUTH_SECRET (NextAuth JWT):"
NEXTAUTH_SECRET=$(openssl rand -hex 32)
echo "   $NEXTAUTH_SECRET"
echo ""

# Generate ENCRYPTION_KEY (Fernet key)
echo "3. ENCRYPTION_KEY (Data encryption):"
ENCRYPTION_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
echo "   $ENCRYPTION_KEY"
echo ""

echo "✅ Keys generated successfully!"
echo ""
echo "📝 Next steps:"
echo "   1. Copy docker/.env.example to docker/.env"
echo "   2. Replace the placeholder keys with the values above"
echo "   3. Run: cd docker && docker-compose build && docker-compose up -d"
echo ""
echo "💡 Or save them automatically:"
echo "   ./generate-keys.sh --save"
echo ""

# If --save flag is provided, update .env automatically
if [ "$1" = "--save" ]; then
    if [ ! -f .env ]; then
        cp .env.example .env
        echo "✅ Created .env from .env.example"
    fi

    # Update keys in .env
    sed -i.bak "s|SECRET_KEY=.*|SECRET_KEY=$SECRET_KEY|" .env
    sed -i.bak "s|NEXTAUTH_SECRET=.*|NEXTAUTH_SECRET=$NEXTAUTH_SECRET|" .env
    sed -i.bak "s|ENCRYPTION_KEY=.*|ENCRYPTION_KEY=$ENCRYPTION_KEY|" .env

    rm .env.bak 2>/dev/null || true

    echo "✅ Keys saved to .env file!"
    echo "🔒 Remember to secure your .env file (chmod 600 .env)"
    chmod 600 .env
fi
