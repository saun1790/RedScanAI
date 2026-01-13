'use client'

import { useState, useEffect } from 'react'
import { useSession } from 'next-auth/react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Shield,
  Search,
  ChevronLeft,
  ChevronRight,
  CheckCircle2,
  XCircle,
  Activity,
  Users,
  AlertCircle,
  TrendingUp,
  Loader2,
  Filter,
  RefreshCw
} from 'lucide-react'
import { toast } from 'sonner'
import { formatDateTime } from '@/lib/timezone'

interface AuditLog {
  id: number
  user_id: string
  username: string
  email: string
  role: string
  action_type: string
  entity_type: string | null
  entity_id: string | null
  action_details: any
  success: boolean
  error_message: string | null
  ip_address: string | null
  user_agent: string | null
  execution_time: number | null
  created_at: string
}

interface AuditStats {
  total_actions: number
  today_actions: number
  failed_actions: number
  top_action_types: Array<{ action_type: string; count: number }>
  most_active_users: Array<{ username: string; email: string; action_count: number }>
}

export default function AuditPage() {
  const { data: session } = useSession()
  const [logs, setLogs] = useState<AuditLog[]>([])
  const [stats, setStats] = useState<AuditStats | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [currentPage, setCurrentPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [total, setTotal] = useState(0)
  const [perPage, setPerPage] = useState(50)
  const [expandedIds, setExpandedIds] = useState<Set<string>>(new Set())
  
  // Filters
  const [searchTerm, setSearchTerm] = useState('')
  const [actionTypeFilter, setActionTypeFilter] = useState('all')
  const [successFilter, setSuccessFilter] = useState('all')
  const [dateRange, setDateRange] = useState('all')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')

  const toggleExpanded = (logId: string) => {
    setExpandedIds(prev => {
      const newSet = new Set(prev)
      if (newSet.has(logId)) {
        newSet.delete(logId)
      } else {
        newSet.add(logId)
      }
      return newSet
    })
  }

  useEffect(() => {
    loadAuditLogs()
    loadStats()
  }, [currentPage, actionTypeFilter, successFilter, perPage, dateRange, dateFrom, dateTo])

  const loadAuditLogs = async () => {
    try {
      setIsLoading(true)
      const params = new URLSearchParams({
        page: currentPage.toString(),
        per_page: perPage.toString(),
      })
      
      if (actionTypeFilter !== 'all') {
        params.append('action_type', actionTypeFilter)
      }
      
      if (successFilter !== 'all') {
        params.append('success', successFilter)
      }

      // Calculate date range based on selection
      if (dateRange !== 'all') {
        const now = new Date()
        let from = ''
        
        if (dateRange === '7days') {
          from = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]
        } else if (dateRange === '30days') {
          from = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]
        } else if (dateRange === '3months') {
          from = new Date(now.getTime() - 90 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]
        } else if (dateRange === 'custom') {
          if (dateFrom) from = dateFrom
        }
        
        if (from) params.append('date_from', from)
        
        if (dateRange === 'custom' && dateTo) {
          params.append('date_to', dateTo)
        }
      }

      const response = await fetch(`/api/audit-logs?${params}`)

      if (!response.ok) {
        const error = await response.json().catch(() => ({ error: 'Failed to load audit logs' }))
        throw new Error(error.error || 'Failed to load audit logs')
      }

      const data = await response.json()
      setLogs(data.logs)
      setTotal(data.total)
      setTotalPages(data.total_pages)
    } catch (error: any) {
      console.error('Error loading audit logs:', error)
      toast.error(error.message || 'Failed to load audit logs')
    } finally {
      setIsLoading(false)
    }
  }

  const loadStats = async () => {
    try {
      const response = await fetch('/api/audit-logs/stats')

      if (!response.ok) {
        const error = await response.json().catch(() => ({ error: 'Failed to load stats' }))
        throw new Error(error.error || 'Failed to load stats')
      }

      const data = await response.json()
      setStats(data)
    } catch (error: any) {
      console.error('Error loading stats:', error)
    }
  }

  const filteredLogs = logs.filter(log => {
    if (!searchTerm) return true
    const search = searchTerm.toLowerCase()
    return (
      log.username?.toLowerCase().includes(search) ||
      log.email?.toLowerCase().includes(search) ||
      log.action_type?.toLowerCase().includes(search) ||
      log.entity_type?.toLowerCase().includes(search) ||
      log.ip_address?.toLowerCase().includes(search)
    )
  })

  const getRoleBadgeColor = (role: string) => {
    switch (role) {
      case 'SUPER_ADMIN':
        return 'bg-purple-100 text-purple-700 dark:bg-purple-900/20 dark:text-purple-400'
      case 'ADMIN':
        return 'bg-blue-100 text-blue-700 dark:bg-blue-900/20 dark:text-blue-400'
      case 'USER':
        return 'bg-green-100 text-green-700 dark:bg-green-900/20 dark:text-green-400'
      default:
        return 'bg-slate-100 text-slate-700 dark:bg-slate-900/20 dark:text-slate-400'
    }
  }

  const getActionTypeBadgeColor = (actionType: string) => {
    if (actionType.includes('delete')) {
      return 'bg-red-100 text-red-700 dark:bg-red-900/20 dark:text-red-400'
    }
    if (actionType.includes('create') || actionType.includes('login')) {
      return 'bg-green-100 text-green-700 dark:bg-green-900/20 dark:text-green-400'
    }
    if (actionType.includes('update') || actionType.includes('command')) {
      return 'bg-blue-100 text-blue-700 dark:bg-blue-900/20 dark:text-blue-400'
    }
    return 'bg-slate-100 text-slate-700 dark:bg-slate-900/20 dark:text-slate-400'
  }

  if (isLoading && logs.length === 0) {
    return (
      <div className="flex items-center justify-center h-screen">
        <Loader2 className="w-8 h-8 animate-spin text-purple-600" />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Shield className="h-8 w-8 text-purple-600 dark:text-green-500" />
            Audit Logs
          </h1>
          <p className="text-slate-600 dark:text-slate-400 mt-1">
            System-wide activity tracking and security monitoring
          </p>
        </div>
        <Button
          onClick={() => {
            loadAuditLogs()
            loadStats()
          }}
          variant="outline"
          className="gap-2"
        >
          <RefreshCw className="w-4 h-4" />
          Refresh
        </Button>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-600 dark:text-slate-400">Total Actions</p>
                  <p className="text-2xl font-bold text-slate-900 dark:text-white">
                    {stats.total_actions.toLocaleString()}
                  </p>
                </div>
                <Activity className="w-8 h-8 text-blue-600 dark:text-blue-400" />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-600 dark:text-slate-400">Today</p>
                  <p className="text-2xl font-bold text-slate-900 dark:text-white">
                    {stats.today_actions.toLocaleString()}
                  </p>
                </div>
                <TrendingUp className="w-8 h-8 text-green-600 dark:text-green-400" />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-600 dark:text-slate-400">Failed Actions</p>
                  <p className="text-2xl font-bold text-red-600 dark:text-red-400">
                    {stats.failed_actions.toLocaleString()}
                  </p>
                </div>
                <AlertCircle className="w-8 h-8 text-red-600 dark:text-red-400" />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-600 dark:text-slate-400">Active Users (7d)</p>
                  <p className="text-2xl font-bold text-slate-900 dark:text-white">
                    {stats.most_active_users.length}
                  </p>
                </div>
                <Users className="w-8 h-8 text-purple-600 dark:text-purple-400" />
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Filters */}
      <Card>
        <CardContent className="p-6">
          <div className="flex flex-wrap gap-4">
            <div className="flex-1 min-w-[250px] relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-slate-400" />
              <Input
                type="text"
                placeholder="Search by username, email, action, IP..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10"
              />
            </div>

            <Select value={actionTypeFilter} onValueChange={setActionTypeFilter}>
              <SelectTrigger className="w-[200px]">
                <SelectValue placeholder="Action Type" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Actions</SelectItem>
                <SelectItem value="console_command">Console Commands</SelectItem>
                <SelectItem value="scan_create">Scan Create</SelectItem>
                <SelectItem value="scan_delete">Scan Delete</SelectItem>
                <SelectItem value="endpoint_create">Endpoint Create</SelectItem>
                <SelectItem value="endpoint_delete">Endpoint Delete</SelectItem>
                <SelectItem value="login">Login</SelectItem>
                <SelectItem value="logout">Logout</SelectItem>
              </SelectContent>
            </Select>

            <Select value={successFilter} onValueChange={setSuccessFilter}>
              <SelectTrigger className="w-[200px]">
                <SelectValue placeholder="Status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Status</SelectItem>
                <SelectItem value="true">Success</SelectItem>
                <SelectItem value="false">Failed</SelectItem>
              </SelectContent>
            </Select>

            <Select value={dateRange} onValueChange={(val) => { setDateRange(val); setCurrentPage(1); }}>
              <SelectTrigger className="w-[160px]">
                <SelectValue placeholder="Date Range" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Time</SelectItem>
                <SelectItem value="7days">Last 7 Days</SelectItem>
                <SelectItem value="30days">Last 30 Days</SelectItem>
                <SelectItem value="3months">Last 3 Months</SelectItem>
              </SelectContent>
            </Select>

            <Select value={perPage.toString()} onValueChange={(val) => { setPerPage(Number(val)); setCurrentPage(1); }}>
              <SelectTrigger className="w-[120px]">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="10">10 / page</SelectItem>
                <SelectItem value="20">20 / page</SelectItem>
                <SelectItem value="50">50 / page</SelectItem>
                <SelectItem value="100">100 / page</SelectItem>
              </SelectContent>
            </Select>

            {(searchTerm || actionTypeFilter !== 'all' || successFilter !== 'all' || dateRange !== 'all') && (
              <Button
                variant="ghost"
                onClick={() => {
                  setSearchTerm('')
                  setActionTypeFilter('all')
                  setSuccessFilter('all')
                  setDateRange('all')
                  setDateFrom('')
                  setDateTo('')
                  setCurrentPage(1)
                }}
              >
                Clear Filters
              </Button>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Audit Logs Table */}
      <Card>
        <CardHeader>
          <CardTitle>Activity Log</CardTitle>
          <CardDescription>
            Showing {filteredLogs.length} of {total} total actions
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-700">
                  <th className="text-left p-3 text-sm font-semibold text-slate-600 dark:text-slate-400">User</th>
                  <th className="text-left p-3 text-sm font-semibold text-slate-600 dark:text-slate-400">Action</th>
                  <th className="text-left p-3 text-sm font-semibold text-slate-600 dark:text-slate-400">Details</th>
                  <th className="text-left p-3 text-sm font-semibold text-slate-600 dark:text-slate-400">Status</th>
                  <th className="text-left p-3 text-sm font-semibold text-slate-600 dark:text-slate-400">IP Address</th>
                  <th className="text-left p-3 text-sm font-semibold text-slate-600 dark:text-slate-400">Time</th>
                </tr>
              </thead>
              <tbody>
                {filteredLogs.map((log) => (
                  <tr key={log.id} className="border-b border-slate-100 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800/50">
                    <td className="p-3">
                      <div>
                        <p className="text-sm font-medium text-slate-900 dark:text-white">
                          {log.username}
                        </p>
                        <p className="text-xs text-slate-500 dark:text-slate-400">{log.email}</p>
                        <Badge className={`mt-1 text-xs ${getRoleBadgeColor(log.role)}`}>
                          {log.role}
                        </Badge>
                      </div>
                    </td>
                    <td className="p-3">
                      <Badge className={getActionTypeBadgeColor(log.action_type)}>
                        {log.action_type.replace('_', ' ')}
                      </Badge>
                    </td>
                    <td className="p-3 max-w-md">
                      {log.action_details && (
                        <div className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                          {log.action_details.email && (
                            <div><span className="font-medium">Email:</span> {log.action_details.email}</div>
                          )}
                          {log.action_details.target && (
                            <div><span className="font-medium">Target:</span> {log.action_details.target}</div>
                          )}
                          {log.action_details.name && (
                            <div><span className="font-medium">Name:</span> {log.action_details.name}</div>
                          )}
                          {log.action_details.url && (
                            <div><span className="font-medium">URL:</span> {log.action_details.url}</div>
                          )}
                          {log.action_details.command && (
                            <div><span className="font-medium">Command:</span> <code className="bg-slate-100 dark:bg-slate-800 px-1 rounded">{log.action_details.command}</code></div>
                          )}
                          {log.action_details.endpoint_url && (
                            <div><span className="font-medium">Endpoint:</span> {log.action_details.endpoint_url}</div>
                          )}
                          {log.entity_type && log.entity_id && (
                            <div 
                              className="text-xs text-slate-500 dark:text-slate-500 cursor-pointer hover:text-blue-600 dark:hover:text-blue-400 select-text"
                              onClick={() => toggleExpanded(String(log.id))}
                            >
                              {log.entity_type}: <span className="font-mono">
                                {expandedIds.has(String(log.id)) ? log.entity_id : `${log.entity_id.substring(0, 8)}...`}
                              </span>
                            </div>
                          )}
                        </div>
                      )}
                      {!log.action_details && log.entity_type && (
                        <span className="text-sm text-slate-700 dark:text-slate-300">
                          {log.entity_type}
                        </span>
                      )}
                    </td>
                    <td className="p-3">
                      {log.success ? (
                        <div className="flex items-center gap-1 text-green-600 dark:text-green-400">
                          <CheckCircle2 className="w-4 h-4" />
                          <span className="text-sm">Success</span>
                        </div>
                      ) : (
                        <div className="flex items-center gap-1 text-red-600 dark:text-red-400">
                          <XCircle className="w-4 h-4" />
                          <span className="text-sm">Failed</span>
                        </div>
                      )}
                      {log.execution_time && (
                        <span className="text-xs text-slate-500 dark:text-slate-400 block mt-1">
                          {log.execution_time.toFixed(2)}s
                        </span>
                      )}
                    </td>
                    <td className="p-3">
                      <span className="text-sm text-slate-700 dark:text-slate-300 font-mono">
                        {log.ip_address || '-'}
                      </span>
                    </td>
                    <td className="p-3">
                      <span className="text-sm text-slate-700 dark:text-slate-300">
                        {formatDateTime(log.created_at)}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-between mt-6">
              <p className="text-sm text-slate-600 dark:text-slate-400">
                Showing {((currentPage - 1) * perPage) + 1} to {Math.min(currentPage * perPage, total)} of {total} actions
              </p>
              <div className="flex gap-2 items-center">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(1)}
                  disabled={currentPage === 1}
                  className="gap-2"
                >
                  First
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage((prev) => Math.max(1, prev - 1))}
                  disabled={currentPage === 1}
                  className="gap-2"
                >
                  <ChevronLeft className="w-4 h-4" />
                  Previous
                </Button>
                
                {/* Page numbers */}
                <div className="flex gap-1">
                  {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                    let pageNum;
                    if (totalPages <= 5) {
                      pageNum = i + 1;
                    } else if (currentPage <= 3) {
                      pageNum = i + 1;
                    } else if (currentPage >= totalPages - 2) {
                      pageNum = totalPages - 4 + i;
                    } else {
                      pageNum = currentPage - 2 + i;
                    }
                    
                    return (
                      <Button
                        key={pageNum}
                        variant={currentPage === pageNum ? "default" : "outline"}
                        size="sm"
                        onClick={() => setCurrentPage(pageNum)}
                        className="w-9 h-9 p-0"
                      >
                        {pageNum}
                      </Button>
                    );
                  })}
                </div>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage((prev) => Math.min(totalPages, prev + 1))}
                  disabled={currentPage === totalPages}
                  className="gap-2"
                >
                  Next
                  <ChevronRight className="w-4 h-4" />
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(totalPages)}
                  disabled={currentPage === totalPages}
                  className="gap-2"
                >
                  Last
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
