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

    // Get query parameters
    const searchParams = request.nextUrl.searchParams;
    const page = searchParams.get('page') || '1';
    const per_page = searchParams.get('per_page') || '50';
    const action_type = searchParams.get('action_type');
    const user_id = searchParams.get('user_id');
    const success = searchParams.get('success');

    // Build query params for backend
    const params = new URLSearchParams({
      page,
      per_page,
    });

    if (action_type) params.append('action_type', action_type);
    if (user_id) params.append('user_id', user_id);
    if (success) params.append('success', success);

    // Call backend
    const response = await backendFetch(
      `/audit-logs?${params}`,
      {
        method: 'GET',
      },
      token
    );

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to fetch audit logs' }));
      return NextResponse.json(
        { error: error.detail || 'Failed to fetch audit logs' },
        { status: response.status }
      );
    }

    const data = await response.json();
    return NextResponse.json(data);

  } catch (error: any) {
    console.error('Error fetching audit logs:', error);
    return NextResponse.json(
      { error: error.message || 'Internal server error' },
      { status: 500 }
    );
  }
}
