import { NextRequest, NextResponse } from 'next/server'
import { getServerSession } from 'next-auth'
import { authOptions } from '@/lib/auth'
import { getJWTToken, backendFetch } from '@/lib/jwt'

interface RouteParams {
  params: Promise<{ id: string }>
}

export async function POST(
  request: NextRequest,
  { params }: RouteParams
) {
  try {
    // Await params
    const { id } = await params
    
    // Get session
    const session = await getServerSession(authOptions)

    if (!session || !session.user) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
    }

    // Only SUPER_ADMIN can approve users
    if (session.user.role !== 'SUPER_ADMIN') {
      return NextResponse.json({ error: 'Forbidden' }, { status: 403 })
    }

    // Get JWT token
    const token = await getJWTToken(request)
    if (!token) {
      return NextResponse.json({ error: 'Failed to generate authentication token' }, { status: 401 })
    }

    const body = await request.json()

    // Send approve/reject request to backend
    const response = await backendFetch(
      `/users/${id}/approve`,
      {
        method: 'POST',
        body: JSON.stringify(body)
      },
      token
    )

    if (!response.ok) {
      const error = await response.json()
      return NextResponse.json({ error: error.detail || 'Failed to process request' }, { status: response.status })
    }

    const data = await response.json()
    return NextResponse.json(data)
  } catch (error) {
    console.error('Error approving/rejecting user:', error)
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 })
  }
}
