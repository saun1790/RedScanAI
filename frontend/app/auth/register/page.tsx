'use client'

import { useState, useEffect, useRef } from 'react'
import { useRouter } from 'next/navigation'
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
import { Shield, UserPlus, Check, X, Loader2 } from 'lucide-react'

export default function RegisterPage() {
  const router = useRouter()
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [formData, setFormData] = useState({
    name: '',
    username: '',
    email: '',
    password: '',
    confirmPassword: '',
  })
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [mousePosition, setMousePosition] = useState({ x: 0, y: 0 })
  
  // Username validation state
  const [usernameStatus, setUsernameStatus] = useState<'idle' | 'checking' | 'available' | 'taken' | 'invalid'>('idle')
  const usernameCheckTimeout = useRef<NodeJS.Timeout | null>(null)
  
  // Email validation state
  const [emailStatus, setEmailStatus] = useState<'idle' | 'checking' | 'available' | 'taken' | 'invalid'>('idle')
  const emailCheckTimeout = useRef<NodeJS.Timeout | null>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    canvas.width = window.innerWidth
    canvas.height = window.innerHeight

    const nodes: { x: number; y: number; vx: number; vy: number }[] = []
    const nodeCount = 120

    // Create nodes
    for (let i = 0; i < nodeCount; i++) {
      nodes.push({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        vx: (Math.random() - 0.5) * 0.5,
        vy: (Math.random() - 0.5) * 0.5,
      })
    }

    let animationFrameId: number

    const animate = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height)

      // Update and draw nodes
      nodes.forEach((node) => {
        node.x += node.vx
        node.y += node.vy

        if (node.x < 0 || node.x > canvas.width) node.vx *= -1
        if (node.y < 0 || node.y > canvas.height) node.vy *= -1

        // Draw node with glow
        ctx.beginPath()
        ctx.arc(node.x, node.y, 3, 0, Math.PI * 2)
        ctx.fillStyle = 'rgba(0, 255, 0, 0.8)'
        ctx.shadowBlur = 10
        ctx.shadowColor = 'rgba(0, 255, 0, 0.6)'
        ctx.fill()
        ctx.shadowBlur = 0
      })

      // Draw connections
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

      animationFrameId = requestAnimationFrame(animate)
    }

    animationFrameId = requestAnimationFrame(animate)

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
      cancelAnimationFrame(animationFrameId)
      window.removeEventListener('mousemove', handleMouseMove)
      window.removeEventListener('resize', handleResize)
    }
  }, [])

  // Check username availability
  const checkUsernameAvailability = async (username: string) => {
    if (!username || username.length < 3) {
      setUsernameStatus('idle')
      return
    }
    
    // Validate format
    if (!/^[a-zA-Z0-9_-]{3,20}$/.test(username)) {
      setUsernameStatus('invalid')
      return
    }
    
    setUsernameStatus('checking')
    
    try {
      const response = await fetch(`/api/users/check-username?username=${encodeURIComponent(username)}`)
      if (response.ok) {
        const data = await response.json()
        setUsernameStatus(data.exists ? 'taken' : 'available')
      }
    } catch {
      setUsernameStatus('idle')
    }
  }

  // Check email availability
  const checkEmailAvailability = async (email: string) => {
    if (!email) {
      setEmailStatus('idle')
      return
    }
    
    // Validate email format
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
    if (!emailRegex.test(email)) {
      setEmailStatus('invalid')
      return
    }
    
    setEmailStatus('checking')
    
    try {
      const response = await fetch(`/api/users/check-email?email=${encodeURIComponent(email)}`)
      if (response.ok) {
        const data = await response.json()
        setEmailStatus(data.exists ? 'taken' : 'available')
      }
    } catch {
      setEmailStatus('idle')
    }
  }

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { id, value } = e.target
    setFormData({
      ...formData,
      [id]: value,
    })
    
    // Check username with debounce
    if (id === 'username') {
      if (usernameCheckTimeout.current) {
        clearTimeout(usernameCheckTimeout.current)
      }
      usernameCheckTimeout.current = setTimeout(() => {
        checkUsernameAvailability(value)
      }, 500)
    }
    
    // Check email with debounce
    if (id === 'email') {
      if (emailCheckTimeout.current) {
        clearTimeout(emailCheckTimeout.current)
      }
      emailCheckTimeout.current = setTimeout(() => {
        checkEmailAvailability(value)
      }, 500)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    
    // Check email before submitting
    if (emailStatus === 'taken') {
      setError('Email is already registered')
      return
    }
    
    if (emailStatus === 'invalid') {
      setError('Please enter a valid email address')
      return
    }
    
    // Check username before submitting
    if (formData.username && usernameStatus === 'taken') {
      setError('Username is already taken')
      return
    }
    
    if (formData.username && usernameStatus === 'invalid') {
      setError('Username format is invalid')
      return
    }
    
    // Validate name - only letters and spaces allowed
    if (!formData.name || formData.name.trim().length < 2) {
      setError('Full name is required (minimum 2 characters)')
      return
    }
    
    const nameRegex = /^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s'-]+$/
    if (!nameRegex.test(formData.name)) {
      setError('Name can only contain letters, spaces, hyphens and apostrophes')
      return
    }
    
    // Validate username is required
    if (!formData.username || formData.username.length < 3) {
      setError('Username is required (minimum 3 characters)')
      return
    }

    if (formData.password !== formData.confirmPassword) {
      setError('Passwords do not match')
      return
    }

    if (formData.password.length < 12) {
      setError('Password must be at least 12 characters')
      return
    }
    
    // Password strength validation
    const hasUpperCase = /[A-Z]/.test(formData.password)
    const hasLowerCase = /[a-z]/.test(formData.password)
    const hasNumbers = /\d/.test(formData.password)
    const hasSpecialChar = /[!@#$%^&*(),.?":{}|<>]/.test(formData.password)
    
    if (!hasUpperCase || !hasLowerCase || !hasNumbers || !hasSpecialChar) {
      setError('Password must contain uppercase, lowercase, numbers and special characters')
      return
    }

    setIsLoading(true)

    try {
      const response = await fetch('/api/auth/register', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          name: formData.name.trim(),
          username: formData.username,
          email: formData.email.toLowerCase().trim(),
          password: formData.password,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.error || 'Registration failed')
      }

      // Show success message and redirect
      router.push('/auth/login?registered=true&pending=true')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred')
    } finally {
      setIsLoading(false)
    }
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
        <div className="absolute top-0 left-0 w-full h-[1px] bg-gradient-to-r from-transparent via-cyan-500/50 to-transparent" />
        <div className="absolute bottom-0 left-0 w-full h-[1px] bg-gradient-to-r from-transparent via-green-500/50 to-transparent" />
        <div className="absolute top-0 left-0 w-[1px] h-full bg-gradient-to-b from-transparent via-cyan-500/30 to-transparent" />
        <div className="absolute top-0 right-0 w-[1px] h-full bg-gradient-to-b from-transparent via-green-500/30 to-transparent" />
      </div>

      {/* Corner Accents */}
      <div className="absolute top-0 left-0 w-20 h-20 border-l-2 border-t-2 border-cyan-500/30 pointer-events-none" />
      <div className="absolute top-0 right-0 w-20 h-20 border-r-2 border-t-2 border-green-500/30 pointer-events-none" />
      <div className="absolute bottom-0 left-0 w-20 h-20 border-l-2 border-b-2 border-green-500/30 pointer-events-none" />
      <div className="absolute bottom-0 right-0 w-20 h-20 border-r-2 border-b-2 border-cyan-500/30 pointer-events-none" />

      <Card className="w-full max-w-md bg-gray-900/90 border-gray-800 backdrop-blur-sm relative z-10">
        <CardHeader className="space-y-1">
          <div className="flex items-center justify-center mb-4">
            <div className="w-16 h-16 rounded-full bg-gradient-to-br from-cyan-400 to-green-600 flex items-center justify-center">
              <Shield className="h-8 w-8 text-white" />
            </div>
          </div>
          <CardTitle className="text-2xl text-center bg-clip-text text-transparent bg-gradient-to-r from-cyan-400 to-green-400">
            Create an account
          </CardTitle>
          <CardDescription className="text-center text-gray-400">
            Enter your information to get started
          </CardDescription>
        </CardHeader>
        <form onSubmit={handleSubmit}>
          <CardContent className="space-y-4">
            {error && (
              <div className="bg-red-900/50 border border-red-500/50 text-red-200 px-4 py-3 rounded backdrop-blur-sm">
                {error}
              </div>
            )}
            <div className="space-y-2">
              <Label htmlFor="name" className="text-gray-300">Full Name</Label>
              <Input
                id="name"
                type="text"
                placeholder="John Doe"
                value={formData.name}
                onChange={handleChange}
                required
                disabled={isLoading}
                className={`bg-gray-800/50 border-gray-700 text-gray-100 placeholder:text-gray-500 ${
                  formData.name && !/^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s'-]+$/.test(formData.name) ? 'border-red-500' : 
                  formData.name && formData.name.length >= 2 ? 'border-green-500' : ''
                }`}
              />
              {formData.name && !/^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s'-]+$/.test(formData.name) && (
                <p className="text-xs text-red-400">Name can only contain letters, spaces, hyphens and apostrophes</p>
              )}
            </div>
            <div className="space-y-2">
              <Label htmlFor="username" className="text-gray-300">
                Username
              </Label>
              <div className="relative">
                <Input
                  id="username"
                  type="text"
                  placeholder="johndoe"
                  value={formData.username}
                  onChange={handleChange}
                  disabled={isLoading}
                  className={`bg-gray-800/50 border-gray-700 text-gray-100 placeholder:text-gray-500 pr-10 ${
                    usernameStatus === 'taken' || usernameStatus === 'invalid' ? 'border-red-500' : 
                    usernameStatus === 'available' ? 'border-green-500' : ''
                  }`}
                />
                {formData.username && formData.username.length >= 3 && (
                  <div className="absolute right-3 top-1/2 -translate-y-1/2">
                    {usernameStatus === 'checking' && (
                      <Loader2 className="h-4 w-4 animate-spin text-gray-400" />
                    )}
                    {usernameStatus === 'available' && (
                      <Check className="h-4 w-4 text-green-500" />
                    )}
                    {(usernameStatus === 'taken' || usernameStatus === 'invalid') && (
                      <X className="h-4 w-4 text-red-500" />
                    )}
                  </div>
                )}
              </div>
              {usernameStatus === 'taken' && (
                <p className="text-xs text-red-400">Username is already taken</p>
              )}
              {usernameStatus === 'invalid' && (
                <p className="text-xs text-red-400">Invalid format: 3-20 chars, letters, numbers, _ or -</p>
              )}
              {usernameStatus === 'available' && (
                <p className="text-xs text-green-400">Username is available!</p>
              )}
              {usernameStatus === 'idle' && (
                <p className="text-xs text-gray-500">Min 3 characters. Letters, numbers, _ and - only</p>
              )}
            </div>
            <div className="space-y-2">
              <Label htmlFor="email" className="text-gray-300">Email</Label>
              <div className="relative">
                <Input
                  id="email"
                  type="email"
                  placeholder="you@example.com"
                  value={formData.email}
                  onChange={handleChange}
                  required
                  disabled={isLoading}
                  className={`bg-gray-800/50 border-gray-700 text-gray-100 placeholder:text-gray-500 pr-10 ${
                    emailStatus === 'taken' || emailStatus === 'invalid' ? 'border-red-500' : 
                    emailStatus === 'available' ? 'border-green-500' : ''
                  }`}
                />
                {formData.email && formData.email.includes('@') && (
                  <div className="absolute right-3 top-1/2 -translate-y-1/2">
                    {emailStatus === 'checking' && (
                      <Loader2 className="h-4 w-4 animate-spin text-gray-400" />
                    )}
                    {emailStatus === 'available' && (
                      <Check className="h-4 w-4 text-green-500" />
                    )}
                    {(emailStatus === 'taken' || emailStatus === 'invalid') && (
                      <X className="h-4 w-4 text-red-500" />
                    )}
                  </div>
                )}
              </div>
              {emailStatus === 'taken' && (
                <p className="text-xs text-red-400">Email is already registered</p>
              )}
              {emailStatus === 'invalid' && (
                <p className="text-xs text-red-400">Please enter a valid email address</p>
              )}
              {emailStatus === 'available' && (
                <p className="text-xs text-green-400">Email is available!</p>
              )}
            </div>
            <div className="space-y-2">
              <Label htmlFor="password" className="text-gray-300">Password</Label>
              <Input
                id="password"
                type="password"
                placeholder="••••••••••••"
                value={formData.password}
                onChange={handleChange}
                required
                disabled={isLoading}
                className={`bg-gray-800/50 border-gray-700 text-gray-100 placeholder:text-gray-500 ${
                  formData.password && formData.password.length < 12 ? 'border-red-500' : 
                  formData.password && formData.password.length >= 12 ? 'border-green-500' : ''
                }`}
              />
              <div className="text-xs space-y-1">
                <p className={formData.password.length >= 12 ? 'text-green-400' : 'text-gray-500'}>
                  • Minimum 12 characters {formData.password.length > 0 && `(${formData.password.length}/12)`}
                </p>
                <p className={/[A-Z]/.test(formData.password) ? 'text-green-400' : 'text-gray-500'}>
                  • At least one uppercase letter
                </p>
                <p className={/[a-z]/.test(formData.password) ? 'text-green-400' : 'text-gray-500'}>
                  • At least one lowercase letter
                </p>
                <p className={/\d/.test(formData.password) ? 'text-green-400' : 'text-gray-500'}>
                  • At least one number
                </p>
                <p className={/[!@#$%^&*(),.?":{}|<>]/.test(formData.password) ? 'text-green-400' : 'text-gray-500'}>
                  • At least one special character (!@#$%^&*...)
                </p>
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="confirmPassword" className="text-gray-300">Confirm Password</Label>
              <Input
                id="confirmPassword"
                type="password"
                placeholder="••••••••••••"
                value={formData.confirmPassword}
                onChange={handleChange}
                required
                disabled={isLoading}
                className={`bg-gray-800/50 border-gray-700 text-gray-100 placeholder:text-gray-500 ${
                  formData.confirmPassword && formData.password && formData.confirmPassword !== formData.password
                    ? 'border-red-500'
                    : formData.confirmPassword && formData.password && formData.confirmPassword === formData.password
                    ? 'border-green-500'
                    : ''
                }`}
              />
              {formData.confirmPassword && formData.password && formData.confirmPassword !== formData.password && (
                <p className="text-xs text-red-400">❌ Passwords do not match</p>
              )}
              {formData.confirmPassword && formData.password && formData.confirmPassword === formData.password && (
                <p className="text-xs text-green-400">✅ Passwords match</p>
              )}
            </div>
          </CardContent>
          <CardFooter className="flex flex-col space-y-4">
            <Button
              type="submit"
              className="w-full bg-gradient-to-r from-cyan-600 to-cyan-500 hover:from-cyan-700 hover:to-cyan-600 text-white font-semibold"
              disabled={isLoading}
            >
              <UserPlus className="w-4 h-4 mr-2" />
              {isLoading ? 'Creating account...' : 'Create account'}
            </Button>
            <p className="text-sm text-center text-gray-400">
              Already have an account?{' '}
              <Link
                href="/auth/login"
                className="text-green-400 hover:text-green-300 hover:underline font-semibold"
              >
                Sign in
              </Link>
            </p>
          </CardFooter>
        </form>
      </Card>

      {/* Footer */}
      <footer className="mt-8 text-center text-gray-500 text-sm font-mono z-10">
        <p>© 2026 Saloaun. All rights reserved.</p>
      </footer>
    </div>
  )
}
