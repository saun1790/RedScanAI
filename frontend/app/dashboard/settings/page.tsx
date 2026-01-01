'use client'

import { useSession } from 'next-auth/react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Settings as SettingsIcon, User, AlertCircle } from 'lucide-react'

export default function SettingsPage() {
  const { data: session, status } = useSession()

  if (status === 'loading') {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 dark:border-green-400 mx-auto"></div>
          <p className="text-slate-600 dark:text-slate-400 mt-4">Loading...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6 max-w-4xl">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold text-slate-900 dark:text-white">Settings</h1>
        <p className="text-slate-600 dark:text-slate-400 mt-1">
          User preferences and account information
        </p>
      </div>

      {/* User Info Card */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <User className="h-5 w-5 mr-2 text-purple-600 dark:text-green-400" />
            Account Information
          </CardTitle>
          <CardDescription className="dark:text-slate-400">
            Your current account details
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="text-sm text-slate-500 dark:text-slate-400">Name</p>
              <p className="font-medium text-slate-900 dark:text-white">{session?.user?.name || 'N/A'}</p>
            </div>
            <div>
              <p className="text-sm text-slate-500 dark:text-slate-400">Email</p>
              <p className="font-medium text-slate-900 dark:text-white">{session?.user?.email}</p>
            </div>
            <div>
              <p className="text-sm text-slate-500 dark:text-slate-400">Role</p>
              <p className="font-medium text-slate-900 dark:text-white">{session?.user?.role}</p>
            </div>
            <div>
              <p className="text-sm text-slate-500 dark:text-slate-400">AI Access</p>
              <p className="font-medium text-slate-900 dark:text-white">
                {session?.user?.canUseAI ? 'Enabled' : 'Disabled'}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* AI Configuration Info */}
      <div className="p-4 rounded-lg bg-blue-50 dark:bg-blue-900/30 text-blue-800 dark:text-blue-400 border border-blue-200 dark:border-blue-700">
        <div className="flex items-start gap-3">
          <AlertCircle className="h-5 w-5 flex-shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold">AI Configuration</p>
            <p className="text-sm mt-1">
              AI API keys and model configurations are managed globally by administrators. 
              {session?.user?.role === 'SUPER_ADMIN' || session?.user?.role === 'ADMIN' ? (
                <> Go to <a href="/dashboard/ai-status" className="underline font-medium">AI Status</a> to manage settings.</>
              ) : (
                <> Contact your administrator if you need AI access or have questions about available models.</>
              )}
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
