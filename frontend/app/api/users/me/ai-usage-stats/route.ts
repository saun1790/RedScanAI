import { NextResponse } from 'next/server';
import { getServerSession } from 'next-auth';
import { authOptions } from '@/lib/auth';
import { getJWTToken } from '@/lib/jwt';

const BACKEND_API_URL = process.env.BACKEND_INTERNAL_URL || 'http://localhost:8000';

export async function GET(request: Request) {
  try {
    const session = await getServerSession(authOptions);

    if (!session?.user?.email) {
      return NextResponse.json(
        { error: 'Unauthorized' },
        { status: 401 }
      );
    }

    const token = await getJWTToken(request);
    if (!token) {
      return NextResponse.json({ error: 'Failed to generate token' }, { status: 401 });
    }

    // Get period from query params
    const { searchParams } = new URL(request.url);
    const period = searchParams.get('period') || '7d';

    const backendResponse = await fetch(`${BACKEND_API_URL}/users/me/ai-usage-stats?period=${period}`, {
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
    });

    if (backendResponse.ok) {
      const data = await backendResponse.json();
      return NextResponse.json(data);
    } else {
      const error = await backendResponse.json().catch(() => ({ detail: 'Unknown error' }));
      return NextResponse.json(
        { error: error.detail || 'Failed to get AI usage stats' },
        { status: backendResponse.status }
      );
    }
  } catch (error) {
    console.error('Get AI usage stats error:', error);
    return NextResponse.json(
      { error: 'Failed to get AI usage stats' },
      { status: 500 }
    );
  }
}
