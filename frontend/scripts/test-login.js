const { PrismaClient } = require('@prisma/client');
const bcrypt = require('bcryptjs');

// Set DATABASE_URL if not set
process.env.DATABASE_URL = process.env.DATABASE_URL || 'file:./prisma/dev.db';

const prisma = new PrismaClient();

async function testLogin() {
  const email = 'saloaun@gmail.com';
  const passwordToTest = 'admin123';

  try {
    console.log('🔍 Testing login for:', email);
    console.log('Password to test:', passwordToTest);
    console.log('');

    const user = await prisma.user.findUnique({
      where: { email }
    });

    if (!user) {
      console.log('❌ User not found in database');
      return;
    }

    console.log('✅ User found:');
    console.log('  - Email:', user.email);
    console.log('  - Name:', user.name);
    console.log('  - Role:', user.role);
    console.log('  - Active:', user.isActive);
    console.log('  - Has password:', !!user.password);
    console.log('  - Password hash length:', user.password?.length);
    console.log('');

    if (!user.password) {
      console.log('❌ User has no password set!');
      return;
    }

    const isValid = await bcrypt.compare(passwordToTest, user.password);

    console.log('🔐 Password validation result:', isValid);

    if (isValid) {
      console.log('✅ Password is CORRECT!');
      console.log('Login should work with:');
      console.log('  Email:', email);
      console.log('  Password:', passwordToTest);
    } else {
      console.log('❌ Password is INCORRECT!');
      console.log('');
      console.log('Creating new hash for password:', passwordToTest);
      const newHash = await bcrypt.hash(passwordToTest, 10);

      await prisma.user.update({
        where: { email },
        data: { password: newHash }
      });

      console.log('✅ Password updated! Try logging in again.');
    }
  } catch (error) {
    console.error('❌ Error:', error.message);
    console.error(error);
  } finally {
    await prisma.$disconnect();
  }
}

testLogin();
