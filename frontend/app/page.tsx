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

    canvas.width = window.innerWidth
    canvas.height = window.innerHeight

    const nodes: { x: number; y: number; vx: number; vy: number }[] = []
    const nodeCount = 60

    // Create nodes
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

      // Update and draw nodes
      nodes.forEach((node) => {
        node.x += node.vx
        node.y += node.vy

        if (node.x < 0 || node.x > canvas.width) node.vx *= -1
        if (node.y < 0 || node.y > canvas.height) node.vy *= -1

        // Draw node
        ctx.beginPath()
        ctx.arc(node.x, node.y, 2, 0, Math.PI * 2)
        ctx.fillStyle = 'rgba(0, 255, 0, 0.5)'
        ctx.fill()
      })

      // Draw connections
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const dx = nodes[i].x - nodes[j].x
          const dy = nodes[i].y - nodes[j].y
          const distance = Math.sqrt(dx * dx + dy * dy)

          if (distance < 150) {
            ctx.beginPath()
            ctx.moveTo(nodes[i].x, nodes[i].y)
            ctx.lineTo(nodes[j].x, nodes[j].y)
            ctx.strokeStyle = `rgba(0, 255, 0, ${0.2 * (1 - distance / 150)})`
            ctx.lineWidth = 1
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

  // Show loading state while checking authentication
  if (status === 'loading') {
    return (
      <main className="flex min-h-screen items-center justify-center bg-black">
        <div className="text-center">
          <div className="inline-block h-12 w-12 animate-spin rounded-full border-4 border-solid border-green-500 border-r-transparent"></div>
          <p className="mt-4 text-green-500">Loading...</p>
        </div>
      </main>
    )
  }

  return (
    <main className="relative flex min-h-screen flex-col items-center justify-center p-6 md:p-24 overflow-hidden bg-black">
      {/* Animated Network Canvas */}
      <canvas
        ref={canvasRef}
        className="absolute inset-0 opacity-30"
      />

      {/* Interactive Mouse-Tracking Background */}
      <div 
        className="absolute inset-0 opacity-30 transition-all duration-300 ease-out pointer-events-none"
        style={{
          background: `radial-gradient(circle at ${mousePosition.x}% ${mousePosition.y}%, rgba(0, 255, 0, 0.15) 0%, transparent 50%)`,
        }}
      />
      <div 
        className="absolute inset-0 opacity-20 transition-all duration-500 ease-out pointer-events-none"
        style={{
          background: `radial-gradient(circle at ${100 - mousePosition.x}% ${100 - mousePosition.y}%, rgba(0, 200, 255, 0.1) 0%, transparent 60%)`,
        }}
      />

      {/* Floating Security Icons */}
      <div className="absolute inset-0 pointer-events-none">
        <Shield className="absolute top-20 left-[10%] w-8 h-8 text-green-500/20 animate-pulse" />
        <Lock className="absolute top-40 right-[15%] w-6 h-6 text-cyan-500/20 animate-pulse delay-100" />
        <Terminal className="absolute bottom-40 left-[20%] w-7 h-7 text-green-400/20 animate-pulse delay-200" />
        <Bug className="absolute bottom-20 right-[25%] w-6 h-6 text-red-500/20 animate-pulse delay-300" />
        <Eye className="absolute top-[60%] right-[10%] w-8 h-8 text-blue-500/20 animate-pulse delay-150" />
        <Zap className="absolute top-[30%] left-[85%] w-6 h-6 text-yellow-500/20 animate-pulse delay-250" />
      </div>

      {/* Main Content */}
      <div className="relative z-10 text-center space-y-8 max-w-5xl">
        {/* Logo/Badge */}
        <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full border border-green-500/30 bg-green-500/5 backdrop-blur-sm">
          <Shield className="w-4 h-4 text-green-400" />
          <span className="text-sm font-mono text-green-400">ENTERPRISE SECURITY PLATFORM</span>
        </div>

        {/* Title with Glowing Effect */}
        <h1 className="text-5xl md:text-7xl font-bold tracking-tight">
          <span className="bg-clip-text text-transparent bg-gradient-to-r from-green-400 via-cyan-400 to-green-400 animate-gradient-x">
            OPT - OpenPenTest
          </span>
        </h1>

        {/* Subtitle */}
        <p className="text-xl md:text-2xl text-gray-300 max-w-3xl mx-auto leading-relaxed">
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
            <Zap className="inline w-3 h-3 mr-1" />
            Nuclei integration
          </div>
          <div className="px-3 py-1 rounded border border-gray-700 bg-gray-900/50 backdrop-blur-sm">
            <Eye className="inline w-3 h-3 mr-1" />
            Multi-AI support
          </div>
        </div>

        {/* CTA Buttons */}
        <div className="flex flex-col sm:flex-row gap-4 justify-center pt-8">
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
            className="group px-8 py-4 border-2 border-green-500/50 text-green-400 font-semibold rounded-lg hover:bg-green-500/10 hover:border-green-400 transition-all duration-300 hover:scale-105"
          >
            <span className="flex items-center gap-2">
              <Shield className="w-5 h-5 group-hover:scale-110 transition-transform" />
              Get Started
            </span>
          </Link>
        </div>

        {/* AI Providers Grid */}
        <div className="pt-16 grid grid-cols-1 md:grid-cols-3 gap-6 text-sm">
          <div className="group p-6 rounded-xl border border-gray-800 bg-gradient-to-br from-gray-900/50 to-gray-900/30 backdrop-blur-sm hover:border-green-500/50 transition-all duration-300 hover:shadow-lg hover:shadow-green-500/10">
            <div className="flex items-center gap-3 mb-3">
              <div className="w-10 h-10 rounded-full bg-gradient-to-br from-green-400 to-emerald-600 flex items-center justify-center text-white font-bold text-lg">
                O
              </div>
              <div className="font-bold text-xl text-green-400">OpenAI</div>
            </div>
            <div className="text-gray-400 font-mono text-sm">GPT-4.5 • o1-preview</div>
          </div>

          <div className="group p-6 rounded-xl border border-gray-800 bg-gradient-to-br from-gray-900/50 to-gray-900/30 backdrop-blur-sm hover:border-purple-500/50 transition-all duration-300 hover:shadow-lg hover:shadow-purple-500/10">
            <div className="flex items-center gap-3 mb-3">
              <div className="w-10 h-10 rounded-full bg-gradient-to-br from-purple-400 to-pink-600 flex items-center justify-center text-white font-bold text-lg">
                C
              </div>
              <div className="font-bold text-xl text-purple-400">Claude</div>
            </div>
            <div className="text-gray-400 font-mono text-sm">Opus 4.5 • Sonnet 4.5</div>
          </div>

          <div className="group p-6 rounded-xl border border-gray-800 bg-gradient-to-br from-gray-900/50 to-gray-900/30 backdrop-blur-sm hover:border-blue-500/50 transition-all duration-300 hover:shadow-lg hover:shadow-blue-500/10">
            <div className="flex items-center gap-3 mb-3">
              <div className="w-10 h-10 rounded-full bg-gradient-to-br from-blue-400 to-cyan-600 flex items-center justify-center text-white font-bold text-lg">
                G
              </div>
              <div className="font-bold text-xl text-blue-400">Gemini</div>
            </div>
            <div className="text-gray-400 font-mono text-sm">
              2.5 Preview{' '}
              <span className="px-2 py-0.5 rounded bg-green-500/20 text-green-400 text-xs font-bold">
                FREE
              </span>
            </div>
          </div>
        </div>

        {/* Security Notice */}
        <div className="pt-8 text-xs text-gray-600 font-mono">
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
