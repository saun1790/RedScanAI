import { NextResponse } from 'next/server'

const BACKEND_API_URL = process.env.BACKEND_INTERNAL_URL || 'http://localhost:8000'

export async function GET(request: Request) {
  try {
    const { searchParams } = new URL(request.url)
    const username = searchParams.get('username')
    
    if (!username) {
      return NextResponse.json({ error: 'Username is required' }, { status: 400 })
    }

    const response = await fetch(
      `${BACKEND_API_URL}/users/check-username?username=${encodeURIComponent(username)}`,
      {
        headers: {
          'Content-Type': 'application/json',
        },
      }
    )

    if (!response.ok) {
      return NextResponse.json({ error: 'Failed to check username' }, { status: response.status })
    }

    const data = await response.json()
    return NextResponse.json(data)
  } catch (error) {
    console.error('Error checking username:', error)
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 })
  }
}
