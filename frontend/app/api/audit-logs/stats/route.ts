import { NextRequest, NextResponse } from 'next/server';
import { getServerSession } from 'next-auth';
import { authOptions } from '@/lib/auth';
import { getJWTToken, backendFetch } from '@/lib/jwt';

export async function GET(request: NextRequest) {
  try {
    const session = await getServerSession(authOptions);

    if (!session?.user?.email) {
      return NextResponse.json(
        { error: 'Unauthorized' },
        { status: 401 }
      );
    }

    // Get JWT token
    const token = await getJWTToken(request);
    if (!token) {
      return NextResponse.json(
        { error: 'Failed to generate authentication token' },
        { status: 401 }
      );
    }

    // Call backend
    const response = await backendFetch(
      '/audit-logs/stats',
      {
        method: 'GET',
      },
      token
    );

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to fetch audit stats' }));
      return NextResponse.json(
        { error: error.detail || 'Failed to fetch audit stats' },
        { status: response.status }
      );
    }

    const data = await response.json();
    return NextResponse.json(data);

  } catch (error: any) {
    console.error('Error fetching audit stats:', error);
    return NextResponse.json(
      { error: error.message || 'Internal server error' },
      { status: 500 }
    );
  }
}
