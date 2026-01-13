'use client'

import { useState, useEffect, useRef } from 'react'
import { signIn } from 'next-auth/react'
import { useRouter, useSearchParams } from 'next/navigation'
import Link from 'next/link'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Shield, Lock, ShieldCheck } from 'lucide-react'

const BACKEND_API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export default function LoginPage() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [mousePosition, setMousePosition] = useState({ x: 0, y: 0 })
  const [showPendingMessage, setShowPendingMessage] = useState(false)
  
  // 2FA state
  const [requires2FA, setRequires2FA] = useState(false)
  const [twoFactorCode, setTwoFactorCode] = useState('')
  const [tempCredentials, setTempCredentials] = useState<{email: string, password: string} | null>(null)

  useEffect(() => {
    // Check if user just registered
    const pending = searchParams?.get('pending')
    if (pending === 'true') {
      setShowPendingMessage(true)
    }
  }, [searchParams])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    canvas.width = window.innerWidth
    canvas.height = window.innerHeight

    const nodes: { x: number; y: number; vx: number; vy: number }[] = []
    const nodeCount = 120

    for (let i = 0; i < nodeCount; i++) {
      nodes.push({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        vx: (Math.random() - 0.5) * 0.5,
        vy: (Math.random() - 0.5) * 0.5,
      })
    }

    const animate = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height)

      nodes.forEach((node) => {
        node.x += node.vx
        node.y += node.vy

        if (node.x < 0 || node.x > canvas.width) node.vx *= -1
        if (node.y < 0 || node.y > canvas.height) node.vy *= -1

        ctx.beginPath()
        ctx.arc(node.x, node.y, 3, 0, Math.PI * 2)
        ctx.fillStyle = 'rgba(0, 255, 0, 0.8)'
        ctx.shadowBlur = 10
        ctx.shadowColor = 'rgba(0, 255, 0, 0.6)'
        ctx.fill()
        ctx.shadowBlur = 0
      })

      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const dx = nodes[i].x - nodes[j].x
          const dy = nodes[i].y - nodes[j].y
          const distance = Math.sqrt(dx * dx + dy * dy)

          if (distance < 200) {
            ctx.beginPath()
            ctx.moveTo(nodes[i].x, nodes[i].y)
            ctx.lineTo(nodes[j].x, nodes[j].y)
            ctx.strokeStyle = `rgba(0, 255, 0, ${0.4 * (1 - distance / 200)})`
            ctx.lineWidth = 1.5
            ctx.stroke()
          }
        }
      }

      requestAnimationFrame(animate)
    }

    animate()
    
    const handleMouseMove = (e: MouseEvent) => {
      setMousePosition({
        x: (e.clientX / window.innerWidth) * 100,
        y: (e.clientY / window.innerHeight) * 100,
      })
    }

    const handleResize = () => {
      canvas.width = window.innerWidth
      canvas.height = window.innerHeight
    }

    window.addEventListener('mousemove', handleMouseMove)
    window.addEventListener('resize', handleResize)
    return () => {
      window.removeEventListener('mousemove', handleMouseMove)
      window.removeEventListener('resize', handleResize)
    }
  }, [])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setIsLoading(true)

    try {
      // First, check if user exists and requires 2FA
      const checkResponse = await fetch(`${BACKEND_API_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      })

      if (!checkResponse.ok) {
        const errorData = await checkResponse.json().catch(() => ({}))
        if (checkResponse.status === 403 && errorData.detail?.includes('deactivated')) {
          setError('Your account is pending admin approval or has been deactivated. Please contact an administrator.')
        } else {
          setError('Invalid email or password')
        }
        setIsLoading(false)
        return
      }

      const data = await checkResponse.json()
      
      // Check if user requires 2FA
      if (data.user.requires2FA) {
        // Store credentials temporarily and show 2FA input
        setTempCredentials({ email, password })
        setRequires2FA(true)
        setIsLoading(false)
        return
      }

      // If no 2FA required, proceed with normal login
      const result = await signIn('credentials', {
        email,
        password,
        redirect: false,
      })

      if (result?.error) {
        setError('Invalid email or password')
      } else {
        router.push('/dashboard')
      }
    } catch (err) {
      setError('An error occurred. Please try again.')
    } finally {
      setIsLoading(false)
    }
  }

  const handle2FASubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setIsLoading(true)

    try {
      if (!tempCredentials) {
        setError('Session expired. Please login again.')
        setRequires2FA(false)
        setIsLoading(false)
        return
      }

      // Send login request with 2FA code
      const loginResponse = await fetch(`${BACKEND_API_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: tempCredentials.email,
          password: tempCredentials.password,
          twoFactorCode: twoFactorCode,
        }),
      })

      if (!loginResponse.ok) {
        const errorData = await loginResponse.json()
        setError(errorData.detail || 'Invalid verification code')
        setIsLoading(false)
        return
      }

      const data = await loginResponse.json()
      
      // Check if we received a temporary token
      if (!data.tempToken) {
        setError('Authentication failed. Please try again.')
        setIsLoading(false)
        return
      }

      // Use the temporary token to authenticate with NextAuth
      const result = await signIn('credentials', {
        tempToken: data.tempToken,
        redirect: false,
      })

      if (result?.error) {
        setError('Authentication failed')
      } else {
        // If successful, redirect to dashboard
        router.push('/dashboard')
      }
    } catch (err) {
      setError('An error occurred. Please try again.')
    } finally {
      setIsLoading(false)
    }
  }

  const handleBack = () => {
    setRequires2FA(false)
    setTwoFactorCode('')
    setTempCredentials(null)
    setError('')
  }

  return (
    <div className="relative min-h-screen flex flex-col items-center justify-center overflow-hidden bg-black p-4">
      {/* Animated Network Canvas */}
      <canvas
        ref={canvasRef}
        className="absolute inset-0 opacity-60"
      />

      {/* Interactive Mouse-Tracking Background */}
      <div 
        className="absolute inset-0 opacity-40 transition-all duration-300 ease-out pointer-events-none"
        style={{
          background: `radial-gradient(circle at ${mousePosition.x}% ${mousePosition.y}%, rgba(0, 255, 0, 0.15) 0%, transparent 50%)`,
        }}
      />

      {/* Glowing Border Effect */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute top-0 left-0 w-full h-[1px] bg-gradient-to-r from-transparent via-green-500/50 to-transparent" />
        <div className="absolute bottom-0 left-0 w-full h-[1px] bg-gradient-to-r from-transparent via-cyan-500/50 to-transparent" />
        <div className="absolute top-0 left-0 w-[1px] h-full bg-gradient-to-b from-transparent via-green-500/30 to-transparent" />
        <div className="absolute top-0 right-0 w-[1px] h-full bg-gradient-to-b from-transparent via-cyan-500/30 to-transparent" />
      </div>

      {/* Corner Accents */}
      <div className="absolute top-0 left-0 w-20 h-20 border-l-2 border-t-2 border-green-500/30 pointer-events-none" />
      <div className="absolute top-0 right-0 w-20 h-20 border-r-2 border-t-2 border-cyan-500/30 pointer-events-none" />
      <div className="absolute bottom-0 left-0 w-20 h-20 border-l-2 border-b-2 border-cyan-500/30 pointer-events-none" />
      <div className="absolute bottom-0 right-0 w-20 h-20 border-r-2 border-b-2 border-green-500/30 pointer-events-none" />

      <Card className="w-full max-w-md bg-gray-900/90 border-gray-800 backdrop-blur-sm relative z-10">
        <CardHeader className="space-y-1">
          <div className="flex items-center justify-center mb-4">
            <div className="w-16 h-16 rounded-full bg-gradient-to-br from-green-400 to-cyan-600 flex items-center justify-center">
              {requires2FA ? <ShieldCheck className="h-8 w-8 text-white" /> : <Shield className="h-8 w-8 text-white" />}
            </div>
          </div>
          <CardTitle className="text-2xl text-center bg-clip-text text-transparent bg-gradient-to-r from-green-400 to-cyan-400">
            OpenPenTest
          </CardTitle>
          <CardDescription className="text-center text-gray-400">
            {requires2FA ? 'Enter your 2FA code' : 'Sign in to your account to continue'}
          </CardDescription>
        </CardHeader>
        
        {!requires2FA ? (
          <form onSubmit={handleSubmit}>
            <CardContent className="space-y-4">
              {showPendingMessage && (
                <div className="bg-cyan-900/30 border border-cyan-500/50 text-cyan-200 px-4 py-3 rounded backdrop-blur-sm">
                  <p className="text-sm font-medium">✅ Account Created Successfully!</p>
                  <p className="text-xs mt-1">Your account is pending admin approval. You'll receive an email once approved.</p>
                </div>
              )}
              {error && (
                <div className="bg-red-900/50 border border-red-500/50 text-red-200 px-4 py-3 rounded backdrop-blur-sm">
                  {error}
                </div>
              )}
              <div className="space-y-2">
                <Label htmlFor="email" className="text-gray-300">Email or Username</Label>
                <Input
                  id="email"
                  type="text"
                  placeholder="you@example.com or username"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  disabled={isLoading}
                  className="bg-gray-800/50 border-gray-700 text-gray-100 placeholder:text-gray-500"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="password" className="text-gray-300">Password</Label>
                <Input
                  id="password"
                  type="password"
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  disabled={isLoading}
                  className="bg-gray-800/50 border-gray-700 text-gray-100 placeholder:text-gray-500"
                />
              </div>
            </CardContent>
            <CardFooter className="flex flex-col space-y-4">
              <Button
                type="submit"
                className="w-full bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white font-semibold"
                disabled={isLoading}
              >
                <Lock className="w-4 h-4 mr-2" />
                {isLoading ? 'Signing in...' : 'Sign in'}
              </Button>
              
              <div className="relative">
                <div className="absolute inset-0 flex items-center">
                  <span className="w-full border-t border-gray-700" />
                </div>
                <div className="relative flex justify-center text-xs uppercase">
                  <span className="bg-gray-900 px-2 text-gray-400">Or continue with</span>
                </div>
              </div>

              <Button
                type="button"
                variant="outline"
                className="w-full bg-white text-gray-700 font-medium border-2 border-gray-300 hover:bg-white hover:border-blue-500 hover:shadow-md transition-all hover:text-gray-700"
                onClick={() => signIn('google', { callbackUrl: '/dashboard' })}
                disabled={isLoading}
              >
                <svg className="w-5 h-5 mr-2" viewBox="0 0 24 24">
                  <path
                    fill="#4285F4"
                    d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                  />
                  <path
                    fill="#34A853"
                    d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                  />
                  <path
                    fill="#FBBC05"
                    d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
                  />
                  <path
                    fill="#EA4335"
                    d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
                  />
                </svg>
                Sign in with Google
              </Button>
              
              <p className="text-sm text-center text-gray-400">
                Don&apos;t have an account?{' '}
                <Link
                  href="/auth/register"
                  className="text-cyan-400 hover:text-cyan-300 hover:underline font-semibold"
                >
                  Sign up
                </Link>
              </p>
            </CardFooter>
          </form>
        ) : (
          <form onSubmit={handle2FASubmit}>
            <CardContent className="space-y-4">
              {error && (
                <div className="bg-red-900/50 border border-red-500/50 text-red-200 px-4 py-3 rounded backdrop-blur-sm">
                  {error}
                </div>
              )}
              <div className="bg-cyan-900/30 border border-cyan-500/50 text-cyan-200 px-4 py-3 rounded backdrop-blur-sm">
                <p className="text-sm">
                  Two-factor authentication is enabled for your account. Enter the 6-digit code from your authenticator app.
                </p>
              </div>
              <div className="space-y-2">
                <Label htmlFor="twoFactorCode" className="text-gray-300">Authentication Code</Label>
                <Input
                  id="twoFactorCode"
                  type="text"
                  placeholder="000000"
                  value={twoFactorCode}
                  onChange={(e) => setTwoFactorCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                  required
                  disabled={isLoading}
                  maxLength={6}
                  className="bg-gray-800/50 border-gray-700 text-gray-100 placeholder:text-gray-500 text-center text-2xl tracking-widest"
                  autoFocus
                />
              </div>
            </CardContent>
            <CardFooter className="flex flex-col space-y-4">
              <Button
                type="submit"
                className="w-full bg-gradient-to-r from-green-600 to-green-500 hover:from-green-700 hover:to-green-600 text-white font-semibold"
                disabled={isLoading || twoFactorCode.length !== 6}
              >
                <ShieldCheck className="w-4 h-4 mr-2" />
                {isLoading ? 'Verifying...' : 'Verify Code'}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={handleBack}
                disabled={isLoading}
                className="w-full bg-gray-800/50 border-gray-700 text-gray-300 hover:bg-gray-700/50"
              >
                Back to Login
              </Button>
            </CardFooter>
          </form>
        )}
      </Card>

      {/* Footer */}
      <footer className="mt-8 text-center text-gray-500 text-sm font-mono z-10">
        <p>© 2026 Saloaun. All rights reserved.</p>
      </footer>
    </div>
  )
}
