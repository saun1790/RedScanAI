'use client'

import { useEffect, useState } from 'react'
import { formatDateTime } from '@/lib/timezone'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Plus, Activity, CheckCircle, XCircle, Clock, ArrowRight, Sparkles, Tag, Filter, Trash2, ChevronLeft, ChevronRight, Search, X } from 'lucide-react'
import Link from 'next/link'
import { toast } from 'sonner'

interface Scan {
  id: string
  target: string
  tags?: string
  status: string
  progress: number
  useAI: boolean
  aiProvider?: string
  aiModel?: string
  totalVulnerabilities?: number
  createdAt: string
  completedAt?: string
  isArchived?: boolean
}

const STATUS_CONFIG = {
  QUEUED: {
    icon: Clock,
    color: 'text-slate-600',
    bgColor: 'bg-slate-100',
    label: 'Queued',
  },
  PENDING: {
    icon: Clock,
    color: 'text-slate-500',
    bgColor: 'bg-slate-100',
    label: 'Pending',
  },
  RUNNING: {
    icon: Clock,
    color: 'text-blue-600',
    bgColor: 'bg-blue-100',
    label: 'Running',
  },
  COMPLETED: {
    icon: CheckCircle,
    color: 'text-green-600',
    bgColor: 'bg-green-100',
    label: 'Completed',
  },
  FAILED: {
    icon: XCircle,
    color: 'text-red-600',
    bgColor: 'bg-red-100',
    label: 'Failed',
  },
  CANCELLED: {
    icon: XCircle,
    color: 'text-orange-600',
    bgColor: 'bg-orange-100',
    label: 'Cancelled',
  },
  UNKNOWN: {
    icon: Clock,
    color: 'text-slate-600',
    bgColor: 'bg-slate-100',
    label: 'Unknown',
  },
}


export default function DashboardPage() {
  const [scans, setScans] = useState<Scan[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [groupBy, setGroupBy] = useState<'none' | 'target' | 'tags'>('none')
  const [statusFilter, setStatusFilter] = useState<string>('ALL')
  const [searchQuery, setSearchQuery] = useState<string>('')
  const [currentPage, setCurrentPage] = useState(1)
  const [isDeleting, setIsDeleting] = useState(false)
  const [isCleanDialogOpen, setIsCleanDialogOpen] = useState(false)
  const [cleanStatuses, setCleanStatuses] = useState<string[]>(['CANCELLED', 'FAILED'])
  const [useHardDelete, setUseHardDelete] = useState(false)
  const [showArchived, setShowArchived] = useState(false)
  const [restoringId, setRestoringId] = useState<string | null>(null)
  const ITEMS_PER_PAGE = 10

  const fetchScans = async () => {
    try {
      const response = await fetch(`/api/scans?include_archived=${showArchived}`)
      if (response.ok) {
        const data = await response.json()
        setScans(data)

        // Note: Removed immediate syncScan to avoid timezone display issues
        // The 30-second polling interval will keep data fresh
      }
    } catch (error) {
      console.error('Failed to fetch scans:', error)
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchScans()
    // Poll for updates every 30 seconds
    const interval = setInterval(fetchScans, 30000)
    return () => clearInterval(interval)
  }, [showArchived])

  const syncScan = async (scanId: string) => {
    try {
      const response = await fetch(`/api/scans/${scanId}/sync`, {
        method: 'POST',
      })
      if (response.ok) {
        const updatedScan = await response.json()
        setScans(prevScans =>
          prevScans.map(s => s.id === scanId ? updatedScan : s)
        )
      }
    } catch (error) {
      console.error(`Failed to sync scan ${scanId}:`, error)
    }
  }

  const toggleCleanStatus = (status: string) => {
    setCleanStatuses((prev) =>
      prev.includes(status) ? prev.filter((s) => s !== status) : [...prev, status]
    )
  }

  const handleRestore = async (scanId: string) => {
    setRestoringId(scanId)
    try {
      const res = await fetch(`/api/scans/${scanId}/restore`, { method: 'POST' })
      if (!res.ok) {
        const data = await res.json().catch(() => ({}))
        throw new Error(data.error || 'Failed to restore scan')
      }
      await fetchScans()
      toast.success('Scan restored')
    } catch (error) {
      console.error(`Failed to restore scan ${scanId}:`, error)
      toast.error('Failed to restore scan')
    } finally {
      setRestoringId(null)
    }
  }

  const handleBulkClean = async () => {
    if (cleanStatuses.length === 0) {
      toast.error('Select at least one status to clean')
      return
    }

    const toDelete = scans.filter((s) => cleanStatuses.includes(s.status))

    if (toDelete.length === 0) {
      toast('No scans match the selected statuses')
      setIsCleanDialogOpen(false)
      return
    }

    setIsDeleting(true)

    const actionVerb = useHardDelete ? 'delete' : 'archive'

    toast.promise(
      async () => {
        for (const scan of toDelete) {
          try {
            const endpoint = useHardDelete ? `/api/scans/${scan.id}` : `/api/scans/${scan.id}/archive`
            const method = useHardDelete ? 'DELETE' : 'POST'
            const res = await fetch(endpoint, { method })
            if (!res.ok) {
              const data = await res.json().catch(() => ({}))
              throw new Error(data.error || `Failed to ${actionVerb} scan ${scan.id}`)
            }
          } catch (error) {
            console.error(`Failed to ${actionVerb} scan ${scan.id}:`, error)
            throw error
          }
        }

        await fetchScans()
        setIsCleanDialogOpen(false)
        setUseHardDelete(false)
        return toDelete.length
      },
      {
        loading: `${useHardDelete ? 'Deleting' : 'Archiving'} ${toDelete.length} scan${toDelete.length !== 1 ? 's' : ''}...`,
        success: (count) => `${useHardDelete ? 'Deleted' : 'Archived'} ${count} scan${count !== 1 ? 's' : ''}`,
        error: useHardDelete ? 'Failed to delete some scans' : 'Failed to archive some scans',
        finally: () => setIsDeleting(false)
      }
    )
  }

  const stats = {
    total: scans.length,
    running: scans.filter(s => ['RUNNING', 'QUEUED', 'PENDING'].includes(s.status)).length,
    completed: scans.filter(s => s.status === 'COMPLETED').length,
    failed: scans.filter(s => s.status === 'FAILED').length,
    cancelled: scans.filter(s => s.status === 'CANCELLED').length,
    archived: scans.filter(s => s.isArchived).length,
  }

  const cleanableCount = scans.filter((s) => cleanStatuses.includes(s.status)).length

  // Filter scans by status and search query
  const filteredScans = scans.filter(scan => {
    // Filter by status
    const matchesStatus = statusFilter === 'ALL' || scan.status === statusFilter

    // Filter by search query (search in target URL and tags)
    const matchesSearch = searchQuery === '' ||
      scan.target.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (scan.tags && scan.tags.toLowerCase().includes(searchQuery.toLowerCase()))

    return matchesStatus && matchesSearch
  })

  const sortByCreatedDesc = (a: Scan, b: Scan) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()

  const activeScans = filteredScans
    .filter(s => s.status === 'RUNNING' || s.status === 'QUEUED' || s.status === 'PENDING')
    .sort(sortByCreatedDesc)

  const historyScans = filteredScans
    .filter(s => s.status !== 'RUNNING' && s.status !== 'QUEUED')
    .sort(sortByCreatedDesc)

  // Pagination for history only
  const totalPages = Math.ceil(historyScans.length / ITEMS_PER_PAGE)
  const startIndex = (currentPage - 1) * ITEMS_PER_PAGE
  const endIndex = startIndex + ITEMS_PER_PAGE
  const paginatedHistory = historyScans.slice(startIndex, endIndex)

  // Reset to page 1 when filter or search changes
  useEffect(() => {
    setCurrentPage(1)
  }, [statusFilter, searchQuery])

  // Group scans based on groupBy selection (history list)
  const getGroupedHistory = () => {
    if (groupBy === 'none') {
      return { 'All Scans': paginatedHistory }
    }

    if (groupBy === 'target') {
      const grouped: Record<string, Scan[]> = {}
      paginatedHistory.forEach(scan => {
        try {
          const url = new URL(scan.target)
          const domain = url.hostname
          if (!grouped[domain]) grouped[domain] = []
          grouped[domain].push(scan)
        } catch {
          if (!grouped['Invalid URLs']) grouped['Invalid URLs'] = []
          grouped['Invalid URLs'].push(scan)
        }
      })
      return grouped
    }

    if (groupBy === 'tags') {
      const grouped: Record<string, Scan[]> = {}
      paginatedHistory.forEach(scan => {
        if (scan.tags) {
          try {
            const tags: string[] = JSON.parse(scan.tags)
            tags.forEach(tag => {
              if (!grouped[tag]) grouped[tag] = []
              grouped[tag].push(scan)
            })
          } catch {
            // Invalid JSON, skip
          }
        } else {
          if (!grouped['Untagged']) grouped['Untagged'] = []
          grouped['Untagged'].push(scan)
        }
      })
      return grouped
    }

    return { 'All Scans': paginatedHistory }
  }

  const groupedHistory = getGroupedHistory()

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Activity className="h-8 w-8 text-purple-600 dark:text-green-500" />
            Dashboard
          </h1>
          <p className="text-slate-600 dark:text-slate-400 mt-1">
            Monitor and manage your security scans
          </p>
        </div>
        <Link href="/dashboard/new-scan">
          <Button size="lg" className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700">
            <Plus className="h-5 w-5 mr-2" />
            New Scan
          </Button>
        </Link>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        <Card 
          className={`cursor-pointer transition-all hover:shadow-md hover:scale-[1.02] ${statusFilter === 'ALL' ? 'ring-2 ring-purple-500 dark:ring-green-500' : ''}`}
          onClick={() => setStatusFilter('ALL')}
        >
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Scans</CardTitle>
            <Activity className="h-4 w-4 text-slate-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.total}</div>
            <p className="text-xs text-slate-600 mt-1">
              All time
            </p>
          </CardContent>
        </Card>

        <Card 
          className={`cursor-pointer transition-all hover:shadow-md hover:scale-[1.02] ${statusFilter === 'RUNNING' ? 'ring-2 ring-blue-500' : ''}`}
          onClick={() => setStatusFilter('RUNNING')}
        >
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Running</CardTitle>
            <Clock className="h-4 w-4 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-600">{stats.running}</div>
            <p className="text-xs text-slate-600 mt-1">
              In progress
            </p>
          </CardContent>
        </Card>

        <Card 
          className={`cursor-pointer transition-all hover:shadow-md hover:scale-[1.02] ${statusFilter === 'COMPLETED' ? 'ring-2 ring-green-500' : ''}`}
          onClick={() => setStatusFilter('COMPLETED')}
        >
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Completed</CardTitle>
            <CheckCircle className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">{stats.completed}</div>
            <p className="text-xs text-slate-600 mt-1">
              Successfully finished
            </p>
          </CardContent>
        </Card>

        <Card 
          className={`cursor-pointer transition-all hover:shadow-md hover:scale-[1.02] ${statusFilter === 'FAILED' ? 'ring-2 ring-red-500' : ''}`}
          onClick={() => setStatusFilter('FAILED')}
        >
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Failed</CardTitle>
            <XCircle className="h-4 w-4 text-red-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-600">{stats.failed}</div>
            <p className="text-xs text-slate-600 mt-1">
              Errors encountered
            </p>
          </CardContent>
        </Card>

        <Card 
          className={`cursor-pointer transition-all hover:shadow-md hover:scale-[1.02] ${statusFilter === 'CANCELLED' ? 'ring-2 ring-orange-500' : ''}`}
          onClick={() => setStatusFilter('CANCELLED')}
        >
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Cancelled</CardTitle>
            <XCircle className="h-4 w-4 text-orange-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-orange-600">{stats.cancelled}</div>
            <p className="text-xs text-slate-600 mt-1">
              User cancelled
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Active Scans + Filters */}
      <Card>
        <CardHeader>
          <div className="space-y-4">
            <div className="flex items-center justify-between flex-wrap gap-4">
              <div>
                <CardTitle>Active Scans</CardTitle>
                <CardDescription>
                  Running & queued, most recent first
                </CardDescription>
              </div>
            </div>

            {/* Search and Filters Row */}
            <div className="flex items-center gap-3 flex-wrap">
              {/* Search Input */}
              <div className="relative flex-1 min-w-[250px]">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  placeholder="Search by URL or tags..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-10 pr-10 py-2 text-sm border border-slate-200 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 dark:text-white focus:outline-none focus:ring-2 focus:ring-purple-500 dark:focus:ring-green-500 focus:border-transparent"
                />
                {searchQuery && (
                  <button
                    onClick={() => setSearchQuery('')}
                    className="absolute right-3 top-1/2 transform -translate-y-1/2 text-slate-400 hover:text-slate-600"
                  >
                    <X className="h-4 w-4" />
                  </button>
                )}
              </div>

              {/* Status Filter */}
              <div className="flex items-center gap-2">
                <Filter className="h-4 w-4 text-slate-500" />
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="text-sm border border-slate-200 dark:border-slate-700 rounded-md px-3 py-2 bg-white dark:bg-slate-800 dark:text-white focus:outline-none focus:ring-2 focus:ring-purple-500 dark:focus:ring-green-500"
                >
                  <option value="ALL">All Status</option>
                  <option value="RUNNING">Running</option>
                  <option value="QUEUED">Queued</option>
                  <option value="PENDING">Pending</option>
                  <option value="COMPLETED">Completed</option>
                  <option value="FAILED">Failed</option>
                  <option value="CANCELLED">Cancelled</option>
                </select>
              </div>

              {/* Group By */}
              <select
                value={groupBy}
                onChange={(e) => setGroupBy(e.target.value as 'none' | 'target' | 'tags')}
                className="text-sm border border-slate-200 dark:border-slate-700 rounded-md px-3 py-2 bg-white dark:bg-slate-800 dark:text-white focus:outline-none focus:ring-2 focus:ring-purple-500 dark:focus:ring-green-500"
              >
                <option value="none">No Grouping</option>
                <option value="target">Group by Target</option>
                <option value="tags">Group by Tags</option>
              </select>

              {/* Show archived toggle */}
              <label className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-300 cursor-pointer">
                <Checkbox
                  checked={showArchived}
                  onCheckedChange={(checked) => setShowArchived(!!checked)}
                  aria-label="Show archived"
                />
                <span>Show archived ({stats.archived})</span>
              </label>

              {/* Clean Button */}
              <Dialog open={isCleanDialogOpen} onOpenChange={(open) => {
                setIsCleanDialogOpen(open)
                if (!open) setUseHardDelete(false)
              }}>
                <DialogTrigger asChild>
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={isDeleting || scans.length === 0}
                    className="gap-2"
                  >
                    <Trash2 className="h-4 w-4" />
                    {isDeleting ? 'Deleting...' : `Clean (${cleanableCount})`}
                  </Button>
                </DialogTrigger>
                <DialogContent className="sm:max-w-md">
                  <DialogHeader>
                    <DialogTitle>Clean scans by status</DialogTitle>
                    <DialogDescription>
                        By default scans are archived (hidden from the list). Enable hard delete to remove them from the database.
                        Active scans remain untouched.
                      </DialogDescription>
                  </DialogHeader>

                  <div className="space-y-3 pt-2">
                    {[{ id: 'CANCELLED', label: 'Cancelled', helper: 'Remove cancelled scans' },
                      { id: 'FAILED', label: 'Failed', helper: 'Remove failed attempts' },
                      { id: 'COMPLETED', label: 'Completed', helper: 'Remove finished scans from history' }].map((opt) => (
                      <label key={opt.id} className="flex items-start gap-3 p-2 rounded-md border border-slate-200 dark:border-slate-700">
                        <Checkbox
                          checked={cleanStatuses.includes(opt.id)}
                          onCheckedChange={() => toggleCleanStatus(opt.id)}
                          aria-label={opt.label}
                        />
                        <div className="space-y-0.5">
                          <p className="text-sm font-medium text-slate-900 dark:text-white">{opt.label}</p>
                          {opt.helper && (
                            <p className="text-xs text-slate-500 dark:text-slate-400">{opt.helper}</p>
                          )}
                        </div>
                      </label>
                    ))}
                  </div>

                  <div className="mt-3 p-3 rounded-md border border-dashed border-red-200 dark:border-red-900/50 bg-red-50 dark:bg-red-950/30 flex items-start gap-3">
                    <Checkbox
                      checked={useHardDelete}
                      onCheckedChange={(checked) => setUseHardDelete(!!checked)}
                      aria-label="Delete permanently"
                    />
                    <div className="space-y-1">
                      <p className="text-sm font-medium text-red-700 dark:text-red-300">Delete permanently</p>
                      <p className="text-xs text-red-600 dark:text-red-400">
                        Archives keep data accessible via restore; hard delete removes it from the database and deletes results on disk.
                      </p>
                    </div>
                  </div>

                  <p className="text-sm text-slate-600 dark:text-slate-400 mt-2">
                    {cleanableCount > 0
                      ? `${cleanableCount} scan${cleanableCount !== 1 ? 's' : ''} match the selected statuses`
                      : 'No scans currently match the selected statuses'}
                  </p>

                  <DialogFooter className="mt-4">
                    <Button variant="outline" type="button" onClick={() => setIsCleanDialogOpen(false)}>
                      Cancel
                    </Button>
                    <Button
                      onClick={handleBulkClean}
                      disabled={isDeleting || cleanStatuses.length === 0}
                      className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700"
                    >
                      {isDeleting ? (
                        'Deleting...'
                      ) : (
                        <>
                          <Trash2 className="h-4 w-4 mr-2" />
                          Clean selected
                        </>
                      )}
                    </Button>
                  </DialogFooter>
                </DialogContent>
              </Dialog>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="text-center py-12">
              <Clock className="h-12 w-12 text-slate-300 animate-spin mx-auto mb-4" />
              <p className="text-slate-600">Loading scans...</p>
            </div>
          ) : scans.length === 0 ? (
            <div className="text-center py-12">
              <Activity className="h-12 w-12 text-slate-300 dark:text-slate-600 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-slate-900 dark:text-white mb-2">
                No scans yet
              </h3>
              <p className="text-slate-600 dark:text-slate-400 mb-4">
                Get started by launching your first security scan
              </p>
              <Link href="/dashboard/new-scan">
                <Button className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700">
                  <Plus className="h-4 w-4 mr-2" />
                  Create First Scan
                </Button>
              </Link>
            </div>
          ) : (
            <div className="space-y-6">
              {/* Active list */}
              {activeScans.length === 0 ? (
                <div className="text-center py-6 text-slate-500">No active scans right now.</div>
              ) : (
                <div className="space-y-3">
                  {activeScans.map((scan) => {
                    const statusConfig = STATUS_CONFIG[scan.status as keyof typeof STATUS_CONFIG] ?? STATUS_CONFIG.UNKNOWN
                    const StatusIcon = statusConfig.icon
                    const tags = scan.tags ? JSON.parse(scan.tags) : []
                    const archived = !!scan.isArchived

                    return (
                      <Link
                        key={scan.id}
                        href={`/dashboard/scans/${scan.id}`}
                        className="block"
                      >
                        <div className="flex items-center justify-between p-4 border border-slate-200 dark:border-slate-700 rounded-lg hover:border-purple-300 dark:hover:border-green-500 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors">
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-2 mb-1">
                              <h4 className="font-medium text-slate-900 dark:text-white truncate">
                                {scan.target}
                              </h4>
                              {scan.useAI && (
                                <Sparkles className="h-4 w-4 text-purple-600 dark:text-green-500 flex-shrink-0" />
                              )}
                              {archived && (
                                <span className="text-[11px] px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200 border border-amber-200/70 dark:border-amber-800/60">
                                  Archived
                                </span>
                              )}
                            </div>
                            <div className="flex items-center gap-2 flex-wrap text-xs text-slate-600 dark:text-slate-400 mb-1">
                              <span>
                                {formatDateTime(scan.createdAt)}
                              </span>
                              {scan.totalVulnerabilities !== undefined && (
                                <span className="font-medium">
                                  {scan.totalVulnerabilities} vulnerabilities
                                </span>
                              )}
                            </div>
                            {tags.length > 0 && (
                              <div className="flex gap-1.5 flex-wrap mt-2">
                                {tags.map((tag: string, idx: number) => (
                                  <span
                                    key={idx}
                                    className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-full bg-purple-100 dark:bg-green-900 text-purple-700 dark:text-green-300"
                                  >
                                    {tag}
                                  </span>
                                ))}
                              </div>
                            )}
                          </div>
                          <div className="flex items-center gap-3 ml-4">
                            <div className={`flex items-center px-3 py-1.5 rounded-md ${statusConfig.bgColor}`}>
                              <StatusIcon className={`h-4 w-4 mr-1.5 ${statusConfig.color}`} />
                              <span className={`text-sm font-medium ${statusConfig.color}`}>
                                {statusConfig.label}
                              </span>
                            </div>
                            <ArrowRight className="h-5 w-5 text-slate-400" />
                          </div>
                        </div>
                      </Link>
                    )
                  })}
                </div>
              )}

            </div>
          )}
        </CardContent>
      </Card>

      {/* History Card */}
      <Card>
        <CardHeader>
          <div>
            <CardTitle>History Scans</CardTitle>
            <CardDescription>
              Completed, failed o cancelados - Showing {historyScans.length === 0 ? 0 : startIndex + 1}-{Math.min(endIndex, historyScans.length)} of {historyScans.length}
            </CardDescription>
          </div>
        </CardHeader>
        <CardContent>
          {historyScans.length === 0 ? (
            <div className="text-center py-6 text-slate-500">No history scans match your filters.</div>
          ) : (
            <div className="space-y-6">
              {Object.entries(groupedHistory).map(([groupName, groupScans]) => (
                <div key={groupName} className="space-y-3">
                  {groupBy !== 'none' && (
                    <div className="flex items-center gap-2 px-2">
                      <Tag className="h-4 w-4 text-purple-600" />
                      <h3 className="font-semibold text-slate-900">{groupName}</h3>
                      <span className="text-sm text-slate-500">({groupScans.length})</span>
                    </div>
                  )}
                  <div className="space-y-3">
                    {groupScans.map((scan) => {
                      const statusConfig = STATUS_CONFIG[scan.status as keyof typeof STATUS_CONFIG] ?? STATUS_CONFIG.UNKNOWN
                      const StatusIcon = statusConfig.icon
                      const tags = scan.tags ? JSON.parse(scan.tags) : []
                      const archived = !!scan.isArchived

                      return (
                        <Link
                          key={scan.id}
                          href={`/dashboard/scans/${scan.id}`}
                          className="block"
                        >
                          <div className="flex items-center justify-between p-4 border border-slate-200 dark:border-slate-700 rounded-lg hover:border-purple-300 dark:hover:border-green-500 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors">
                            <div className="flex-1 min-w-0">
                              <div className="flex items-center gap-2 mb-1">
                                <h4 className="font-medium text-slate-900 dark:text-white truncate">
                                  {scan.target}
                                </h4>
                                {scan.useAI && (
                                  <Sparkles className="h-4 w-4 text-purple-600 dark:text-green-500 flex-shrink-0" />
                                )}
                                {archived && (
                                  <span className="text-[11px] px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200 border border-amber-200/70 dark:border-amber-800/60">
                                    Archived
                                  </span>
                                )}
                              </div>
                              <div className="flex items-center gap-2 flex-wrap text-xs text-slate-600 dark:text-slate-400 mb-1">
                                <span>
                                  {formatDateTime(scan.createdAt)}
                                </span>
                                {scan.totalVulnerabilities !== undefined && (
                                  <span className="font-medium">
                                    {scan.totalVulnerabilities} vulnerabilities
                                  </span>
                                )}
                              </div>
                              {tags.length > 0 && (
                                <div className="flex gap-1.5 flex-wrap mt-2">
                                  {tags.map((tag: string, idx: number) => (
                                    <span
                                      key={idx}
                                      className="inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-full bg-purple-100 dark:bg-green-900 text-purple-700 dark:text-green-300"
                                    >
                                      {tag}
                                    </span>
                                  ))}
                                </div>
                              )}
                            </div>
                            <div className="flex items-center gap-3 ml-4">
                              <div className={`flex items-center px-3 py-1.5 rounded-md ${statusConfig.bgColor}`}>
                                <StatusIcon className={`h-4 w-4 mr-1.5 ${statusConfig.color}`} />
                                <span className={`text-sm font-medium ${statusConfig.color}`}>
                                  {statusConfig.label}
                                </span>
                              </div>
                              <div className="flex items-center gap-2">
                                {archived && (
                                  <Button
                                    size="sm"
                                    variant="outline"
                                    disabled={restoringId === scan.id || isDeleting}
                                    onClick={(e) => {
                                      e.preventDefault()
                                      e.stopPropagation()
                                      handleRestore(scan.id)
                                    }}
                                  >
                                    {restoringId === scan.id ? 'Restoring...' : 'Restore'}
                                  </Button>
                                )}
                                <ArrowRight className="h-5 w-5 text-slate-400" />
                              </div>
                            </div>
                          </div>
                        </Link>
                      )
                    })}
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Pagination Controls for history */}
          {totalPages > 1 && (
            <div className="flex items-center justify-between pt-6 border-t border-slate-200">
              <div className="text-sm text-slate-600">
                Page {currentPage} of {totalPages}
              </div>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                  disabled={currentPage === 1}
                >
                  <ChevronLeft className="h-4 w-4 mr-1" />
                  Previous
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                  disabled={currentPage === totalPages}
                >
                  Next
                  <ChevronRight className="h-4 w-4 ml-1" />
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
