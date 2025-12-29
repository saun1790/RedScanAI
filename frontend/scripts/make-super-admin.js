const { PrismaClient } = require('@prisma/client');

const prisma = new PrismaClient();

async function makeSuperAdmin() {
  const email = process.argv[2] || 'saloaun@gmail.com';

  try {
    const user = await prisma.user.update({
      where: { email },
      data: {
        role: 'SUPER_ADMIN',
        isActive: true,
        maxScansPerDay: -1, // Unlimited
        canUseAI: true,
      }
    });

    console.log('✅ User promoted to SUPER_ADMIN!');
    console.log('Email:', user.email);
    console.log('Name:', user.name);
    console.log('Role:', user.role);
    console.log('\nPermissions:');
    console.log('  - Manage all users');
    console.log('  - View all scans');
    console.log('  - Configure system');
    console.log('  - Unlimited scans per day');
    console.log('  - Full system access');
  } catch (error) {
    console.error('❌ Error:', error.message);
    console.log('\nUsage: node scripts/make-super-admin.js [email]');
    console.log('Example: node scripts/make-super-admin.js admin@example.com');
  } finally {
    await prisma.$disconnect();
  }
}

makeSuperAdmin();
