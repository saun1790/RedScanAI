import { NextRequest, NextResponse } from 'next/server'
import { getServerSession } from 'next-auth'
import { authOptions } from '@/lib/auth'
import { getJWTToken, backendFetch } from '@/lib/jwt'

const BACKEND_API_URL = process.env.BACKEND_INTERNAL_URL || 'http://localhost:8000'

export async function GET(request: NextRequest) {
  try {
    // Get session
    const session = await getServerSession(authOptions)

    if (!session || !session.user) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
    }

    // Only SUPER_ADMIN can access pending users
    if (session.user.role !== 'SUPER_ADMIN') {
      return NextResponse.json({ error: 'Forbidden' }, { status: 403 })
    }

    // Get JWT token
    const token = await getJWTToken(request)
    if (!token) {
      return NextResponse.json({ error: 'Failed to generate authentication token' }, { status: 401 })
    }

    // Fetch pending users from backend
    const response = await backendFetch(
      '/users/pending/list',
      { method: 'GET' },
      token
    )

    if (!response.ok) {
      console.error('Backend error:', response.status)
      const error = await response.json()
      return NextResponse.json({ error: error.detail || 'Failed to fetch pending users' }, { status: response.status })
    }

    const data = await response.json()
    return NextResponse.json(data)
  } catch (error) {
    console.error('Error fetching pending users:', error)
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 })
  }
}
