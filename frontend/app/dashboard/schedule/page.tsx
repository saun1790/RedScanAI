'use client'

import { useState, useEffect } from 'react'
import { useSearchParams } from 'next/navigation'
import { useSession } from 'next-auth/react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Checkbox } from '@/components/ui/checkbox'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
  DialogFooter,
} from '@/components/ui/dialog'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import {
  Calendar,
  Plus,
  Trash2,
  Clock,
  Loader2,
  Globe,
  Sparkles,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Play,
} from 'lucide-react'
import { toast } from 'sonner'
import { getAIProvidersAsync, getProviderModels } from '@/lib/ai-models'
import { AIProvider } from '@/types'
import AgentSelector from '@/components/ai/AgentSelector'

interface Endpoint {
  id: string
  name: string
  url: string
  type: string
  targetType: string | null
  technologies: string[]
  database: string | null
}

interface ScheduledScan {
  id: string
  endpointId: string
  endpointName: string | null
  endpointUrl: string | null
  scheduledAt: string
  timezone: string
  status: string
  celeryTaskId: string | null
  scanId: string | null
  createdAt: string
}

export default function SchedulePage() {
  const { data: session } = useSession()
  const searchParams = useSearchParams()
  const preselectedEndpoint = searchParams.get('endpoint')
  
  // Check if user can use AI
  const userCanUseAI = session?.user?.canUseAI ?? false
  const userAIEnabled = session?.user?.aiAnalysisEnabled ?? false
  const canEnableAI = userCanUseAI && userAIEnabled
  
  const [endpoints, setEndpoints] = useState<Endpoint[]>([])
  const [scheduledScans, setScheduledScans] = useState<ScheduledScan[]>([])
  const [aiProviders, setAiProviders] = useState<AIProvider[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [isClearing, setIsClearing] = useState(false)
  const [isClearDialogOpen, setIsClearDialogOpen] = useState(false)
  const [clearStatuses, setClearStatuses] = useState<string[]>(['COMPLETED', 'CANCELLED', 'FAILED'])
  
  const [formData, setFormData] = useState({
    endpointId: preselectedEndpoint || '',
    scheduledDate: '',
    scheduledTime: '',
    timezone: process.env.NEXT_PUBLIC_TIMEZONE || Intl.DateTimeFormat().resolvedOptions().timeZone,
    deepScan: false,
    useAI: false,
    aiProvider: '',
    aiModel: '',
    aiAgentId: 'passive-recon-v1', // Default agent
    useExploitAgent: false,
    agentMaxIterations: 5,
  })

  // Get models for selected provider from aiProviders state
  const selectedProviderModels = formData.aiProvider
    ? aiProviders.find(p => p.id === formData.aiProvider)?.models || []
    : []

  useEffect(() => {
    fetchData()
    // Fetch AI providers on mount
    getAIProvidersAsync().then(setAiProviders)
  }, [])

  useEffect(() => {
    const interval = setInterval(fetchData, 15000)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    if (preselectedEndpoint) {
      setFormData(prev => ({ ...prev, endpointId: preselectedEndpoint }))
      setIsDialogOpen(true)
    }
  }, [preselectedEndpoint])

  const toggleClearStatus = (status: string) => {
    setClearStatuses((prev) =>
      prev.includes(status) ? prev.filter((s) => s !== status) : [...prev, status]
    )
  }

  const fetchData = async () => {
    try {
      const [endpointsRes, scheduledRes] = await Promise.all([
        fetch('/api/endpoints'),
        fetch('/api/scans/scheduled?include_completed=true'),
      ])
      
      if (endpointsRes.ok) {
        setEndpoints(await endpointsRes.json())
      }
      if (scheduledRes.ok) {
        setScheduledScans(await scheduledRes.json())
      }
    } catch (error) {
      toast.error('Error loading data')
    } finally {
      setIsLoading(false)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!formData.endpointId || !formData.scheduledDate || !formData.scheduledTime) {
      toast.error('Please fill all required fields')
      return
    }

    if (formData.useAI && (!formData.aiProvider || !formData.aiModel)) {
      toast.error('Select an AI provider and model')
      return
    }
    
    setIsSaving(true)
    
    try {
      // Combine date and time - interpret as local timezone
      // Create date in local timezone by using the Date constructor with local time parts
      const [year, month, day] = formData.scheduledDate.split('-').map(Number)
      const [hours, minutes] = formData.scheduledTime.split(':').map(Number)
      const scheduledAt = new Date(year, month - 1, day, hours, minutes, 0)
      
      // Validate it's in the future (comparing local times)
      const nowLocal = new Date()
      if (scheduledAt.getTime() <= nowLocal.getTime()) {
        toast.error('Scheduled time must be in the future')
        setIsSaving(false)
        return
      }
      
      // API keys are now global - backend will handle them
      // Format as ISO string but backend will interpret it in user's timezone
      const res = await fetch('/api/scans/schedule', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          endpointId: formData.endpointId,
          scheduledAt: `${formData.scheduledDate}T${formData.scheduledTime}:00`,
          timezone: formData.timezone,
          deepScan: formData.deepScan,
          useAI: formData.useAI,
          aiProvider: formData.aiProvider || null,
          aiModel: formData.aiModel || null,
          aiAgentId: formData.aiAgentId || 'passive-recon-v1',
          useExploitAgent: formData.useExploitAgent || false,
          agentMaxIterations: formData.agentMaxIterations || 5,
        }),
      })
      
      if (!res.ok) {
        const data = await res.json()
        throw new Error(data.error || data.detail || 'Failed to schedule scan')
      }
      
      toast.success('Scan scheduled successfully!')
      setIsDialogOpen(false)
      resetForm()
      fetchData()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Error scheduling scan')
    } finally {
      setIsSaving(false)
    }
  }

  const handleCancel = async (id: string) => {
    try {
      const res = await fetch(`/api/scans/scheduled/${id}`, { method: 'DELETE' })
      if (!res.ok) {
        const data = await res.json()
        throw new Error(data.error || 'Failed to cancel')
      }
      toast.success('Scheduled scan cancelled successfully')
      fetchData()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Error cancelling scheduled scan')
    }
  }

  const handleDelete = async (id: string) => {
    try {
      const res = await fetch(`/api/scans/scheduled/${id}`, { method: 'DELETE' })
      if (!res.ok) {
        const data = await res.json()
        throw new Error(data.error || 'Failed to delete')
      }
      toast.success('Scheduled scan deleted from history')
      fetchData()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Error deleting scheduled scan')
    }
  }

  const handleBulkClear = async () => {
    if (clearStatuses.length === 0) {
      toast.error('Select at least one status to clear')
      return
    }

    setIsClearing(true)
    try {
      const params = new URLSearchParams()
      params.set('status', clearStatuses.join(','))

      const needsForce = clearStatuses.some((s) => ['RUNNING', 'PENDING', 'QUEUED'].includes(s))
      if (needsForce) {
        params.set('force', 'true')
      }

      const res = await fetch(`/api/scans/scheduled?${params.toString()}`, {
        method: 'DELETE',
      })

      if (!res.ok) {
        const data = await res.json()
        throw new Error(data.error || 'Failed to clear history')
      }

      const result = await res.json()
      toast.success(`Cleared ${result.deleted} item(s) from history`)
      setIsClearDialogOpen(false)
      fetchData()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Error clearing history')
    } finally {
      setIsClearing(false)
    }
  }

  const resetForm = () => {
    setFormData({
      endpointId: '',
      scheduledDate: '',
      scheduledTime: '',
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      deepScan: false,
      useAI: false,
      aiProvider: '',
      aiModel: '',
      aiAgentId: 'passive-recon-v1',
      useExploitAgent: false,
      agentMaxIterations: 5,
    })
  }

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'PENDING':
      case 'QUEUED':
        return (
          <span className="flex items-center gap-1 text-xs bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400 px-2 py-1 rounded-full">
            <Clock className="h-3 w-3" />
            {status}
          </span>
        )
      case 'RUNNING':
        return (
          <span className="flex items-center gap-1 text-xs bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-400 px-2 py-1 rounded-full">
            <Play className="h-3 w-3" />
            Running
          </span>
        )
      case 'COMPLETED':
        return (
          <span className="flex items-center gap-1 text-xs bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 px-2 py-1 rounded-full">
            <CheckCircle2 className="h-3 w-3" />
            Completed
          </span>
        )
      case 'CANCELLED':
        return (
          <span className="flex items-center gap-1 text-xs bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 px-2 py-1 rounded-full">
            <XCircle className="h-3 w-3" />
            Cancelled
          </span>
        )
      case 'FAILED':
        return (
          <span className="flex items-center gap-1 text-xs bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400 px-2 py-1 rounded-full">
            <AlertCircle className="h-3 w-3" />
            Failed
          </span>
        )
      default:
        return (
          <span className="text-xs bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 px-2 py-1 rounded-full">
            {status}
          </span>
        )
    }
  }

  const formatScheduledTime = (isoString: string) => {
    const date = new Date(isoString)
    return date.toLocaleString()
  }

  const getTimeUntil = (isoString: string) => {
    const date = new Date(isoString)
    const now = new Date()
    const diff = date.getTime() - now.getTime()
    
    if (diff < 0) return 'Past'
    
    const hours = Math.floor(diff / (1000 * 60 * 60))
    const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60))
    
    if (hours > 24) {
      const days = Math.floor(hours / 24)
      return `in ${days} day${days > 1 ? 's' : ''}`
    }
    if (hours > 0) {
      return `in ${hours}h ${minutes}m`
    }
    return `in ${minutes} min`
  }

  // Get today's date in YYYY-MM-DD format for min date (LOCAL timezone, not UTC)
  const now = new Date()
  const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-8 w-8 animate-spin text-purple-600 dark:text-green-500" />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Calendar className="h-8 w-8 text-purple-600 dark:text-green-500" />
            Schedule
          </h1>
          <p className="text-slate-600 dark:text-slate-400 mt-1">
            Schedule scans to run at a specific time
          </p>
        </div>
        
        <Dialog open={isDialogOpen} onOpenChange={(open) => {
          setIsDialogOpen(open)
          if (!open) resetForm()
        }}>
          <DialogTrigger asChild>
            <Button className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700" disabled={endpoints.length === 0}>
              <Plus className="h-4 w-4 mr-2" />
              Schedule Scan
            </Button>
          </DialogTrigger>
          <DialogContent className="sm:max-w-[500px]">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2">
                <Calendar className="h-5 w-5 text-purple-600 dark:text-green-500" />
                Schedule New Scan
              </DialogTitle>
              <DialogDescription>
                The scan will automatically start at the scheduled time
              </DialogDescription>
            </DialogHeader>
            
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <Label className="dark:text-slate-300">Endpoint *</Label>
                <Select
                  value={formData.endpointId}
                  onValueChange={(value) => setFormData({ ...formData, endpointId: value })}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select endpoint" />
                  </SelectTrigger>
                  <SelectContent>
                    {endpoints.map((ep) => (
                      <SelectItem key={ep.id} value={ep.id}>
                        <div className="flex items-center gap-2">
                          <Globe className="h-4 w-4" />
                          <span>{ep.name}</span>
                          <span className="text-xs text-slate-400">({ep.url})</span>
                        </div>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                {endpoints.length === 0 && (
                  <p className="text-xs text-orange-600 dark:text-orange-400">
                    No endpoints yet. <a href="/dashboard/endpoints" className="underline hover:text-orange-700 dark:hover:text-orange-300">Add one first</a>
                  </p>
                )}
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="date" className="dark:text-slate-300">Date *</Label>
                  <Input
                    id="date"
                    type="date"
                    min={today}
                    value={formData.scheduledDate}
                    onChange={(e) => setFormData({ ...formData, scheduledDate: e.target.value })}
                    className="dark:bg-slate-700 dark:border-slate-600 dark:text-white dark:[color-scheme:dark]"
                    required
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="time" className="dark:text-slate-300">Time *</Label>
                  <Input
                    id="time"
                    type="time"
                    value={formData.scheduledTime}
                    onChange={(e) => setFormData({ ...formData, scheduledTime: e.target.value })}
                    className="dark:bg-slate-700 dark:border-slate-600 dark:text-white dark:[color-scheme:dark]"
                    required
                  />
                </div>
              </div>

              {/* Deep scan toggle */}
              <div className="flex items-start justify-between p-4 border-2 border-dashed border-slate-200 dark:border-slate-700 rounded-lg bg-slate-50 dark:bg-slate-800/40">
                <div className="space-y-1 flex-1">
                  <Label htmlFor="deepScan" className="text-base font-semibold dark:text-slate-100">
                    Enable Deep Scan
                  </Label>
                  <p className="text-sm text-slate-600 dark:text-slate-400">
                    Uses broader wordlists, more ports, and longer timeouts. Slower but more exhaustive.
                  </p>
                </div>
                <Switch
                  id="deepScan"
                  checked={formData.deepScan}
                  onCheckedChange={(checked) => setFormData({ ...formData, deepScan: checked })}
                />
              </div>
              
              {/* Timezone hidden - system uses UTC-5 Colombia */}
              <input type="hidden" value={formData.timezone} />
              
              <div className="border-t dark:border-slate-700 pt-4">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <Sparkles className="h-5 w-5 text-purple-600 dark:text-green-500" />
                    <div className="flex-1">
                      <Label htmlFor="ai" className="font-medium dark:text-slate-200">AI Analysis</Label>
                      {!canEnableAI && (
                        <p className="text-xs text-red-600 dark:text-red-400 mt-1">
                          ⚠️ AI analysis is not available for your account.
                        </p>
                      )}
                    </div>
                  </div>
                  <Switch
                    id="ai"
                    checked={formData.useAI}
                    onCheckedChange={(checked) => setFormData({
                      ...formData,
                      useAI: checked,
                      aiProvider: checked ? formData.aiProvider : '',
                      aiModel: checked ? formData.aiModel : '',
                      aiAgentId: checked ? formData.aiAgentId : 'passive-recon-v1',
                      useExploitAgent: checked ? formData.useExploitAgent : false
                    })}
                    disabled={!canEnableAI}
                  />
                </div>
                
                {formData.useAI && (
                  <div className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div className="space-y-2">
                        <Label className="dark:text-slate-300">AI Provider</Label>
                        <Select
                          value={formData.aiProvider}
                          onValueChange={(value) => setFormData({
                            ...formData,
                            aiProvider: value,
                            aiModel: ''
                          })}
                        >
                          <SelectTrigger>
                            <SelectValue placeholder="Select provider" />
                          </SelectTrigger>
                          <SelectContent>
                            {aiProviders.map((p) => (
                              <SelectItem key={p.id} value={p.id}>
                                {p.name}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </div>
                      <div className="space-y-2">
                        <Label className="dark:text-slate-300">Model</Label>
                        <Select
                          value={formData.aiModel}
                          onValueChange={(value) => setFormData({ ...formData, aiModel: value })}
                          disabled={!formData.aiProvider}
                        >
                          <SelectTrigger>
                            <SelectValue placeholder="Select model" />
                          </SelectTrigger>
                          <SelectContent>
                            {selectedProviderModels.map((m) => (
                              <SelectItem key={m.id} value={m.id}>
                                {m.name}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </div>
                    </div>

                    {/* AI Agent Selector */}
                    {formData.aiProvider && formData.aiModel && (
                      <div className="space-y-4 pt-4 border-t dark:border-slate-700">
                        <div className="space-y-2">
                          <Label className="dark:text-slate-300">AI Agent</Label>
                          <AgentSelector
                            value={formData.aiAgentId}
                            onChange={(agentId) => setFormData({ ...formData, aiAgentId: agentId })}
                          />
                        </div>

                        {/* Exploit Agent Mode */}
                        <div className="space-y-4 p-4 bg-red-50 dark:bg-red-900/20 border-2 border-red-200 dark:border-red-700 rounded-lg">
                          <div className="flex items-start gap-3">
                            <Checkbox
                              id="useExploitAgent"
                              checked={formData.useExploitAgent}
                              onCheckedChange={(checked) =>
                                setFormData({ ...formData, useExploitAgent: checked === true })
                              }
                              className="mt-1"
                            />
                            <div className="flex-1">
                              <Label htmlFor="useExploitAgent" className="text-base font-semibold text-red-700 dark:text-red-300 flex items-center gap-2">
                                🤖 Enable Exploit Agent Mode
                              </Label>
                              <p className="text-sm text-red-600 dark:text-red-400 mt-1">
                                <strong>Advanced:</strong> The AI will EXECUTE real commands to validate vulnerabilities.
                                More accurate but takes longer.
                              </p>
                            </div>
                          </div>

                          {formData.useExploitAgent && (
                            <div className="mt-4 space-y-2">
                              <Label className="text-sm font-medium">Max iterations per vulnerability</Label>
                              <select
                                value={formData.agentMaxIterations}
                                onChange={(e) => setFormData({ ...formData, agentMaxIterations: parseInt(e.target.value) })}
                                className="w-full p-2 rounded border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800"
                              >
                                <option value={3}>3 iterations (Fast)</option>
                                <option value={5}>5 iterations (Balanced)</option>
                                <option value={8}>8 iterations (Thorough)</option>
                                <option value={10}>10 iterations (Deep)</option>
                              </select>
                              <p className="text-xs text-slate-500">
                                More iterations = deeper exploitation, longer scan time, higher API costs.
                              </p>
                            </div>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
              
              <DialogFooter>
                <Button type="button" variant="outline" onClick={() => setIsDialogOpen(false)}>
                  Cancel
                </Button>
                <Button 
                  type="submit" 
                  className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700"
                  disabled={isSaving || (formData.useAI && (!formData.aiProvider || !formData.aiModel))}
                >
                  {isSaving ? (
                    <>
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                      Scheduling...
                    </>
                  ) : (
                    <>
                      <Calendar className="h-4 w-4 mr-2" />
                      Schedule Scan
                    </>
                  )}
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {endpoints.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <Globe className="h-12 w-12 text-slate-400 dark:text-slate-500 mb-4" />
            <h3 className="text-lg font-medium text-slate-900 dark:text-white">No endpoints available</h3>
            <p className="text-slate-600 dark:text-slate-400 mb-4">Add endpoints first to schedule scans</p>
            <Button onClick={() => window.location.href = '/dashboard/endpoints'} className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700">
              <Plus className="h-4 w-4 mr-2" />
              Add Endpoint
            </Button>
          </CardContent>
        </Card>
      ) : scheduledScans.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <Calendar className="h-12 w-12 text-slate-400 dark:text-slate-500 mb-4" />
            <h3 className="text-lg font-medium text-slate-900 dark:text-white">No scheduled scans</h3>
            <p className="text-slate-600 dark:text-slate-400 mb-4">Schedule your first scan to run automatically</p>
            <Button onClick={() => setIsDialogOpen(true)} className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700">
              <Plus className="h-4 w-4 mr-2" />
              Schedule Scan
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {/* Pending scans */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 dark:text-white">
                <Clock className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                Upcoming Scans
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="divide-y dark:divide-slate-700">
                {scheduledScans
                  .filter(s => s.status === 'PENDING' || s.status === 'QUEUED')
                  .map((scan) => (
                    <div key={scan.id} className="py-4 flex items-center justify-between">
                      <div className="flex items-center gap-4">
                        <div className="w-10 h-10 rounded-full bg-purple-100 dark:bg-green-900/30 flex items-center justify-center">
                          <Globe className="h-5 w-5 text-purple-600 dark:text-green-400" />
                        </div>
                        <div>
                          <p className="font-medium dark:text-white">{scan.endpointName || 'Unknown'}</p>
                          <p className="text-sm text-slate-500 dark:text-slate-400">{scan.endpointUrl}</p>
                        </div>
                      </div>
                      <div className="flex items-center gap-4">
                        <div className="text-right">
                          <p className="text-sm font-medium dark:text-white">{formatScheduledTime(scan.scheduledAt)}</p>
                        </div>
                        {getStatusBadge(scan.status)}
                        <Button
                          size="sm"
                          variant="outline"
                          className="text-red-600 hover:text-red-700 dark:text-red-400 dark:hover:text-red-300 dark:hover:bg-red-900/20"
                          onClick={() => handleCancel(scan.id)}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  ))}
                {scheduledScans.filter(s => s.status === 'PENDING' || s.status === 'QUEUED').length === 0 && (
                  <p className="text-slate-500 dark:text-slate-400 py-4 text-center">No upcoming scans</p>
                )}
              </div>
            </CardContent>
          </Card>

          {/* History - RUNNING, COMPLETED, CANCELLED, FAILED */}
          {scheduledScans.filter(s => !['PENDING', 'QUEUED'].includes(s.status)).length > 0 && (
            <Card className="w-full">
              <CardHeader className="p-6 pb-4">
                <div className="flex items-center gap-2">
                  <CheckCircle2 className="h-5 w-5 text-green-600 dark:text-green-400" />
                  <CardTitle className="dark:text-white">History</CardTitle>
                  <div className="ml-auto">
                    <Dialog open={isClearDialogOpen} onOpenChange={setIsClearDialogOpen}>
                      <DialogTrigger asChild>
                        <Button variant="outline" size="sm" className="gap-2">
                          <Trash2 className="h-4 w-4" />
                          Clear history
                        </Button>
                      </DialogTrigger>
                      <DialogContent className="sm:max-w-md">
                        <DialogHeader>
                          <DialogTitle>Clear history</DialogTitle>
                          <DialogDescription>
                            Select which statuses to remove. Running items will be cancelled before removal.
                          </DialogDescription>
                        </DialogHeader>

                        <div className="space-y-3 pt-2">
                          {[{ id: 'RUNNING', label: 'Running', helper: 'Cancels the active scan before removing' },
                            { id: 'COMPLETED', label: 'Completed' },
                            { id: 'CANCELLED', label: 'Cancelled' },
                            { id: 'FAILED', label: 'Failed' }].map((opt) => (
                            <label key={opt.id} className="flex items-start gap-3 p-2 rounded-md border border-slate-200 dark:border-slate-700">
                              <Checkbox
                                checked={clearStatuses.includes(opt.id)}
                                onCheckedChange={() => toggleClearStatus(opt.id)}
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

                        <DialogFooter className="mt-4">
                          <Button variant="outline" type="button" onClick={() => setIsClearDialogOpen(false)}>
                            Cancel
                          </Button>
                          <Button onClick={handleBulkClear} disabled={isClearing} className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700">
                            {isClearing ? (
                              <>
                                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                                Clearing...
                              </>
                            ) : (
                              <>
                                <Trash2 className="h-4 w-4 mr-2" />
                                Clear selected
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
                <div className="divide-y dark:divide-slate-700">
                  {scheduledScans
                    .filter(s => !['PENDING', 'QUEUED'].includes(s.status))
                    .map((scan) => (
                      <div key={scan.id} className="py-4 flex items-center justify-between">
                        <div className="flex items-center gap-4">
                          <div className="w-10 h-10 rounded-full bg-slate-100 dark:bg-slate-700 flex items-center justify-center">
                            <Globe className="h-5 w-5 text-slate-600 dark:text-slate-400" />
                          </div>
                          <div>
                            <p className="font-medium dark:text-white">{scan.endpointName || 'Unknown'}</p>
                            <p className="text-sm text-slate-500 dark:text-slate-400">{scan.endpointUrl}</p>
                          </div>
                        </div>
                        <div className="flex items-center gap-4">
                          <div className="text-right">
                            <p className="text-sm font-medium dark:text-white">{formatScheduledTime(scan.scheduledAt)}</p>
                          </div>
                          {getStatusBadge(scan.status)}
                          {scan.scanId && (
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => window.location.href = `/dashboard/scans/${scan.scanId}`}
                            >
                              View
                            </Button>
                          )}
                          {['COMPLETED', 'CANCELLED', 'FAILED'].includes(scan.status) && (
                            <Button
                              size="sm"
                              variant="outline"
                              className="text-red-600 hover:text-red-700 dark:text-red-400 dark:hover:text-red-300 dark:hover:bg-red-900/20"
                              onClick={() => handleDelete(scan.id)}
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          )}
                        </div>
                      </div>
                    ))}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </div>
  )
}
