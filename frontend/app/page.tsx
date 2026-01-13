'use client'

import Link from 'next/link'
import { useEffect, useState, useRef } from 'react'
import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import { Shield, Lock, Terminal, Zap, Eye, Bug } from 'lucide-react'

export default function Home() {
  const { data: session, status } = useSession()
  const router = useRouter()
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [mousePosition, setMousePosition] = useState({ x: 0, y: 0 })

  // Redirect to dashboard if already authenticated
  useEffect(() => {
    if (status === 'authenticated') {
      router.push('/dashboard')
    }
  }, [status, router])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    // Set initial size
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

    // Start animation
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

  return (
    <main className="relative flex min-h-screen flex-col items-center justify-center p-6 md:p-12 overflow-hidden bg-black">
      {/* Animated Network Canvas - Always mounted */}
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

      {/* Floating Security Icons */}
      <div className="absolute inset-0 pointer-events-none z-[1]">
        <Shield className="absolute top-20 left-[10%] w-8 h-8 text-green-500/20 animate-pulse" />
        <Lock className="absolute top-40 right-[15%] w-6 h-6 text-cyan-500/20 animate-pulse delay-100" />
        <Terminal className="absolute bottom-40 left-[20%] w-7 h-7 text-green-400/20 animate-pulse delay-200" />
        <Bug className="absolute bottom-20 right-[25%] w-6 h-6 text-red-500/20 animate-pulse delay-300" />
        <Eye className="absolute top-[60%] right-[10%] w-8 h-8 text-blue-500/20 animate-pulse delay-150" />
        <Zap className="absolute top-[30%] left-[85%] w-6 h-6 text-yellow-500/20 animate-pulse delay-250" />
      </div>

      {/* Loading Overlay */}
      {status === 'loading' && (
        <div className="absolute inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
          <div className="text-center">
            <div className="inline-block h-12 w-12 animate-spin rounded-full border-4 border-solid border-green-500 border-r-transparent"></div>
            <p className="mt-4 text-green-500">Loading...</p>
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className={`relative z-10 text-center space-y-6 max-w-5xl transition-opacity duration-300 ${status === 'loading' ? 'opacity-0' : 'opacity-100'}`}>
        {/* Logo/Badge */}
        <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full border border-green-500/30 bg-green-500/5 backdrop-blur-sm">
          <Shield className="w-4 h-4 text-green-400" />
          <span className="text-sm font-mono text-green-400">ENTERPRISE SECURITY PLATFORM</span>
        </div>

        {/* Title with Glowing Effect */}
        <h1 className="text-5xl md:text-7xl font-bold tracking-tight">
          <span className="bg-clip-text text-transparent bg-gradient-to-r from-green-400 via-cyan-400 to-green-400 animate-gradient-x">
            OpenPenTest
          </span>
        </h1>

        {/* Subtitle */}
        <p className="text-xl md:text-2xl text-gray-300 max-w-3xl mx-auto">
          Comprehensive <span className="text-green-400 font-semibold">web security testing</span> with{' '}
          <span className="text-cyan-400 font-semibold">AI-powered analysis</span>
        </p>

        {/* Features */}
        <div className="flex flex-wrap justify-center gap-3 text-sm text-gray-400 font-mono">
          <div className="px-3 py-1 rounded border border-gray-700 bg-gray-900/50 backdrop-blur-sm">
            <Terminal className="inline w-3 h-3 mr-1" />
            11 scanning phases
          </div>
          <div className="px-3 py-1 rounded border border-gray-700 bg-gray-900/50 backdrop-blur-sm">
            <Eye className="inline w-3 h-3 mr-1" />
            Multi-AI support
          </div>
        </div>

        {/* CTA Buttons */}
        <div className="flex flex-col sm:flex-row gap-4 justify-center pt-6">
          <Link
            href="/auth/login"
            className="group px-8 py-4 bg-gradient-to-r from-green-600 to-green-500 text-white font-semibold rounded-lg hover:shadow-lg hover:shadow-green-500/50 transition-all duration-300 hover:scale-105"
          >
            <span className="flex items-center gap-2">
              <Lock className="w-5 h-5 group-hover:rotate-12 transition-transform" />
              Sign In
            </span>
          </Link>
          <Link
            href="/auth/register"
            className="group px-6 py-3 border-2 border-green-500/50 text-green-400 font-semibold rounded-lg hover:bg-green-500/10 hover:border-green-400 transition-all duration-300 hover:scale-105"
          >
            <span className="flex items-center gap-2">
              <Shield className="w-4 h-4 group-hover:scale-110 transition-transform" />
              Get Started
            </span>
          </Link>
        </div>

        {/* AI Providers Grid */}
        <div className="pt-12 grid grid-cols-3 gap-4 text-sm">
          <div className="group p-4 rounded-xl border border-gray-800 bg-gradient-to-br from-gray-900/50 to-gray-900/30 backdrop-blur-sm hover:border-green-500/50 transition-all duration-300 hover:shadow-lg hover:shadow-green-500/10">
            <div className="flex items-center gap-2 justify-center">
              <div className="w-10 h-10 rounded-full bg-gradient-to-br from-green-400 to-emerald-600 flex items-center justify-center text-white font-bold text-lg">
                O
              </div>
              <div className="font-bold text-xl text-green-400">OpenAI</div>
            </div>
          </div>

          <div className="group p-4 rounded-xl border border-gray-800 bg-gradient-to-br from-gray-900/50 to-gray-900/30 backdrop-blur-sm hover:border-purple-500/50 transition-all duration-300 hover:shadow-lg hover:shadow-purple-500/10">
            <div className="flex items-center gap-2 justify-center">
              <div className="w-10 h-10 rounded-full bg-gradient-to-br from-purple-400 to-pink-600 flex items-center justify-center text-white font-bold text-lg">
                C
              </div>
              <div className="font-bold text-xl text-purple-400">Claude</div>
            </div>
          </div>

          <div className="group p-4 rounded-xl border border-gray-800 bg-gradient-to-br from-gray-900/50 to-gray-900/30 backdrop-blur-sm hover:border-blue-500/50 transition-all duration-300 hover:shadow-lg hover:shadow-blue-500/10">
            <div className="flex items-center gap-2 justify-center">
              <div className="w-10 h-10 rounded-full bg-gradient-to-br from-blue-400 to-cyan-600 flex items-center justify-center text-white font-bold text-lg">
                G
              </div>
              <div className="font-bold text-xl text-blue-400">Gemini</div>
            </div>
          </div>
        </div>

        {/* Security Notice */}
        <div className="pt-4 text-xs text-gray-600 font-mono">
          <Lock className="inline w-3 h-3 mr-1" />
          Enterprise-grade security • Encrypted API keys • OWASP compliant
        </div>
      </div>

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
      
      {/* Footer */}
      <footer className="absolute bottom-4 left-0 right-0 text-center text-gray-500 text-sm font-mono z-10">
        <p>© 2026 Saloaun. All rights reserved.</p>
      </footer>
      
      <style jsx>{`
        @keyframes gradient-x {
          0%, 100% {
            background-position: 0% 50%;
          }
          50% {
            background-position: 100% 50%;
          }
        }
        
        .animate-gradient-x {
          background-size: 200% 200%;
          animation: gradient-x 3s ease infinite;
        }
        
        .delay-100 {
          animation-delay: 0.1s;
        }
        .delay-150 {
          animation-delay: 0.15s;
        }
        .delay-200 {
          animation-delay: 0.2s;
        }
        .delay-250 {
          animation-delay: 0.25s;
        }
        .delay-300 {
          animation-delay: 0.3s;
        }
      `}</style>
    </main>
  )
}
