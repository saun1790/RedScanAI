const { PrismaClient } = require('@prisma/client');
const bcrypt = require('bcryptjs');
const path = require('path');

// Ensure we're in the right directory
process.chdir(path.join(__dirname, '..'));
process.env.DATABASE_URL = 'file:./prisma/dev.db';

const prisma = new PrismaClient();

async function createAdmin() {
  const email = 'saloaun@gmail.com';
  const password = 'admin123';
  const name = 'Salomon Aoun';

  try {
    console.log('📁 Working directory:', process.cwd());
    console.log('🗄️  Database URL:', process.env.DATABASE_URL);
    console.log('');

    // Delete user if exists
    const existingUser = await prisma.user.findUnique({
      where: { email }
    });

    if (existingUser) {
      console.log('🗑️  Deleting existing user...');
      await prisma.user.delete({
        where: { email }
      });
      console.log('✅ Existing user deleted');
    }

    // Hash password
    console.log('🔐 Hashing password...');
    const hashedPassword = await bcrypt.hash(password, 10);
    console.log('✅ Password hashed:', hashedPassword.substring(0, 20) + '...');
    console.log('');

    // Create new user
    console.log('👤 Creating new SUPER_ADMIN user...');
    const user = await prisma.user.create({
      data: {
        email,
        name,
        password: hashedPassword,
        role: 'SUPER_ADMIN',
        isActive: true,
        maxScansPerDay: -1, // Unlimited
        canUseAI: true,
      }
    });

    console.log('✅ User created successfully!');
    console.log('');
    console.log('═══════════════════════════════════════');
    console.log('📋 LOGIN CREDENTIALS');
    console.log('═══════════════════════════════════════');
    console.log('URL:      http://localhost:3000/auth/login');
    console.log('Email:    ' + email);
    console.log('Password: ' + password);
    console.log('Role:     ' + user.role);
    console.log('═══════════════════════════════════════');
    console.log('');

    // Test the password
    console.log('🧪 Testing password...');
    const isValid = await bcrypt.compare(password, user.password);
    console.log('Password test:', isValid ? '✅ PASS' : '❌ FAIL');

  } catch (error) {
    console.error('❌ Error:', error.message);
    console.error(error);
  } finally {
    await prisma.$disconnect();
  }
}

createAdmin();
