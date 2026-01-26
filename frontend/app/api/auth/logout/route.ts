import { NextRequest, NextResponse } from 'next/server';

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { user_email, user_id } = body;

    console.log('[Logout] Logging out user:', { user_email, user_id });

    // Call backend to log logout
    const backendUrl = process.env.BACKEND_INTERNAL_URL || 'http://localhost:8000';
    
    const params = new URLSearchParams();
    if (user_email) params.append('user_email', user_email);
    if (user_id) params.append('user_id', user_id);
    
    const url = `${backendUrl}/auth/logout?${params.toString()}`;
    
    console.log('[Logout] Calling backend URL:', url);
    
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      }
    });

    if (!response.ok) {
      const errorText = await response.text();
      console.error('[Logout] Backend error:', errorText);
      return NextResponse.json({ success: false, error: errorText }, { status: response.status });
    }

    console.log('[Logout] Successfully logged in backend');
    return NextResponse.json({ success: true });
  } catch (error: any) {
    console.error('[Logout] Error:', error);
    return NextResponse.json(
      { error: error.message || 'Failed to log logout' },
      { status: 500 }
    );
  }
}
