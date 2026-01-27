import { NextResponse } from 'next/server'
import { getServerSession } from 'next-auth'
import { authOptions } from '@/lib/auth'

const BACKEND_API_URL = process.env.BACKEND_INTERNAL_URL || 'http://localhost:8000'

export async function GET(request: Request) {
  try {
    const session = await getServerSession(authOptions)
    if (!session?.user?.id) {
      return NextResponse.json({ error: 'Not authenticated' }, { status: 401 })
    }

    // Return user data directly from session - no backend call needed
    // Session already contains canUseAI and aiAnalysisEnabled from login
    return NextResponse.json({
      id: session.user.id,
      email: session.user.email,
      name: session.user.name,
      role: session.user.role,
      organization: session.user.organization,
      isActive: session.user.isActive,
      canUseAI: session.user.canUseAI,
      aiAnalysisEnabled: session.user.aiAnalysisEnabled,
      maxScansPerDay: session.user.maxScansPerDay,
    })
  } catch (error) {
    console.error('Error fetching profile:', error)
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 })
  }
}

export async function PUT(request: Request) {
  try {
    const session = await getServerSession(authOptions)
    if (!session?.user?.id) {
      return NextResponse.json({ error: 'Not authenticated' }, { status: 401 })
    }

    const body = await request.json()
    const { username, name } = body

    // Check if username is being changed and validate uniqueness
    if (username !== undefined) {
      const checkResponse = await fetch(`${BACKEND_API_URL}/users/check-username?username=${encodeURIComponent(username)}&exclude_user_id=${session.user.id}`)
      
      if (checkResponse.ok) {
        const checkData = await checkResponse.json()
        if (checkData.exists) {
          return NextResponse.json({ error: 'Username is already taken' }, { status: 400 })
        }
      }
    }

    const response = await fetch(`${BACKEND_API_URL}/users/${session.user.id}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        username: username || null,
        name: name || null,
      }),
    })

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}))
      return NextResponse.json(
        { error: errorData.detail || 'Failed to update profile' }, 
        { status: response.status }
      )
    }

    const data = await response.json()
    return NextResponse.json(data)
  } catch (error) {
    console.error('Error updating profile:', error)
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 })
  }
}
