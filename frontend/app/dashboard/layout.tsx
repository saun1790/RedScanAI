'use client'

import { useSession, signOut } from 'next-auth/react'
import { useRouter, usePathname } from 'next/navigation'
import { useEffect, useState } from 'react'
import { 
  Shield, 
  LayoutDashboard, 
  LogOut, 
  Users, 
  FileText, 
  Globe, 
  Calendar,
  Menu,
  X,
  ChevronRight,
  Moon,
  Sun,
  BookOpen,
  Wrench,
  Activity,
  GitBranch,
  Sparkles,
  Brain,
  Terminal
} from 'lucide-react'
import Link from 'next/link'
import { Button } from '@/components/ui/button'
import { Toaster } from 'sonner'
import { useTheme } from '@/contexts/ThemeContext'
import AnimatedBackground from '@/components/AnimatedBackground'

const navItems = [
  { href: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { href: '/dashboard/endpoints', icon: Globe, label: 'Endpoints' },
  { href: '/dashboard/ai-agents', icon: Brain, label: 'AI Agents', requiresAI: true }, // Only show if user has AI access
  { href: '/dashboard/schedule', icon: Calendar, label: 'Schedule' },
  { href: '/dashboard/reports', icon: FileText, label: 'Reports' },
]

const toolItems = [
  { href: '/dashboard/console', icon: Terminal, label: 'Console' },
]

const statusItems = [
  { href: '/dashboard/info/tools', icon: Wrench, label: 'Security Tools' },
  { href: '/dashboard/info/services', icon: Activity, label: 'Services' },
]

const adminItems = [
  { href: '/dashboard/users', icon: Users, label: 'Users' },
  { href: '/dashboard/ai-status', icon: Sparkles, label: 'AI Status' },
]

const infoItems = [
  { href: '/dashboard/info/guide', icon: BookOpen, label: 'User Guide' },
  { href: '/dashboard/info/architecture', icon: GitBranch, label: 'Architecture' },
]

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode
}) {
  const { data: session, status } = useSession()
  const router = useRouter()
  const pathname = usePathname()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const { theme, toggleTheme } = useTheme()

  useEffect(() => {
    if (status === 'unauthenticated') {
      router.push('/auth/login')
    }
  }, [status, router])

  // Close sidebar on route change (mobile)
  useEffect(() => {
    setSidebarOpen(false)
  }, [pathname])

  if (status === 'loading') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950">
        <div className="text-center">
          <Shield className="h-12 w-12 text-purple-600 dark:text-green-500 animate-pulse mx-auto mb-4" />
          <p className="text-slate-600 dark:text-slate-400">Loading...</p>
        </div>
      </div>
    )
  }

  if (!session) {
    return null
  }

  const isActive = (href: string) => {
    if (href === '/dashboard') {
      return pathname === '/dashboard'
    }
    return pathname.startsWith(href)
  }

  const isAdmin = session.user?.role === 'SUPER_ADMIN' || session.user?.role === 'ADMIN'
  const isSuperAdmin = session.user?.role === 'SUPER_ADMIN'
  const hasAIAccess = session.user?.canUseAI === true

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex transition-colors duration-200 relative">
      <AnimatedBackground />
      
      {/* Sidebar Overlay (Mobile) */}
      {sidebarOpen && (
        <div 
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside className={`
        fixed lg:static inset-y-0 left-0 z-50
        w-64 h-screen bg-slate-900 text-white
        transform transition-transform duration-200 ease-in-out
        ${sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}
        flex flex-col lg:sticky lg:top-0 overflow-hidden
      `}>
        {/* Logo */}
        <div className="h-14 flex items-center px-5 border-b border-slate-800 dark:border-slate-700">
          <Shield className={`h-7 w-7 ${theme === 'dark' ? 'text-green-500' : 'text-purple-500'}`} />
          <span className="ml-2.5 text-lg font-bold">OpenPenTest</span>
          <button 
            onClick={() => setSidebarOpen(false)}
            className="ml-auto lg:hidden p-1 hover:bg-slate-800 rounded"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Theme Toggle */}
        <div className="px-3 py-2 border-b border-slate-800 dark:border-slate-700">
          <button
            onClick={toggleTheme}
            className="w-full flex items-center justify-between px-3 py-1.5 rounded-lg text-sm font-medium text-slate-300 hover:bg-slate-800 hover:text-white transition-colors"
          >
            <span className="flex items-center">
              {theme === 'dark' ? (
                <>
                  <Moon className="h-4 w-4 mr-2 text-green-500" />
                  Dark Mode
                </>
              ) : (
                <>
                  <Sun className="h-4 w-4 mr-2 text-yellow-500" />
                  Light Mode
                </>
              )}
            </span>
            <div className={`w-9 h-5 rounded-full transition-colors ${theme === 'dark' ? 'bg-green-600' : 'bg-slate-600'}`}>
              <div className={`w-4 h-4 rounded-full bg-white mt-0.5 transition-transform ${theme === 'dark' ? 'ml-4' : 'ml-0.5'}`} />
            </div>
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-3 py-2 space-y-0.5 overflow-y-hidden">
          <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider px-2 mb-1">
            Main
          </div>
          {navItems
            .filter((item) => !item.requiresAI || hasAIAccess) // Filter out AI items if user doesn't have access
            .map((item) => {
              const Icon = item.icon
              const active = isActive(item.href)
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`
                    flex items-center px-3 py-2 rounded-lg text-sm font-medium
                    transition-colors duration-150
                    ${active
                      ? theme === 'dark' ? 'bg-green-600 text-white' : 'bg-purple-600 text-white'
                      : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                    }
                  `}
                >
                  <Icon className="h-[18px] w-[18px] mr-2.5" />
                  {item.label}
                  {active && <ChevronRight className="h-4 w-4 ml-auto" />}
                </Link>
              )
            })}

          {isAdmin && (
            <>
              <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider px-2 mt-4 mb-1">
                Administration
              </div>
              {/* Users - Only SUPER_ADMIN */}
              {isSuperAdmin && (
                <Link
                  href="/dashboard/users"
                  className={`
                    flex items-center px-3 py-2 rounded-lg text-sm font-medium
                    transition-colors duration-150
                    ${isActive('/dashboard/users')
                      ? theme === 'dark' ? 'bg-green-600 text-white' : 'bg-purple-600 text-white'
                      : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                    }
                  `}
                >
                  <Users className="h-[18px] w-[18px] mr-2.5" />
                  Users
                  {isActive('/dashboard/users') && <ChevronRight className="h-4 w-4 ml-auto" />}
                </Link>
              )}
              {/* AI Status - ADMIN and SUPER_ADMIN */}
              <Link
                href="/dashboard/ai-status"
                className={`
                  flex items-center px-3 py-2 rounded-lg text-sm font-medium
                  transition-colors duration-150
                  ${isActive('/dashboard/ai-status')
                    ? theme === 'dark' ? 'bg-green-600 text-white' : 'bg-purple-600 text-white'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                  }
                `}
              >
                <Sparkles className="h-[18px] w-[18px] mr-2.5" />
                AI Status
                {isActive('/dashboard/ai-status') && <ChevronRight className="h-4 w-4 ml-auto" />}
              </Link>
            </>
          )}

          <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider px-2 mt-4 mb-1">
            Tools
          </div>
          {toolItems.map((item) => {
            const Icon = item.icon
            const active = isActive(item.href)
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`
                  flex items-center px-3 py-2 rounded-lg text-sm font-medium
                  transition-colors duration-150
                  ${active 
                    ? theme === 'dark' ? 'bg-green-600 text-white' : 'bg-purple-600 text-white'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                  }
                `}
              >
                <Icon className="h-[18px] w-[18px] mr-2.5" />
                {item.label}
                {active && <ChevronRight className="h-4 w-4 ml-auto" />}
              </Link>
            )
          })}

          <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider px-2 mt-4 mb-1">
            Status
          </div>
          {statusItems.map((item) => {
            const Icon = item.icon
            const active = isActive(item.href)
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`
                  flex items-center px-3 py-2 rounded-lg text-sm font-medium
                  transition-colors duration-150
                  ${active 
                    ? theme === 'dark' ? 'bg-green-600 text-white' : 'bg-purple-600 text-white'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                  }
                `}
              >
                <Icon className="h-[18px] w-[18px] mr-2.5" />
                {item.label}
                {active && <ChevronRight className="h-4 w-4 ml-auto" />}
              </Link>
            )
          })}

          <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider px-2 mt-4 mb-1">
            Information
          </div>
          {infoItems.map((item) => {
            const Icon = item.icon
            const active = isActive(item.href)
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`
                  flex items-center px-3 py-2 rounded-lg text-sm font-medium
                  transition-colors duration-150
                  ${active 
                    ? theme === 'dark' ? 'bg-green-600 text-white' : 'bg-purple-600 text-white'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                  }
                `}
              >
                <Icon className="h-[18px] w-[18px] mr-2.5" />
                {item.label}
                {active && <ChevronRight className="h-4 w-4 ml-auto" />}
              </Link>
            )
          })}
        </nav>

        {/* User Section */}
        <div className="border-t border-slate-800 dark:border-slate-700 p-3">
          <Link 
            href="/dashboard/profile"
            className="flex items-center hover:bg-slate-800 dark:hover:bg-slate-700 rounded-lg p-1.5 -m-1.5 transition-colors"
          >
            <div className={`w-8 h-8 rounded-full ${theme === 'dark' ? 'bg-green-600' : 'bg-purple-600'} flex items-center justify-center text-white text-sm font-medium`}>
              {(session.user?.name?.[0] || session.user?.email?.[0] || 'U').toUpperCase()}
            </div>
            <div className="ml-2.5 flex-1 min-w-0">
              <p className="text-sm font-medium text-white truncate">
                {session.user?.name || 'User'}
              </p>
              <p className="text-xs text-slate-400 truncate">
                {session.user?.email}
              </p>
            </div>
          </Link>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => signOut({ callbackUrl: '/auth/login' })}
            className="w-full mt-2 text-slate-400 hover:text-white hover:bg-slate-800 justify-start h-8"
          >
            <LogOut className="h-4 w-4 mr-2" />
            Sign Out
          </Button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-h-screen">
        {/* Top Bar (Mobile) */}
        <header className="lg:hidden bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-700 h-16 flex items-center px-4 sticky top-0 z-30">
          <button
            onClick={() => setSidebarOpen(true)}
            className="p-2 rounded-md hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <Menu className="h-6 w-6 text-slate-600 dark:text-slate-300" />
          </button>
          <div className="flex items-center ml-4">
            <Shield className={`h-7 w-7 ${theme === 'dark' ? 'text-green-500' : 'text-purple-600'}`} />
            <span className="ml-2 text-lg font-bold text-slate-900 dark:text-white">OPT</span>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 p-6 lg:p-8 overflow-auto">
          <div className="max-w-7xl mx-auto">
            {children}
          </div>
        </main>
      </div>

      {/* Toast Notifications */}
      <Toaster position="top-right" richColors closeButton />
    </div>
  )
}
