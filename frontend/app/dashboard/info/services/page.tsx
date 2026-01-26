'use client'

import { useState, useEffect, useCallback } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { 
  Server, 
  Database, 
  Cpu, 
  RefreshCw, 
  CheckCircle2, 
  XCircle, 
  AlertCircle,
  Activity,
  Zap,
  Globe,
  Clock,
  HardDrive
} from 'lucide-react'

interface ServiceStatus {
  name: string
  status: 'online' | 'offline' | 'degraded' | 'checking'
  description: string
  details?: string
  icon: React.ReactNode
  lastChecked?: Date
}

interface HealthData {
  status: string
  database_connected?: boolean
  redis_connected?: boolean
  celery_workers: number
  active_scans: number
  timestamp: string
  version?: string
  total_scans?: number
}

export default function ServicesPage() {
  const [services, setServices] = useState<ServiceStatus[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [lastRefresh, setLastRefresh] = useState<Date | null>(null)
  const [autoRefresh, setAutoRefresh] = useState(true)

  const checkServices = useCallback(async () => {
    setIsLoading(true)
    
    const newServices: ServiceStatus[] = []
    
    // Check Backend API
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || ''}/health`, { 
        cache: 'no-store',
        signal: AbortSignal.timeout(5000)
      })
      
      // 1. Frontend (always online if we're here)
      newServices.push({
        name: 'Frontend (Next.js)',
        status: 'online',
        description: 'React/Next.js web application',
        details: 'Port 3000 • Running',
        icon: <Globe className="h-6 w-6" />,
        lastChecked: new Date()
      })

      if (response.ok) {
        const data: HealthData = await response.json()
        
        // Determine Redis status from boolean
        const redisConnected = data.redis_connected === true
        
        // Database status from boolean
        const dbConnected = data.database_connected === true
        
        // 2. Backend API
        newServices.push({
          name: 'Backend API',
          status: data.status === 'healthy' ? 'online' : 'degraded',
          description: 'FastAPI server handling all API requests',
          details: `Port 8000 • Active scans: ${data.active_scans} • Total: ${data.total_scans || 0}`,
          icon: <Server className="h-6 w-6" />,
          lastChecked: new Date()
        })
        
        // 3. Redis
        newServices.push({
          name: 'Redis',
          status: redisConnected ? 'online' : 'offline',
          description: 'In-memory cache and message broker',
          details: redisConnected ? 'Connected • Used for task queue' : 'Not connected',
          icon: <Zap className="h-6 w-6" />,
          lastChecked: new Date()
        })
        
        // 4. Celery Workers
        newServices.push({
          name: 'Celery Workers',
          status: data.celery_workers > 0 ? 'online' : 'offline',
          description: 'Background task processing for scans',
          details: data.celery_workers > 0 
            ? `${data.celery_workers} worker(s) active` 
            : 'No workers running - scans will fail',
          icon: <Cpu className="h-6 w-6" />,
          lastChecked: new Date()
        })
        
        // 5. Celery Beat Scheduler
        newServices.push({
          name: 'Celery Beat',
          status: data.celery_workers > 0 ? 'online' : 'checking',
          description: 'Task scheduler for periodic jobs (queue dispatch)',
          details: data.celery_workers > 0 
            ? 'Running • Dispatches queued scans every 30s' 
            : 'Status depends on workers',
          icon: <Clock className="h-6 w-6" />,
          lastChecked: new Date()
        })
        
        // 6. Database - MySQL
        newServices.push({
          name: 'Database (MySQL)',
          status: dbConnected ? 'online' : 'offline',
          description: 'MySQL database for scan data and user management',
          details: dbConnected ? `Connected • ${data.total_scans || 0} scans stored` : 'Connection failed',
          icon: <Database className="h-6 w-6" />,
          lastChecked: new Date()
        })
        
      } else {
        throw new Error('Backend returned error')
      }
    } catch (error) {
      // 2. Backend is down
      newServices.push({
        name: 'Backend API',
        status: 'offline',
        description: 'FastAPI server handling all API requests',
        details: 'Cannot connect to localhost:8000',
        icon: <Server className="h-6 w-6" />,
        lastChecked: new Date()
      })
      
      // 3. Redis - If backend is down, we can't check
      newServices.push({
        name: 'Redis',
        status: 'offline',
        description: 'In-memory cache and message broker',
        details: 'Cannot verify - Backend is offline',
        icon: <Zap className="h-6 w-6" />,
        lastChecked: new Date()
      })
      
      // 4. Celery Workers
      newServices.push({
        name: 'Celery Workers',
        status: 'offline',
        description: 'Background task processing for scans',
        details: 'Cannot verify - Backend is offline',
        icon: <Cpu className="h-6 w-6" />,
        lastChecked: new Date()
      })
      
      // 5. Celery Beat
      newServices.push({
        name: 'Celery Beat',
        status: 'offline',
        description: 'Task scheduler for periodic jobs (queue dispatch)',
        details: 'Cannot verify - Backend is offline',
        icon: <Clock className="h-6 w-6" />,
        lastChecked: new Date()
      })
      
      // 6. MySQL Database
      newServices.push({
        name: 'Database (MySQL)',
        status: 'offline',
        description: 'MySQL database for scan data and user management',
        details: 'Cannot verify - Backend is offline',
        icon: <Database className="h-6 w-6" />,
        lastChecked: new Date()
      })
    }
    
    setServices(newServices)
    setLastRefresh(new Date())
    setIsLoading(false)
  }, [])

  useEffect(() => {
    checkServices()
    
    // Auto-refresh every 30 seconds
    let interval: NodeJS.Timeout
    if (autoRefresh) {
      interval = setInterval(checkServices, 30000)
    }
    
    return () => {
      if (interval) clearInterval(interval)
    }
  }, [checkServices, autoRefresh])

  const getStatusColor = (status: ServiceStatus['status']) => {
    switch (status) {
      case 'online':
        return 'text-green-500'
      case 'offline':
        return 'text-red-500'
      case 'degraded':
        return 'text-yellow-500'
      default:
        return 'text-gray-500'
    }
  }

  const getStatusBg = (status: ServiceStatus['status']) => {
    switch (status) {
      case 'online':
        return 'bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-800'
      case 'offline':
        return 'bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800'
      case 'degraded':
        return 'bg-yellow-50 dark:bg-yellow-900/20 border-yellow-200 dark:border-yellow-800'
      default:
        return 'bg-gray-50 dark:bg-gray-900/20 border-gray-200 dark:border-gray-700'
    }
  }

  const getStatusIcon = (status: ServiceStatus['status']) => {
    switch (status) {
      case 'online':
        return <CheckCircle2 className="h-5 w-5 text-green-500" />
      case 'offline':
        return <XCircle className="h-5 w-5 text-red-500" />
      case 'degraded':
        return <AlertCircle className="h-5 w-5 text-yellow-500" />
      default:
        return <RefreshCw className="h-5 w-5 text-gray-500 animate-spin" />
    }
  }

  const onlineCount = services.filter(s => s.status === 'online').length
  const offlineCount = services.filter(s => s.status === 'offline').length
  const totalCount = services.length

  const overallStatus = offlineCount === 0 ? 'All Systems Operational' : 
                        offlineCount === totalCount ? 'All Systems Down' :
                        `${offlineCount} Service(s) Offline`

  const overallStatusColor = offlineCount === 0 ? 'text-green-600 dark:text-green-400' :
                             offlineCount === totalCount ? 'text-red-600 dark:text-red-400' :
                             'text-yellow-600 dark:text-yellow-400'

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 dark:text-white flex items-center gap-3">
            <Activity className="h-8 w-8 text-purple-600 dark:text-green-500" />
            Service Status
          </h1>
          <p className="text-slate-600 dark:text-slate-400 mt-1">
            Monitor the health of all system components
          </p>
        </div>
        <div className="flex items-center gap-3">
          <label className="flex items-center gap-2 text-sm text-slate-600 dark:text-slate-400">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
              className="rounded border-slate-300 dark:border-slate-600"
            />
            Auto-refresh
          </label>
          <Button 
            onClick={checkServices} 
            disabled={isLoading}
            variant="outline"
            className="gap-2"
          >
            <RefreshCw className={`h-4 w-4 ${isLoading ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
        </div>
      </div>

      {/* Overall Status Banner */}
      <Card className={`border-2 ${offlineCount === 0 ? 'border-green-200 dark:border-green-800 bg-green-50 dark:bg-green-900/20' : offlineCount === totalCount ? 'border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/20' : 'border-yellow-200 dark:border-yellow-800 bg-yellow-50 dark:bg-yellow-900/20'}`}>
        <CardContent className="py-6">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              {offlineCount === 0 ? (
                <CheckCircle2 className="h-10 w-10 text-green-500" />
              ) : offlineCount === totalCount ? (
                <XCircle className="h-10 w-10 text-red-500" />
              ) : (
                <AlertCircle className="h-10 w-10 text-yellow-500" />
              )}
              <div>
                <h2 className={`text-2xl font-bold ${overallStatusColor}`}>
                  {overallStatus}
                </h2>
                <p className="text-slate-600 dark:text-slate-400">
                  {onlineCount} of {totalCount} services online
                </p>
              </div>
            </div>
            {lastRefresh && (
              <div className="flex items-center gap-2 text-sm text-slate-500 dark:text-slate-400">
                <Clock className="h-4 w-4" />
                Last checked: {lastRefresh.toLocaleTimeString()}
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Services Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {services.map((service, index) => (
          <Card 
            key={index} 
            className={`border-2 transition-all duration-200 hover:shadow-md ${getStatusBg(service.status)}`}
          >
            <CardHeader className="pb-3">
              <div className="flex items-start justify-between">
                <div className={`p-2 rounded-lg ${service.status === 'online' ? 'bg-green-100 dark:bg-green-900/50' : service.status === 'offline' ? 'bg-red-100 dark:bg-red-900/50' : 'bg-yellow-100 dark:bg-yellow-900/50'}`}>
                  <div className={getStatusColor(service.status)}>
                    {service.icon}
                  </div>
                </div>
                {getStatusIcon(service.status)}
              </div>
              <CardTitle className="text-lg mt-3">{service.name}</CardTitle>
              <CardDescription>{service.description}</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex items-center justify-between">
                <span className="text-sm text-slate-600 dark:text-slate-400">
                  {service.details}
                </span>
                <span className={`text-xs font-semibold px-2 py-1 rounded-full ${
                  service.status === 'online' ? 'bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-300' :
                  service.status === 'offline' ? 'bg-red-100 dark:bg-red-900 text-red-700 dark:text-red-300' :
                  'bg-yellow-100 dark:bg-yellow-900 text-yellow-700 dark:text-yellow-300'
                }`}>
                  {service.status.toUpperCase()}
                </span>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Quick Actions */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <HardDrive className="h-5 w-5 text-purple-600 dark:text-green-500" />
            Quick Commands
          </CardTitle>
          <CardDescription>
            Terminal commands to manage services
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            <div className="p-4 bg-slate-900 dark:bg-slate-950 rounded-lg">
              <p className="text-xs text-slate-400 mb-2">Start all services</p>
              <code className="text-green-400 text-sm font-mono">./scripts/run_services.sh</code>
            </div>
            <div className="p-4 bg-slate-900 dark:bg-slate-950 rounded-lg">
              <p className="text-xs text-slate-400 mb-2">Stop all services</p>
              <code className="text-red-400 text-sm font-mono">./scripts/stop_services.sh</code>
            </div>
            <div className="p-4 bg-slate-900 dark:bg-slate-950 rounded-lg">
              <p className="text-xs text-slate-400 mb-2">Restart all services</p>
              <code className="text-yellow-400 text-sm font-mono">./scripts/restart_services.sh</code>
            </div>
            <div className="p-4 bg-slate-900 dark:bg-slate-950 rounded-lg">
              <p className="text-xs text-slate-400 mb-2">Restart backend only</p>
              <code className="text-blue-400 text-sm font-mono">./scripts/restart_services.sh -b</code>
            </div>
            <div className="p-4 bg-slate-900 dark:bg-slate-950 rounded-lg">
              <p className="text-xs text-slate-400 mb-2">Restart frontend only</p>
              <code className="text-cyan-400 text-sm font-mono">./scripts/restart_services.sh -f</code>
            </div>
            <div className="p-4 bg-slate-900 dark:bg-slate-950 rounded-lg">
              <p className="text-xs text-slate-400 mb-2">Restart Celery only</p>
              <code className="text-purple-400 text-sm font-mono">./scripts/restart_services.sh -c</code>
            </div>
            <div className="p-4 bg-slate-900 dark:bg-slate-950 rounded-lg">
              <p className="text-xs text-slate-400 mb-2">View Backend API logs</p>
              <code className="text-cyan-400 text-sm font-mono">tail -f logs/api_server.log</code>
            </div>
            <div className="p-4 bg-slate-900 dark:bg-slate-950 rounded-lg">
              <p className="text-xs text-slate-400 mb-2">View Celery logs</p>
              <code className="text-green-400 text-sm font-mono">tail -f logs/celery_worker.log</code>
            </div>
            <div className="p-4 bg-slate-900 dark:bg-slate-950 rounded-lg">
              <p className="text-xs text-slate-400 mb-2">View Redis logs</p>
              <code className="text-orange-400 text-sm font-mono">redis-cli monitor</code>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
