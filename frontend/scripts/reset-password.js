const { PrismaClient } = require('@prisma/client');
const bcrypt = require('bcryptjs');

const prisma = new PrismaClient();

async function resetPassword() {
  const email = 'saloaun@gmail.com';
  const newPassword = 'admin123'; // Contraseña temporal

  try {
    const hashedPassword = await bcrypt.hash(newPassword, 10);

    const user = await prisma.user.update({
      where: { email },
      data: { password: hashedPassword }
    });

    console.log('✅ Password reset successfully!');
    console.log('Email:', email);
    console.log('Password:', newPassword);
    console.log('\nYou can now login at: http://localhost:3000/auth/login');
  } catch (error) {
    console.error('❌ Error:', error.message);
  } finally {
    await prisma.$disconnect();
  }
}

resetPassword();
