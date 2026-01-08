import { Loader2 } from 'lucide-react'

export default function DashboardLoading() {
  return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="flex flex-col items-center space-y-4">
        <Loader2 className="h-8 w-8 animate-spin text-purple-600 dark:text-green-500" />
        <p className="text-sm text-gray-600 dark:text-gray-400">Loading dashboard...</p>
      </div>
    </div>
  )
}