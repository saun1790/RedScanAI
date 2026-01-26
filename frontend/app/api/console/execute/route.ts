import { NextRequest, NextResponse } from 'next/server'
import { getServerSession } from 'next-auth'
import { authOptions } from '@/lib/auth'
import { getJWTToken } from '@/lib/jwt'

const BACKEND_API_URL = process.env.BACKEND_INTERNAL_URL || 'http://localhost:8000'

export async function POST(request: NextRequest) {
  try {
    const session = await getServerSession(authOptions)

    if (!session?.user?.email) {
      return NextResponse.json(
        { detail: 'Unauthorized' },
        { status: 401 }
      )
    }

    const body = await request.json()
    const token = await getJWTToken(request)

    if (!token) {
      return NextResponse.json(
        { detail: 'Failed to get authentication token' },
        { status: 401 }
      )
    }

    const response = await fetch(`${BACKEND_API_URL}/console/execute`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
      body: JSON.stringify(body),
    })

    const data = await response.json()

    if (!response.ok) {
      return NextResponse.json(data, { status: response.status })
    }

    return NextResponse.json(data)
  } catch (error) {
    console.error('Error executing command:', error)
    return NextResponse.json(
      { detail: 'Failed to execute command' },
      { status: 500 }
    )
  }
}
