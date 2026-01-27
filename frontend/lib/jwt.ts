/**
 * Server-side JWT token utilities
 * For use in API routes to get JWT token for backend requests
 */

import { getToken } from 'next-auth/jwt';
import { NextRequest } from 'next/server';
import { getServerSession } from 'next-auth';
import { authOptions } from '@/lib/auth';
import jwt from 'jsonwebtoken';

const NEXTAUTH_SECRET = process.env.NEXTAUTH_SECRET!;

/**
 * Get raw JWT token from request (server-side)
 * This token can be sent to backend for authentication
 */
export async function getJWTToken(req: NextRequest | any): Promise<string | null> {
  try {
    // Try getToken first (works in dev mode)
    let tokenData = await getToken({ 
      req, 
      secret: NEXTAUTH_SECRET 
    });
    
    // Fallback to getServerSession if getToken fails (production App Router issue)
    if (!tokenData) {
      console.log('getJWTToken: getToken failed, using getServerSession fallback');
      const session = await getServerSession(authOptions);
      
      if (session?.user) {
        tokenData = {
          id: session.user.id,
          sub: session.user.id,
          email: session.user.email,
          name: session.user.name,
          role: session.user.role,
          organization: session.user.organization,
        } as any;
      }
    }
    
    if (!tokenData) {
      console.log('getJWTToken: No token data available');
      return null;
    }
    
    // Generate a JWT that backend can verify
    const jwtToken = jwt.sign(
      {
        sub: tokenData.id || tokenData.sub,
        id: tokenData.id,
        email: tokenData.email,
        name: tokenData.name,
        role: tokenData.role,
        organization: tokenData.organization,
        iat: Math.floor(Date.now() / 1000),
        exp: Math.floor(Date.now() / 1000) + (30 * 24 * 60 * 60),
      },
      NEXTAUTH_SECRET,
      { algorithm: 'HS256' }
    );
    
    return jwtToken;
  } catch (error) {
    console.error('Error getting JWT token:', error);
    return null;
  }
}

/**
 * Make authenticated request to backend with JWT
 */
export async function backendFetch(
  endpoint: string,
  options: RequestInit,
  token: string
): Promise<Response> {
  const BACKEND_API_URL = process.env.BACKEND_INTERNAL_URL || 'http://localhost:8000';
  const url = endpoint.startsWith('http') ? endpoint : `${BACKEND_API_URL}${endpoint}`;
  
  return fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
      ...(options.headers || {}),
    },
  });
}

/**
 * Decode JWT to get user information without database query
 */
export function decodeJWT(token: string): {
  id: string;
  email: string;
  name: string;
  role: string;
  organization?: string;
} {
  const decoded = jwt.verify(token, NEXTAUTH_SECRET) as any;
  return {
    id: decoded.id || decoded.sub,
    email: decoded.email,
    name: decoded.name,
    role: decoded.role,
    organization: decoded.organization,
  };
}
