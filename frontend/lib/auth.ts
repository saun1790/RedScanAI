import { NextAuthOptions } from 'next-auth';
import CredentialsProvider from 'next-auth/providers/credentials';
import GoogleProvider from 'next-auth/providers/google';
import type { UserRoleType } from './roles';

const BACKEND_API_URL = process.env.BACKEND_INTERNAL_URL || 'http://localhost:8000';

// Extend NextAuth types to include role
declare module 'next-auth' {
  interface Session {
    user: {
      id: string;
      email: string;
      name?: string | null;
      role: UserRoleType;
      organization?: string | null;
      isActive: boolean;
      canUseAI: boolean;
      aiAnalysisEnabled: boolean;
      maxScansPerDay: number;
    }
  }

  interface User {
    role: UserRoleType;
    organization?: string | null;
    isActive: boolean;
    canUseAI: boolean;
    aiAnalysisEnabled: boolean;
    maxScansPerDay: number;
  }
}

declare module 'next-auth/jwt' {
  interface JWT {
    id: string;
    role: UserRoleType;
    organization?: string | null;
    isActive: boolean;
    canUseAI: boolean;
    aiAnalysisEnabled: boolean;
    maxScansPerDay: number;
  }
}

export const authOptions: NextAuthOptions = {
  providers: [
    GoogleProvider({
      clientId: process.env.GOOGLE_CLIENT_ID || '',
      clientSecret: process.env.GOOGLE_CLIENT_SECRET || '',
      authorization: {
        params: {
          prompt: "consent",
          access_type: "offline",
          response_type: "code"
        }
      }
    }),
    CredentialsProvider({
      name: 'Credentials',
      credentials: {
        email: { label: "Email", type: "email" },
        password: { label: "Password", type: "password" },
        tempToken: { label: "Temporary Token", type: "text" }
      },
      async authorize(credentials) {
        try {
          console.log('🔐 Login attempt:', { email: credentials?.email, hasTempToken: !!credentials?.tempToken });

          // Case 1: Login with temporary token (after 2FA verification)
          if (credentials?.tempToken) {
            console.log('🎫 Verifying temporary token...');
            
            const response = await fetch(`${BACKEND_API_URL}/auth/verify-temp-token`, {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
              },
              body: JSON.stringify({
                token: credentials.tempToken,
              }),
            });

            if (!response.ok) {
              console.log('❌ Temporary token verification failed:', response.status);
              return null;
            }

            const data = await response.json();
            const user = data.user;

            console.log('👤 User authenticated via temp token:', user.email);

            // Check if user is active
            if (!user.isActive) {
              console.log('❌ User is inactive');
              throw new Error('Account has been deactivated. Please contact administrator.');
            }

            console.log('✅ Login successful with temp token');
            return {
              id: user.id,
              email: user.email,
              name: user.name,
              role: user.role as UserRoleType,
              organization: user.organization,
              isActive: user.isActive,
              canUseAI: user.canUseAI,
              aiAnalysisEnabled: user.aiAnalysisEnabled,
              maxScansPerDay: user.maxScansPerDay || 10,
            };
          }

          // Case 2: Normal login with email/password
          if (!credentials?.email || !credentials?.password) {
            console.log('❌ Missing credentials');
            return null;
          }

          // Call backend API for authentication
          console.log('🔍 Calling backend API for authentication...');
          const response = await fetch(`${BACKEND_API_URL}/auth/login`, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({
              email: credentials.email,
              password: credentials.password,
            }),
          });

          if (!response.ok) {
            console.log('❌ Authentication failed:', response.status);
            return null;
          }

          const data = await response.json();
          const user = data.user;

          console.log('👤 User authenticated:', user.email);

          // Check if user is active
          if (!user.isActive) {
            console.log('❌ User is inactive');
            throw new Error('Account has been deactivated. Please contact administrator.');
          }

          console.log('✅ Login successful');
          return {
            id: user.id,
            email: user.email,
            name: user.name,
            role: user.role as UserRoleType,
            organization: user.organization,
            isActive: user.isActive,
            canUseAI: user.canUseAI,
            aiAnalysisEnabled: user.aiAnalysisEnabled,
            maxScansPerDay: user.maxScansPerDay || 10,
          };
        } catch (error) {
          console.error('💥 Authorization error:', error);
          return null;
        }
      }
    })
  ],
  session: {
    strategy: 'jwt',
    maxAge: 30 * 24 * 60 * 60, // 30 days
  },
  cookies: {
    sessionToken: {
      name: `next-auth.session-token`,
      options: {
        httpOnly: true,
        sameSite: 'lax',
        path: '/',
        secure: process.env.NODE_ENV === 'production',
      },
    },
  },
  pages: {
    signIn: '/auth/login',
  },
  secret: process.env.NEXTAUTH_SECRET,
  debug: process.env.NODE_ENV === 'development',
  callbacks: {
    async signIn({ user, account, profile }) {
      console.log('🔐 SignIn Callback:', { 
        provider: account?.provider, 
        email: user?.email 
      });

      // Handle Google OAuth sign-in
      if (account?.provider === 'google') {
        try {
          console.log('🔍 Registering/logging in Google user...');
          
          const response = await fetch(`${BACKEND_API_URL}/auth/google-login`, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({
              email: user.email,
              name: user.name,
              image: user.image,
              googleId: account.providerAccountId,
            }),
          });

          if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            const errorMessage = errorData.detail || 'Authentication failed';
            console.log('❌ Google login failed:', response.status, errorMessage);
            // Return URL with error message for pending approval or other errors
            return `/auth/login?error=${encodeURIComponent(errorMessage)}`;
          }

          const data = await response.json();
          const backendUser = data.user;

          // Store backend user data in the user object for JWT callback
          user.id = backendUser.id;
          user.role = backendUser.role;
          user.organization = backendUser.organization;
          user.isActive = backendUser.isActive;
          user.canUseAI = backendUser.canUseAI;
          user.aiAnalysisEnabled = backendUser.aiAnalysisEnabled;
          user.maxScansPerDay = backendUser.maxScansPerDay || 10;

          console.log('✅ Google user registered/logged in successfully');
          return true;
        } catch (error) {
          console.error('💥 Google login error:', error);
          return false;
        }
      }

      return true;
    },
    async jwt({ token, user, trigger, session, account }) {
      console.log('📝 JWT Callback:', { 
        hasUser: !!user, 
        hasToken: !!token, 
        trigger,
        provider: account?.provider,
        tokenId: token.id 
      });
      
      if (user) {
        token.id = user.id;
        token.role = user.role;
        token.organization = user.organization;
        token.isActive = user.isActive;
        token.canUseAI = user.canUseAI;
        token.aiAnalysisEnabled = user.aiAnalysisEnabled;
        token.maxScansPerDay = user.maxScansPerDay;
        console.log('✅ JWT: User data added to token', { canUseAI: user.canUseAI, aiAnalysisEnabled: user.aiAnalysisEnabled });
      }
      
      // Handle session update
      if (trigger === 'update' && session) {
        console.log('🔄 JWT: Session update triggered');
        return { ...token, ...session };
      }
      
      return token;
    },
    async session({ session, token }) {
      console.log('📱 Session Callback:', { 
        hasSession: !!session, 
        hasToken: !!token,
        tokenId: token.id 
      });
      
      if (session.user) {
        session.user.id = token.id as string;
        session.user.role = token.role;
        session.user.organization = token.organization;
        session.user.isActive = token.isActive;
        session.user.canUseAI = token.canUseAI;
        session.user.aiAnalysisEnabled = token.aiAnalysisEnabled;
        session.user.maxScansPerDay = token.maxScansPerDay;
        console.log('✅ Session: User data populated from token');
      }
      return session;
    }
  }
};
