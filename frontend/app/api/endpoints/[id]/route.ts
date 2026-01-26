import { NextResponse, NextRequest } from 'next/server';
import { getServerSession } from 'next-auth';
import { authOptions } from '@/lib/auth';
import { getJWTToken, backendFetch } from '@/lib/jwt';

const BACKEND_API_URL = process.env.BACKEND_INTERNAL_URL || 'http://localhost:8000';

interface RouteParams {
  params: Promise<{ id: string }>;
}

// GET /api/endpoints/[id] - Get endpoint by ID
export async function GET(request: NextRequest, { params }: RouteParams) {
  try {
    const session = await getServerSession(authOptions);

    if (!session?.user?.email) {
      return NextResponse.json(
        { error: 'Unauthorized' },
        { status: 401 }
      );
    }

    const { id } = await params;

    // Get JWT token
    const token = await getJWTToken(request);
    if (!token) {
      return NextResponse.json(
        { error: 'Failed to generate authentication token' },
        { status: 401 }
      );
    }

    const response = await backendFetch(
      `/endpoints/${id}`,
      {
        method: 'GET',
      },
      token
    );

    if (!response.ok) {
      const error = await response.json();
      return NextResponse.json(
        { error: error.detail || 'Endpoint not found' },
        { status: response.status }
      );
    }

    const endpoint = await response.json();
    return NextResponse.json(endpoint);
  } catch (error) {
    console.error('Error fetching endpoint:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}

// PUT /api/endpoints/[id] - Update endpoint
export async function PUT(request: NextRequest, { params }: RouteParams) {
  try {
    const session = await getServerSession(authOptions);

    if (!session?.user?.email) {
      return NextResponse.json(
        { error: 'Unauthorized' },
        { status: 401 }
      );
    }

    const { id } = await params;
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
      `/endpoints/${id}`,
      {
        method: 'PUT',
        body: JSON.stringify(body),
      },
      token
    );

    if (!response.ok) {
      const error = await response.json();
      return NextResponse.json(
        { error: error.detail || 'Failed to update endpoint' },
        { status: response.status }
      );
    }

    const endpoint = await response.json();
    return NextResponse.json(endpoint);
  } catch (error) {
    console.error('Error updating endpoint:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}

// DELETE /api/endpoints/[id] - Delete endpoint
export async function DELETE(request: NextRequest, { params }: RouteParams) {
  try {
    const session = await getServerSession(authOptions);

    if (!session?.user?.email) {
      return NextResponse.json(
        { error: 'Unauthorized' },
        { status: 401 }
      );
    }

    const { id } = await params;

    // Get JWT token
    const token = await getJWTToken(request);
    if (!token) {
      return NextResponse.json(
        { error: 'Failed to generate authentication token' },
        { status: 401 }
      );
    }

    const response = await backendFetch(
      `/endpoints/${id}`,
      {
        method: 'DELETE',
      },
      token
    );

    if (!response.ok) {
      const error = await response.json();
      return NextResponse.json(
        { error: error.detail || 'Failed to delete endpoint' },
        { status: response.status }
      );
    }

    return NextResponse.json({ success: true });
  } catch (error) {
    console.error('Error deleting endpoint:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
