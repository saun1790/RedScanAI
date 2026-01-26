import { NextResponse, NextRequest } from 'next/server';
import { getServerSession } from 'next-auth';
import { authOptions } from '@/lib/auth';
import { getJWTToken, backendFetch } from '@/lib/jwt';

const BACKEND_API_URL = process.env.BACKEND_INTERNAL_URL || 'http://localhost:8000';

// GET /api/endpoints - List all endpoints
export async function GET(request: NextRequest) {
  try {
    const session = await getServerSession(authOptions);

    if (!session?.user?.email) {
      return NextResponse.json(
        { error: 'Unauthorized' },
        { status: 401 }
      );
    }

    const { searchParams } = new URL(request.url);
    const includeInactive = searchParams.get('include_inactive') === 'true';

    // Get JWT token
    const token = await getJWTToken(request);
    if (!token) {
      return NextResponse.json(
        { error: 'Failed to generate authentication token' },
        { status: 401 }
      );
    }

    const response = await backendFetch(
      `/endpoints?include_inactive=${includeInactive}`,
      {
        method: 'GET',
      },
      token
    );

    if (!response.ok) {
      const error = await response.json();
      return NextResponse.json(
        { error: error.detail || 'Failed to fetch endpoints' },
        { status: response.status }
      );
    }

    const endpoints = await response.json();
    return NextResponse.json(endpoints);
  } catch (error) {
    console.error('Error fetching endpoints:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}

// POST /api/endpoints - Create new endpoint
export async function POST(request: NextRequest) {
  try {
    const session = await getServerSession(authOptions);

    if (!session?.user?.email) {
      return NextResponse.json(
        { error: 'Unauthorized' },
        { status: 401 }
      );
    }

      const body = await request.json();

    // Get JWT token
    const token = await getJWTToken(request);
    if (!token) {
      return NextResponse.json(
        { error: 'Failed to generate authentication token' },
        { status: 401 }
      );
    }

    const response = await backendFetch(
      '/endpoints',
      {
        method: 'POST',
        body: JSON.stringify(body),
      },
      token
    );

    if (!response.ok) {
      const error = await response.json();
      return NextResponse.json(
        { error: error.detail || 'Failed to create endpoint' },
        { status: response.status }
      );
    }

    const endpoint = await response.json();
    return NextResponse.json(endpoint);
  } catch (error) {
    console.error('Error creating endpoint:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
