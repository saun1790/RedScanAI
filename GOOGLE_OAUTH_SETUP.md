# Google OAuth Integration Guide

## Setup Instructions

### 1. Create Google OAuth Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Navigate to **APIs & Services > Credentials**
4. Click **"Create Credentials"** → **"OAuth client ID"**
5. Choose **"Web application"**
6. Configure:
   - **Name**: OPT - OpenPenTest
   - **Authorized JavaScript origins**: `http://localhost:3000`
   - **Authorized redirect URIs**: `http://localhost:3000/api/auth/callback/google`

7. Copy the **Client ID** and **Client Secret**

### 2. Update Environment Variables

Edit `/frontend/.env.local`:

```bash
# Google OAuth Configuration
GOOGLE_CLIENT_ID=your-actual-client-id-here.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-actual-client-secret-here
```

### 3. Test the Integration

1. Restart the frontend:
```bash
cd /Users/saloaun/vulnerabilidades/frontend
npm run dev
```

2. Visit `http://localhost:3000/auth/login`
3. Click "Continue with Google"
4. Authorize with your Google account
5. You'll be logged in automatically

## ✅ Features Implemented

**What it does:**
- New users are automatically created on first Google login
- Existing users can link their Google account
- No password required (OAuth handles authentication)
- Logged in audit logs as `google_oauth`
- New Google users get:
  - Role: USER
  - maxScansPerDay: 5
  - AI: Disabled (admin must enable)
  - isActive: true

**Security:**
- Google ID stored in `googleId` column (unique)
- Password field is NULL for OAuth users
- Standard audit logging applies
- User can't login with password if account is OAuth-only

## Backend Changes Made

1. Added `googleId` column to User table
2. Created `/auth/google-login` endpoint
3. Updated NextAuth configuration with Google provider
4. Modified callbacks to handle OAuth sign-in

## Frontend Changes Made

1. Added Google OAuth provider to NextAuth config
2. Added "Continue with Google" button on login page
3. Implemented signIn callback for Google authentication
