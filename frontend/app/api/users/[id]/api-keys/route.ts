import { NextResponse } from 'next/server';
import { getServerSession } from 'next-auth';
import { authOptions } from '@/lib/auth';
import { prisma } from '@/lib/prisma';

const BACKEND_API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface RouteParams {
  params: Promise<{ id: string }>;
}

// GET /api/users/[id]/api-keys - Get user's API keys
export async function GET(request: Request, { params }: RouteParams) {
  try {
    const session = await getServerSession(authOptions);

    if (!session?.user?.email) {
      return NextResponse.json(
        { error: 'Unauthorized' },
        { status: 401 }
      );
    }

    const user = await prisma.user.findUnique({
      where: { email: session.user.email },
    });

    if (!user) {
      return NextResponse.json(
        { error: 'User not found' },
        { status: 404 }
      );
    }

    const { id: targetUserId } = await params;

    // Users can only view their own API keys
    if (user.id !== targetUserId) {
      return NextResponse.json(
        { error: 'Forbidden - You can only view your own API keys' },
        { status: 403 }
      );
    }

    const response = await fetch(
      `${BACKEND_API_URL}/users/${targetUserId}/api-keys?requesting_user_id=${user.id}&requesting_user_role=${user.role}`,
      {
        headers: {
          'Content-Type': 'application/json',
        },
      }
    );

    if (!response.ok) {
      const error = await response.json();
      return NextResponse.json(
        { error: error.detail || 'Failed to fetch API keys' },
        { status: response.status }
      );
    }

    const apiKeys = await response.json();
    return NextResponse.json(apiKeys);
  } catch (error) {
    console.error('Error fetching API keys:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}

// PUT /api/users/[id]/api-keys - Update user's API keys
export async function PUT(request: Request, { params }: RouteParams) {
  try {
    const session = await getServerSession(authOptions);

    if (!session?.user?.email) {
      return NextResponse.json(
        { error: 'Unauthorized' },
        { status: 401 }
      );
    }

    const user = await prisma.user.findUnique({
      where: { email: session.user.email },
    });

    if (!user) {
      return NextResponse.json(
        { error: 'User not found' },
        { status: 404 }
      );
    }

    const { id: targetUserId } = await params;

    // Users can only modify their own API keys
    if (user.id !== targetUserId) {
      return NextResponse.json(
        { error: 'Forbidden - You can only modify your own API keys' },
        { status: 403 }
      );
    }

    const body = await request.json();

    const response = await fetch(
      `${BACKEND_API_URL}/users/${targetUserId}/api-keys?requesting_user_id=${user.id}&requesting_user_role=${user.role}`,
      {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(body),
      }
    );

    if (!response.ok) {
      const error = await response.json();
      return NextResponse.json(
        { error: error.detail || 'Failed to update API keys' },
        { status: response.status }
      );
    }

    const result = await response.json();
    return NextResponse.json(result);
  } catch (error) {
    console.error('Error updating API keys:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
