import { NextResponse, NextRequest } from 'next/server'
import { getServerSession } from 'next-auth'
import { authOptions } from '@/lib/auth'
import { getJWTToken, backendFetch } from '@/lib/jwt'

const BACKEND_API_URL = process.env.BACKEND_INTERNAL_URL || 'http://localhost:8000';

export async function POST(request: NextRequest) {
  try {
    const session = await getServerSession(authOptions)
    
    if (!session?.user?.email) {
      return NextResponse.json(
        { message: 'Not authenticated' },
        { status: 401 }
      )
    }

    const { currentPassword, newPassword } = await request.json()

    if (!currentPassword || !newPassword) {
      return NextResponse.json(
        { message: 'Current password and new password are required' },
        { status: 400 }
      )
    }

    if (newPassword.length < 8) {
      return NextResponse.json(
        { message: 'New password must be at least 8 characters' },
        { status: 400 }
      )
    }

    // Get JWT token
    const token = await getJWTToken(request);
    if (!token) {
      return NextResponse.json(
        { message: 'Failed to generate authentication token' },
        { status: 401 }
      );
    }

    // Call backend to change password - now uses JWT, no need to send email
    const response = await backendFetch(
      '/auth/change-password',
      {
        method: 'POST',
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      },
      token
    );

    if (!response.ok) {
      const error = await response.json();
      return NextResponse.json(
        { message: error.detail || 'Failed to change password' },
        { status: response.status }
      );
    }

    const result = await response.json();
    return NextResponse.json({ message: result.message || 'Password changed successfully' });
  } catch (error) {
    console.error('Error changing password:', error)
    return NextResponse.json(
      { message: 'Internal server error' },
      { status: 500 }
    )
  }
}
