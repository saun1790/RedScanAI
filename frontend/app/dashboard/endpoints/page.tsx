'use client'

import { useState, useEffect, useMemo } from 'react'
import { useSession } from 'next-auth/react'
import { formatDateTime as formatDate } from '@/lib/timezone'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Switch } from '@/components/ui/switch'
import { Checkbox } from '@/components/ui/checkbox'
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
  Globe,
  Plus,
  Trash2,
  Edit,
  Play,
  Calendar,
  CheckCircle2,
  XCircle,
  Loader2,
  Clock,
  Search,
  ChevronLeft,
  ChevronRight,
  Sparkles,
  Database,
  Zap,
  ExternalLink,
} from 'lucide-react'
import { toast } from 'sonner'
import { AIProvider } from '@/types'
import { fetchAIModels } from '@/lib/ai-models'

const DATABASES = [
  { id: 'mysql', name: 'MySQL' },
  { id: 'postgresql', name: 'PostgreSQL' },
  { id: 'mongodb', name: 'MongoDB' },
  { id: 'mssql', name: 'Microsoft SQL Server' },
  { id: 'oracle', name: 'Oracle' },
  { id: 'sqlite', name: 'SQLite' },
]

interface Endpoint {
  id: string
  name: string
  url: string
  type: string
  targetType: string | null
  technologies: string[]
  database: string | null
  isActive: boolean
  lastScannedAt: string | null
  totalScans: number
  createdAt: string
}

export default function EndpointsPage() {
  const { data: session } = useSession()
  const [endpoints, setEndpoints] = useState<Endpoint[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [editingEndpoint, setEditingEndpoint] = useState<Endpoint | null>(null)
  const [testingEndpoint, setTestingEndpoint] = useState<string | null>(null)
  
  // Check if user can use AI
  const userCanUseAI = session?.user?.canUseAI ?? false
  const userAIEnabled = session?.user?.aiAnalysisEnabled ?? false
  const canEnableAI = userCanUseAI && userAIEnabled
  
  // Scan configuration dialog
  const [scanDialogOpen, setScanDialogOpen] = useState(false)
  const [selectedScanEndpoint, setSelectedScanEndpoint] = useState<Endpoint | null>(null)
  const [aiProviders, setAiProviders] = useState<AIProvider[]>([])
  const [scanConfig, setScanConfig] = useState({
    useAI: false,
    aiProvider: '',
    aiModel: '',
    database: '',
    deepScan: false,
    useExploitAgent: false,
    agentMaxIterations: 5,
  })
  
  // Search and pagination state
  const [searchQuery, setSearchQuery] = useState('')
  const [currentPage, setCurrentPage] = useState(1)
  const ITEMS_PER_PAGE = 12
  
  const [formData, setFormData] = useState({
    name: '',
    url: '',
  })

  useEffect(() => {
    fetchEndpoints()
    loadAIProviders()
  }, [])

  const loadAIProviders = async () => {
    try {
      const providers = await fetchAIModels(true)
      setAiProviders(providers)
    } catch (err) {
      console.error('Error loading AI providers:', err)
    }
  }

  // Filter and paginate endpoints
  const filteredEndpoints = useMemo(() => {
    if (!searchQuery.trim()) return endpoints
    const query = searchQuery.toLowerCase()
    return endpoints.filter(ep => 
      ep.name.toLowerCase().includes(query) ||
      ep.url.toLowerCase().includes(query) ||
      ep.type.toLowerCase().includes(query) ||
      ep.technologies?.some(t => t.toLowerCase().includes(query))
    )
  }, [endpoints, searchQuery])

  const totalPages = Math.ceil(filteredEndpoints.length / ITEMS_PER_PAGE)
  
  const paginatedEndpoints = useMemo(() => {
    const start = (currentPage - 1) * ITEMS_PER_PAGE
    return filteredEndpoints.slice(start, start + ITEMS_PER_PAGE)
  }, [filteredEndpoints, currentPage])

  // Reset to page 1 when search changes
  useEffect(() => {
    setCurrentPage(1)
  }, [searchQuery])

  const fetchEndpoints = async () => {
    try {
      const res = await fetch('/api/endpoints')
      if (!res.ok) throw new Error('Failed to fetch endpoints')
      const data = await res.json()
      setEndpoints(data)
    } catch (error) {
      toast.error('Error loading endpoints')
    } finally {
      setIsLoading(false)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    
    try {
      const url = editingEndpoint 
        ? `/api/endpoints/${editingEndpoint.id}`
        : '/api/endpoints'
      
      const res = await fetch(url, {
        method: editingEndpoint ? 'PUT' : 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData),
      })
      
      if (!res.ok) {
        const data = await res.json()
        throw new Error(data.error || 'Failed to save endpoint')
      }
      
      toast.success(editingEndpoint ? 'Endpoint updated' : 'Endpoint created')
      setIsDialogOpen(false)
      resetForm()
      fetchEndpoints()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Error saving endpoint')
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('Are you sure you want to delete this endpoint?')) return
    
    try {
      const res = await fetch(`/api/endpoints/${id}`, { method: 'DELETE' })
      if (!res.ok) throw new Error('Failed to delete')
      toast.success('Endpoint deleted')
      fetchEndpoints()
    } catch (error) {
      toast.error('Error deleting endpoint')
    }
  }

  const handleTest = async (id: string) => {
    setTestingEndpoint(id)
    try {
      const res = await fetch(`/api/endpoints/${id}/test`, { method: 'POST' })
      const data = await res.json()
      
      if (data.reachable) {
        toast.success(`Endpoint reachable! Status: ${data.status_code}, Response: ${Math.round(data.response_time_ms)}ms`)
      } else {
        toast.error(`Endpoint unreachable: ${data.error}`)
      }
    } catch (error) {
      toast.error('Error testing endpoint')
    } finally {
      setTestingEndpoint(null)
    }
  }

  const handleScanNow = async (endpoint: Endpoint) => {
    setSelectedScanEndpoint(endpoint)
    setScanConfig({
      useAI: false,
      aiProvider: '',
      aiModel: '',
      database: endpoint.database || '',
      deepScan: false,
      useExploitAgent: false,
      agentMaxIterations: 5,
    })
    setScanDialogOpen(true)
  }

  const executeScan = async () => {
    if (!selectedScanEndpoint) return
    
    try {
      const res = await fetch('/api/scans', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target: selectedScanEndpoint.url,
          useAI: scanConfig.useAI,
          aiProvider: scanConfig.useAI ? scanConfig.aiProvider : undefined,
          aiModel: scanConfig.useAI ? scanConfig.aiModel : undefined,
          database: scanConfig.database || undefined,
          deepScan: scanConfig.deepScan,
          useExploitAgent: scanConfig.useExploitAgent,
          agentMaxIterations: scanConfig.agentMaxIterations,
          tags: selectedScanEndpoint.name,
          targetType: selectedScanEndpoint.targetType || 'web',
          technologies: selectedScanEndpoint.technologies || [],
        }),
      })
      
      if (!res.ok) throw new Error('Failed to start scan')
      
      const scan = await res.json()
      toast.success('Scan started!')
      setScanDialogOpen(false)
      window.location.href = `/dashboard/scans/${scan.id}`
    } catch (error) {
      toast.error('Error starting scan')
    }
  }

  const openEditDialog = (endpoint: Endpoint) => {
    setEditingEndpoint(endpoint)
    setFormData({
      name: endpoint.name,
      url: endpoint.url,
    })
    setIsDialogOpen(true)
  }

  const resetForm = () => {
    setEditingEndpoint(null)
    setFormData({
      name: '',
      url: '',
    })
  }



  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-8 w-8 animate-spin text-purple-600" />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Globe className="h-8 w-8 text-purple-600 dark:text-green-500" />
            Endpoints
          </h1>
          <p className="text-slate-600 dark:text-slate-400 mt-1">
            Manage your target endpoints for security scanning
          </p>
        </div>
        
        <Dialog open={isDialogOpen} onOpenChange={(open) => {
          setIsDialogOpen(open)
          if (!open) resetForm()
        }}>
          <DialogTrigger asChild>
            <Button className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700">
              <Plus className="h-4 w-4 mr-2" />
              Add Endpoint
            </Button>
          </DialogTrigger>
          <DialogContent className="sm:max-w-[500px]">
            <DialogHeader>
              <DialogTitle>
                {editingEndpoint ? 'Edit Endpoint' : 'Add New Endpoint'}
              </DialogTitle>
              <DialogDescription>
                Add a URL, domain, or IP address to scan later
              </DialogDescription>
            </DialogHeader>
            
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="name">Name *</Label>
                <Input
                  id="name"
                  placeholder="e.g., SIJEC, Portal Cajamag"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  required
                />
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="url">URL / Domain / IP *</Label>
                <Input
                  id="url"
                  placeholder="https://example.com or 192.168.1.1"
                  value={formData.url}
                  onChange={(e) => setFormData({ ...formData, url: e.target.value })}
                  required
                />
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Accepts: https://example.com, example.com, 192.168.1.1:8080
                </p>
              </div>
              
              <DialogFooter>
                <Button type="button" variant="outline" onClick={() => setIsDialogOpen(false)}>
                  Cancel
                </Button>
                <Button type="submit" className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700">
                  {editingEndpoint ? 'Update' : 'Add Endpoint'}
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* Search Bar */}
      {endpoints.length > 0 && (
        <div className="flex items-center gap-4">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
            <Input
              placeholder="Search by name, URL, type or technology..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10"
            />
          </div>
          <span className="text-sm text-slate-500 dark:text-slate-400">
            {filteredEndpoints.length} of {endpoints.length} endpoints
          </span>
        </div>
      )}

      {endpoints.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <Globe className="h-12 w-12 text-slate-400 mb-4" />
            <h3 className="text-lg font-medium text-slate-900 dark:text-white">No endpoints yet</h3>
            <p className="text-slate-600 dark:text-slate-300 mb-4">Add your first endpoint to start scanning</p>
            <Button onClick={() => setIsDialogOpen(true)} className="bg-purple-600 hover:bg-purple-700">
              <Plus className="h-4 w-4 mr-2" />
              Add Endpoint
            </Button>
          </CardContent>
        </Card>
      ) : (
        <>
          {filteredEndpoints.length === 0 ? (
            <Card>
              <CardContent className="flex flex-col items-center justify-center py-12">
                <Search className="h-12 w-12 text-slate-400 mb-4" />
                <h3 className="text-lg font-medium text-slate-900 dark:text-white">No endpoints found</h3>
                <p className="text-slate-600 dark:text-slate-400 mb-4">Try a different search term</p>
                <Button variant="outline" onClick={() => setSearchQuery('')}>
                  Clear Search
                </Button>
              </CardContent>
            </Card>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {paginatedEndpoints.map((endpoint) => (
            <Card key={endpoint.id} className="hover:shadow-md transition-shadow">
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-2">
                    <div className="w-10 h-10 rounded-full bg-purple-100 flex items-center justify-center">
                      <Globe className="h-5 w-5 text-purple-600" />
                    </div>
                    <div>
                      <CardTitle className="text-lg">{endpoint.name}</CardTitle>
                      <div className="flex items-center gap-1.5">
                        <CardDescription className="text-xs truncate max-w-[160px]">
                          {endpoint.url}
                        </CardDescription>
                        <a
                          href={endpoint.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-slate-400 hover:text-purple-600 dark:hover:text-green-400 transition-colors flex-shrink-0"
                          title="Open in new tab"
                          onClick={(e) => e.stopPropagation()}
                        >
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      </div>
                    </div>
                  </div>
                  <span className={`text-xs px-2 py-1 rounded-full ${
                    endpoint.type === 'IP' ? 'bg-orange-100 text-orange-700' :
                    endpoint.type === 'DOMAIN' ? 'bg-blue-100 text-blue-700' :
                    'bg-green-100 text-green-700'
                  }`}>
                    {endpoint.type}
                  </span>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-1">
                  {endpoint.technologies?.map((tech) => (
                    <span key={tech} className="text-xs bg-slate-100 text-slate-600 px-2 py-0.5 rounded">
                      {tech}
                    </span>
                  ))}
                  {endpoint.database && (
                    <span className="text-xs bg-blue-100 text-blue-600 px-2 py-0.5 rounded">
                      {endpoint.database}
                    </span>
                  )}
                </div>
                
                <div className="flex items-center gap-4 text-sm text-slate-500">
                  <span className="flex items-center gap-1">
                    <Play className="h-3 w-3" />
                    {endpoint.totalScans} scans
                  </span>
                  {endpoint.lastScannedAt && (
                    <span className="flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      {formatDate(endpoint.lastScannedAt)}
                    </span>
                  )}
                </div>
                
                <div className="flex gap-2 pt-2 border-t">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => handleTest(endpoint.id)}
                    disabled={testingEndpoint === endpoint.id}
                  >
                    {testingEndpoint === endpoint.id ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <CheckCircle2 className="h-4 w-4" />
                    )}
                  </Button>
                  <Button
                    size="sm"
                    className="flex-1 bg-purple-600 hover:bg-purple-700"
                    onClick={() => handleScanNow(endpoint)}
                  >
                    <Play className="h-4 w-4 mr-1" />
                    Scan Now
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => window.location.href = `/dashboard/schedule?endpoint=${endpoint.id}`}
                  >
                    <Calendar className="h-4 w-4" />
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => openEditDialog(endpoint)}
                  >
                    <Edit className="h-4 w-4" />
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    className="text-red-600 hover:text-red-700"
                    onClick={() => handleDelete(endpoint.id)}
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
            </div>
          )}

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-between pt-4 border-t dark:border-slate-700">
              <span className="text-sm text-slate-600 dark:text-slate-400">
                Page {currentPage} of {totalPages}
              </span>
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
                
                {/* Page numbers */}
                <div className="flex items-center gap-1">
                  {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                    let pageNum: number
                    if (totalPages <= 5) {
                      pageNum = i + 1
                    } else if (currentPage <= 3) {
                      pageNum = i + 1
                    } else if (currentPage >= totalPages - 2) {
                      pageNum = totalPages - 4 + i
                    } else {
                      pageNum = currentPage - 2 + i
                    }
                    return (
                      <Button
                        key={pageNum}
                        variant={currentPage === pageNum ? 'default' : 'outline'}
                        size="sm"
                        className={`w-8 h-8 p-0 ${currentPage === pageNum ? 'bg-purple-600 dark:bg-green-600' : ''}`}
                        onClick={() => setCurrentPage(pageNum)}
                      >
                        {pageNum}
                      </Button>
                    )
                  })}
                </div>
                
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
        </>
      )}

      {/* Scan Configuration Dialog */}
      <Dialog open={scanDialogOpen} onOpenChange={setScanDialogOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Configure Scan</DialogTitle>
            <DialogDescription>
              Configure scan options for {selectedScanEndpoint?.name}
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-6 py-4">
            {/* AI Analysis */}
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label className="flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-purple-600" />
                    AI-Powered Analysis
                  </Label>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Enhanced vulnerability detection and recommendations
                  </p>
                  {!canEnableAI && (
                    <p className="text-sm text-red-600 dark:text-red-400 mt-1 font-medium">
                      ⚠️ AI analysis is not available for your account.
                    </p>
                  )}
                </div>
                <Switch
                  checked={scanConfig.useAI}
                  onCheckedChange={(checked) => setScanConfig(prev => ({ ...prev, useAI: checked }))}
                  disabled={!canEnableAI}
                />
              </div>

              {scanConfig.useAI && (
                <div className="grid grid-cols-2 gap-4 pl-6 border-l-2 border-purple-200 dark:border-purple-900">
                  <div className="space-y-2">
                    <Label>AI Provider</Label>
                    <select
                      value={scanConfig.aiProvider}
                      onChange={(e) => setScanConfig(prev => ({ ...prev, aiProvider: e.target.value, aiModel: '' }))}
                      className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 rounded-md bg-white dark:bg-slate-800"
                    >
                      <option value="">Select Provider</option>
                      {aiProviders.map(provider => (
                        <option key={provider.id} value={provider.id}>
                          {provider.name}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="space-y-2">
                    <Label>AI Model</Label>
                    <select
                      value={scanConfig.aiModel}
                      onChange={(e) => setScanConfig(prev => ({ ...prev, aiModel: e.target.value }))}
                      disabled={!scanConfig.aiProvider}
                      className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 rounded-md bg-white dark:bg-slate-800 disabled:opacity-50"
                    >
                      <option value="">Select Model</option>
                      {scanConfig.aiProvider && aiProviders.find(p => p.id === scanConfig.aiProvider)?.models.map(model => (
                        <option key={model.id} value={model.id}>
                          {model.name}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              )}
            </div>

            {/* Database */}
            <div className="space-y-2">
              <Label className="flex items-center gap-2">
                <Database className="h-4 w-4 text-blue-600" />
                Database Type (Optional)
              </Label>
              <select
                value={scanConfig.database}
                onChange={(e) => setScanConfig(prev => ({ ...prev, database: e.target.value }))}
                className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 rounded-md bg-white dark:bg-slate-800"
              >
                <option value="">Auto-detect</option>
                {DATABASES.map(db => (
                  <option key={db.id} value={db.id}>
                    {db.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Deep Scan */}
            <div className="flex items-center justify-between">
              <div className="space-y-0.5">
                <Label className="flex items-center gap-2">
                  <Zap className="h-4 w-4 text-yellow-600" />
                  Deep Scan Mode
                </Label>
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  More comprehensive testing (takes longer)
                </p>
              </div>
              <Switch
                checked={scanConfig.deepScan}
                onCheckedChange={(checked) => setScanConfig(prev => ({ ...prev, deepScan: checked }))}
              />
            </div>

            {/* Exploit Agent Mode */}
            {scanConfig.useAI && scanConfig.aiProvider && scanConfig.aiModel && (
              <div className="space-y-4 p-4 bg-red-50 dark:bg-red-900/20 border-2 border-red-200 dark:border-red-700 rounded-lg">
                <div className="flex items-start gap-3">
                  <Checkbox
                    id="useExploitAgent"
                    checked={scanConfig.useExploitAgent}
                    onCheckedChange={(checked) =>
                      setScanConfig(prev => ({ ...prev, useExploitAgent: checked === true }))
                    }
                    className="mt-1"
                  />
                  <div className="flex-1">
                    <Label htmlFor="useExploitAgent" className="text-base font-semibold text-red-700 dark:text-red-300 flex items-center gap-2">
                      🤖 Enable Exploit Agent Mode
                    </Label>
                    <p className="text-sm text-red-600 dark:text-red-400 mt-1">
                      <strong>Advanced:</strong> AI executes real commands to validate vulnerabilities.
                    </p>
                  </div>
                </div>
                
                {scanConfig.useExploitAgent && (
                  <div className="mt-4 space-y-2">
                    <Label className="text-sm font-medium">Max iterations per vulnerability</Label>
                    <select
                      value={scanConfig.agentMaxIterations}
                      onChange={(e) => setScanConfig(prev => ({ ...prev, agentMaxIterations: parseInt(e.target.value) }))}
                      className="w-full p-2 rounded border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800"
                    >
                      <option value={3}>3 iterations (Fast)</option>
                      <option value={5}>5 iterations (Balanced)</option>
                      <option value={8}>8 iterations (Thorough)</option>
                      <option value={10}>10 iterations (Deep)</option>
                    </select>
                  </div>
                )}
              </div>
            )}
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setScanDialogOpen(false)}>
              Cancel
            </Button>
            <Button 
              onClick={executeScan}
              className="bg-purple-600 hover:bg-purple-700"
              disabled={scanConfig.useAI && (!scanConfig.aiProvider || !scanConfig.aiModel)}
            >
              <Play className="h-4 w-4 mr-2" />
              Start Scan
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
