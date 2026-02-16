'use client'

import { useState, useEffect } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { useSession } from 'next-auth/react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { ArrowLeft, Sparkles, Shield, Database, Globe, Code, Zap, CheckCircle2, Clock, Bookmark, ChevronDown, Plus, X, Loader2 } from 'lucide-react'
import Link from 'next/link'
import { getAIProviders, getProviderModels, fetchAIModels } from '@/lib/ai-models'
import { AIProvider } from '@/types'
import { Switch } from '@/components/ui/switch'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { toast } from 'sonner'
import AgentSelector from '@/components/ai/AgentSelector'

interface Endpoint {
  id: string;
  name: string;
  url: string;
  description?: string | null;
  type?: string;
  targetType?: string;
  technologies?: string[];
  database?: string;
  isActive: boolean;
}

const DATABASES = [
  { id: 'mysql', name: 'MySQL' },
  { id: 'postgresql', name: 'PostgreSQL' },
  { id: 'mongodb', name: 'MongoDB' },
  { id: 'mssql', name: 'Microsoft SQL Server' },
  { id: 'oracle', name: 'Oracle' },
  { id: 'sqlite', name: 'SQLite' },
]

export default function NewScanPage() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const { data: session, status } = useSession()
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [currentStep, setCurrentStep] = useState(1)
  
  // AI permissions - fetched from backend for real-time updates
  const [userCanUseAI, setUserCanUseAI] = useState(false)
  const [userAIEnabled, setUserAIEnabled] = useState(false)
  const canEnableAI = userCanUseAI && userAIEnabled
  
  // Endpoints
  const [endpoints, setEndpoints] = useState<Endpoint[]>([])
  const [loadingEndpoints, setLoadingEndpoints] = useState(true)
  const [loadingPermissions, setLoadingPermissions] = useState(true)
  const [selectedEndpoint, setSelectedEndpoint] = useState<string>('')
  const [showEndpointDropdown, setShowEndpointDropdown] = useState(false)
  const [inputMode, setInputMode] = useState<'select' | 'custom'>('select')
  
  // Quick Add Endpoint Modal
  const [showAddEndpointModal, setShowAddEndpointModal] = useState(false)
  const [addingEndpoint, setAddingEndpoint] = useState(false)
  const [newEndpoint, setNewEndpoint] = useState({ name: '', url: '' })

  // AI Providers from API
  const [aiProviders, setAiProviders] = useState<AIProvider[]>(getAIProviders())
  const [loadingProviders, setLoadingProviders] = useState(true)

  // Tags input
  const [tagInput, setTagInput] = useState('')
  const [tags, setTags] = useState<string[]>([])

  const [formData, setFormData] = useState({
    target: '',
    database: '',
    useAI: false,
    aiProvider: '',
    aiModel: '',
    aiAgentId: 'passive-recon-v1', // Default agent
    deepScan: false,
    useExploitAgent: false,
    agentMaxIterations: 5,
  })

  // Load saved endpoints
  useEffect(() => {
    const loadEndpoints = async () => {
      try {
        const response = await fetch('/api/endpoints')
        if (response.ok) {
          const data = await response.json()
          setEndpoints(data.filter((e: Endpoint) => e.isActive))
        }
      } catch (err) {
        console.error('Error loading endpoints:', err)
      } finally {
        setLoadingEndpoints(false)
      }
    }
    loadEndpoints()
  }, [])

  // Fetch user permissions from backend (real-time, not cached in session)
  useEffect(() => {
    const fetchUserPermissions = async () => {
      if (!session?.user?.email) return
      try {
        const response = await fetch('/api/users/me/profile')
        if (response.ok) {
          const userData = await response.json()
          setUserCanUseAI(userData.canUseAI ?? false)
          setUserAIEnabled(userData.aiAnalysisEnabled ?? false)
        }
      } catch (error) {
        console.error('Error fetching user permissions:', error)
      } finally {
        setLoadingPermissions(false)
      }
    }
    fetchUserPermissions()
  }, [session?.user?.email])

  // Load AI providers from API
  useEffect(() => {
    const loadProviders = async () => {
      try {
        const providers = await fetchAIModels(true) // true = active only
        setAiProviders(providers)
      } catch (err) {
        console.error('Error loading AI providers:', err)
      } finally {
        setLoadingProviders(false)
      }
    }
    loadProviders()
  }, [])

  // Check for endpoint_id in URL params (from Endpoints page)
  useEffect(() => {
    const endpointId = searchParams.get('endpoint_id')
    if (endpointId && endpoints.length > 0) {
      const endpoint = endpoints.find(e => e.id === endpointId)
      if (endpoint) {
        setSelectedEndpoint(endpoint.id)
        setFormData(prev => ({
          ...prev,
          target: endpoint.url,
        }))
        setTags([endpoint.name])
      }
    }
  }, [searchParams, endpoints])

  // Get models for selected provider from loaded providers
  const selectedProviderModels = formData.aiProvider
    ? aiProviders.find(p => p.id === formData.aiProvider)?.models || []
    : []

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setIsLoading(true)

    try {
      // API keys are now global and managed by the administrator
      // Users only need permissions to use AI (canUseAI and aiAnalysisEnabled)
      const response = await fetch('/api/scans', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          ...formData,
          tags: tags.join(', '), // Convert array to comma-separated string
        }),
      })

      if (!response.ok) {
        const data = await response.json()
        throw new Error(data.error || 'Failed to create scan')
      }

      const scan = await response.json()
      router.push(`/dashboard/scans/${scan.id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred')
    } finally {
      setIsLoading(false)
    }
  }

  const handleSelectEndpoint = (endpoint: Endpoint) => {
    setSelectedEndpoint(endpoint.id)
    setFormData(prev => ({
      ...prev,
      target: endpoint.url,
    }))
    // Add endpoint name as a tag if not already present
    if (!tags.includes(endpoint.name)) {
      setTags([endpoint.name])
    }
    setShowEndpointDropdown(false)
  }

  const clearEndpointSelection = () => {
    setSelectedEndpoint('')
    setFormData(prev => ({
      ...prev,
      target: '',
    }))
    setTags([])
  }

  // Validate URL format
  const isValidUrl = (urlString: string): boolean => {
    try {
      const url = new URL(urlString)
      return url.protocol === 'http:' || url.protocol === 'https:'
    } catch {
      return false
    }
  }

  // Quick add endpoint
  const handleQuickAddEndpoint = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newEndpoint.name || !newEndpoint.url) return
    
    // Validate URL before submitting
    if (!isValidUrl(newEndpoint.url)) {
      toast.error('Please enter a valid URL (must start with http:// or https://)')
      return
    }
    
    setAddingEndpoint(true)
    try {
      const response = await fetch('/api/endpoints', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: newEndpoint.name,
          url: newEndpoint.url,
          type: 'URL',
          targetType: 'web',
        }),
      })
      
      if (!response.ok) {
        throw new Error('Failed to create endpoint')
      }
      
      const created = await response.json()
      
      // Add to list and select it
      setEndpoints(prev => [...prev, created])
      setSelectedEndpoint(created.id)
      setFormData(prev => ({
        ...prev,
        target: created.url,
        tags: created.name,
      }))
      
      // Close modal and reset
      setShowAddEndpointModal(false)
      setNewEndpoint({ name: '', url: '' })
      toast.success(`Endpoint "${created.name}" created and selected`)
    } catch (err) {
      toast.error('Failed to create endpoint')
    } finally {
      setAddingEndpoint(false)
    }
  }

  return (
    <div className="max-w-5xl mx-auto">
      <div className="mb-8">
        <div className="flex items-center gap-4">
          <div className="flex items-center justify-center w-12 h-12 rounded-full bg-purple-100 dark:bg-green-900">
            <Shield className="h-6 w-6 text-purple-600 dark:text-green-400" />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-slate-900 dark:text-white">New Security Scan</h1>
            <p className="text-slate-600 dark:text-slate-400 mt-1">
              Configure and launch a comprehensive OWASP security audit
            </p>
          </div>
        </div>
      </div>

      {/* Progress Steps */}
      <div className="mb-8">
        <div className="flex items-center justify-between">
          {[
            { num: 1, label: 'Target' },
            { num: 2, label: 'Configuration' },
            { num: 3, label: 'AI Analysis' },
          ].map((step, idx) => (
            <div key={step.num} className="flex items-center flex-1">
              <div className="flex items-center">
                <div
                  className={`flex items-center justify-center w-10 h-10 rounded-full border-2 transition-colors ${
                    currentStep >= step.num
                      ? 'border-purple-600 dark:border-green-500 bg-purple-600 dark:bg-green-600 text-white'
                      : 'border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-400 dark:text-slate-500'
                  }`}
                >
                  {currentStep > step.num ? (
                    <CheckCircle2 className="h-5 w-5" />
                  ) : (
                    <span className="font-semibold">{step.num}</span>
                  )}
                </div>
                <span
                  className={`ml-3 text-sm font-medium ${
                    currentStep >= step.num ? 'text-slate-900 dark:text-white' : 'text-slate-500 dark:text-slate-400'
                  }`}
                >
                  {step.label}
                </span>
              </div>
              {idx < 2 && (
                <div
                  className={`flex-1 h-0.5 mx-4 transition-colors ${
                    currentStep > step.num ? 'bg-purple-600 dark:bg-green-500' : 'bg-slate-200 dark:bg-slate-700'
                  }`}
                />
              )}
            </div>
          ))}
        </div>
      </div>

      <form onSubmit={handleSubmit}>
        {error && (
          <Card className="mb-6 border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/20">
            <CardContent className="pt-6">
              <p className="text-red-800 dark:text-red-300">{error}</p>
            </CardContent>
          </Card>
        )}

        {/* Step 1: Target */}
        {currentStep === 1 && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Globe className="h-5 w-5 text-purple-600 dark:text-green-500" />
                Target Configuration
              </CardTitle>
              <CardDescription>
                Specify the target URL and basic information
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              {/* Target Selection Mode */}
              <div className="space-y-4">
                <Label className="text-base font-semibold">Target Selection</Label>
                
                {/* Mode Toggle */}
                <div className="flex rounded-lg border-2 border-slate-200 dark:border-slate-700 p-1 bg-slate-50 dark:bg-slate-800">
                  <button
                    type="button"
                    onClick={() => {
                      setInputMode('select')
                      if (!selectedEndpoint) {
                        setFormData(prev => ({ ...prev, target: '', tags: '' }))
                      }
                    }}
                    className={`flex-1 py-2 px-4 rounded-md text-sm font-medium transition-all flex items-center justify-center gap-2 ${
                      inputMode === 'select'
                        ? 'bg-white dark:bg-slate-700 text-purple-700 dark:text-green-400 shadow-sm border border-purple-200 dark:border-green-600'
                        : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                    }`}
                  >
                    <Bookmark className="h-4 w-4" />
                    Saved Endpoints {endpoints.length > 0 && `(${endpoints.length})`}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setInputMode('custom')
                      setSelectedEndpoint('')
                      setFormData(prev => ({ ...prev, target: '', tags: '' }))
                    }}
                    className={`flex-1 py-2 px-4 rounded-md text-sm font-medium transition-all flex items-center justify-center gap-2 ${
                      inputMode === 'custom'
                        ? 'bg-white dark:bg-slate-700 text-purple-700 dark:text-green-400 shadow-sm border border-purple-200 dark:border-green-600'
                        : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                    }`}
                  >
                    <Globe className="h-4 w-4" />
                    Custom URL
                  </button>
                </div>

                {/* Saved Endpoints Mode */}
                {inputMode === 'select' && (
                  <div className="space-y-3">
                    {loadingEndpoints ? (
                      <div className="p-4 border-2 border-dashed border-slate-200 dark:border-slate-700 rounded-lg text-center text-slate-500 dark:text-slate-400">
                        Loading endpoints...
                      </div>
                    ) : endpoints.length === 0 ? (
                      <div className="p-6 border-2 border-dashed border-slate-200 dark:border-slate-700 rounded-lg text-center">
                        <Bookmark className="h-8 w-8 text-slate-400 dark:text-slate-500 mx-auto mb-2" />
                        <p className="text-slate-600 dark:text-slate-400 mb-3">No saved endpoints yet</p>
                        <Button 
                          variant="outline" 
                          size="sm"
                          onClick={() => setShowAddEndpointModal(true)}
                        >
                          <Plus className="h-4 w-4 mr-2" />
                          Add Endpoint
                        </Button>
                      </div>
                    ) : (
                      <div className="relative">
                        <button
                          type="button"
                          onClick={() => setShowEndpointDropdown(!showEndpointDropdown)}
                          className={`w-full p-4 text-left border-2 rounded-lg transition-all flex items-center justify-between ${
                            selectedEndpoint
                              ? 'border-purple-600 dark:border-green-500 bg-purple-50 dark:bg-green-900/20'
                              : 'border-slate-200 dark:border-slate-700 hover:border-purple-300 dark:hover:border-green-600'
                          }`}
                        >
                          <div className="flex-1">
                            {selectedEndpoint ? (
                              <>
                                <div className="font-semibold text-slate-900 dark:text-white">
                                  {endpoints.find(e => e.id === selectedEndpoint)?.name}
                                </div>
                                <div className="text-sm text-slate-500 dark:text-slate-400 truncate">
                                  {endpoints.find(e => e.id === selectedEndpoint)?.url}
                                </div>
                              </>
                            ) : (
                              <span className="text-slate-500 dark:text-slate-400">Select an endpoint to scan...</span>
                            )}
                          </div>
                          <ChevronDown className={`h-5 w-5 text-slate-400 dark:text-slate-500 transition-transform ${showEndpointDropdown ? 'rotate-180' : ''}`} />
                        </button>
                        
                        {showEndpointDropdown && (
                          <div className="absolute z-20 w-full mt-2 bg-white dark:bg-slate-800 border-2 border-slate-200 dark:border-slate-700 rounded-lg shadow-xl max-h-72 overflow-y-auto">
                            {endpoints.map((endpoint) => (
                              <button
                                key={endpoint.id}
                                type="button"
                                onClick={() => handleSelectEndpoint(endpoint)}
                                className={`w-full p-4 text-left hover:bg-purple-50 dark:hover:bg-green-900/20 border-b border-slate-100 dark:border-slate-700 last:border-b-0 ${
                                  selectedEndpoint === endpoint.id ? 'bg-purple-50 dark:bg-green-900/20' : ''
                                }`}
                              >
                                <div className="flex items-center gap-3">
                                  <div className={`w-2 h-2 rounded-full ${selectedEndpoint === endpoint.id ? 'bg-purple-600 dark:bg-green-500' : 'bg-slate-300 dark:bg-slate-600'}`} />
                                  <div className="flex-1">
                                    <div className="font-medium text-slate-900 dark:text-white">{endpoint.name}</div>
                                    <div className="text-sm text-slate-500 dark:text-slate-400 truncate">{endpoint.url}</div>
                                  </div>
                                  {selectedEndpoint === endpoint.id && (
                                    <CheckCircle2 className="h-5 w-5 text-purple-600 dark:text-green-500" />
                                  )}
                                </div>
                              </button>
                            ))}
                            <button
                              type="button"
                              onClick={() => {
                                setShowEndpointDropdown(false)
                                setShowAddEndpointModal(true)
                              }}
                              className="block w-full p-4 text-left text-purple-600 dark:text-green-400 hover:bg-purple-50 dark:hover:bg-green-900/20 border-t-2 border-slate-100 dark:border-slate-700"
                            >
                              <div className="flex items-center gap-2">
                                <Plus className="h-4 w-4" />
                                <span className="font-medium">Add New Endpoint</span>
                              </div>
                            </button>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}

                {/* Custom URL Mode */}
                {inputMode === 'custom' && (
                  <div className="space-y-2">
                    <Input
                      id="target"
                      type="url"
                      placeholder="https://example.com"
                      value={formData.target}
                      onChange={(e) => setFormData({ ...formData, target: e.target.value })}
                      required
                      disabled={isLoading}
                      className="text-lg h-14"
                    />
                    <p className="text-sm text-slate-500 dark:text-slate-400">
                      Enter any URL, IP address, or domain to scan
                    </p>
                  </div>
                )}
              </div>

              {/* Tags - only show when endpoint selected or custom URL entered */}
              {(selectedEndpoint || (inputMode === 'custom' && formData.target)) && (
                <div className="space-y-2">
                  <Label htmlFor="tags" className="text-base font-semibold">
                    Tags (optional)
                  </Label>
                  <div className="flex flex-wrap gap-2 p-3 min-h-[52px] border-2 border-slate-200 dark:border-slate-700 rounded-lg focus-within:border-purple-500 dark:focus-within:border-green-500 focus-within:ring-1 focus-within:ring-purple-500 dark:focus-within:ring-green-500 bg-white dark:bg-slate-800">
                    {tags.map((tag, index) => (
                      <span
                        key={index}
                        className="inline-flex items-center gap-1 px-3 py-1 bg-purple-100 dark:bg-green-900 text-purple-700 dark:text-green-300 rounded-full text-sm font-medium"
                      >
                        {tag}
                        <button
                          type="button"
                          onClick={() => setTags(tags.filter((_, i) => i !== index))}
                          className="hover:bg-purple-200 dark:hover:bg-green-800 rounded-full p-0.5 transition-colors"
                        >
                          <X className="h-3 w-3" />
                        </button>
                      </span>
                    ))}
                    <input
                      id="tags"
                      type="text"
                      placeholder={tags.length === 0 ? "Type a tag and press Enter..." : ""}
                      value={tagInput}
                      onChange={(e) => setTagInput(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' && tagInput.trim()) {
                          e.preventDefault()
                          const newTag = tagInput.trim()
                          if (!tags.includes(newTag)) {
                            setTags([...tags, newTag])
                          }
                          setTagInput('')
                        } else if (e.key === 'Backspace' && !tagInput && tags.length > 0) {
                          setTags(tags.slice(0, -1))
                        }
                      }}
                      disabled={isLoading}
                      className="flex-1 min-w-[120px] outline-none bg-transparent text-sm text-slate-900 dark:text-white placeholder:text-slate-400 dark:placeholder:text-slate-500"
                    />
                  </div>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Press Enter to add a tag, Backspace to remove the last one
                  </p>
                </div>
              )}

              <div className="flex justify-end pt-4">
                <Button
                  type="button"
                  onClick={() => setCurrentStep(2)}
                  className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700"
                  disabled={!formData.target}
                >
                  Next: Options
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Step 2: Options (Database + AI) */}
        {currentStep === 2 && (
          <div className="space-y-6">
            {/* Database Type (Optional) */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Database className="h-5 w-5 text-purple-600 dark:text-green-500" />
                  Database Type (Optional)
                </CardTitle>
                <CardDescription>
                  Help SQLMap with targeted SQL injection testing. Leave on Auto-detect if unsure.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                  <button
                    type="button"
                    onClick={() => setFormData({ ...formData, database: '' })}
                    className={`p-3 rounded-lg border-2 text-sm font-medium transition-all ${
                      formData.database === ''
                        ? 'border-purple-600 dark:border-green-500 bg-purple-50 dark:bg-green-900/20 text-purple-700 dark:text-green-400'
                        : 'border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:border-slate-300 dark:hover:border-slate-600'
                    }`}
                  >
                    Auto-detect
                  </button>
                  {DATABASES.map((db) => {
                    const isSelected = formData.database === db.id
                    return (
                      <button
                        key={db.id}
                        type="button"
                        onClick={() => setFormData({ ...formData, database: db.id })}
                        className={`p-3 rounded-lg border-2 text-sm font-medium transition-all ${
                          isSelected
                            ? 'border-purple-600 dark:border-green-500 bg-purple-50 dark:bg-green-900/20 text-purple-700 dark:text-green-400'
                            : 'border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:border-slate-300 dark:hover:border-slate-600'
                        }`}
                      >
                        {db.name}
                      </button>
                    )
                  })}
                </div>
              </CardContent>
            </Card>

            {/* Scan Depth */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Code className="h-5 w-5 text-purple-600 dark:text-green-500" />
                  Scan Depth
                </CardTitle>
                <CardDescription>
                  Enable deep scan to use aggressive wordlists, more ports, and longer timeouts.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex items-start justify-between p-4 border-2 border-dashed border-slate-200 dark:border-slate-700 rounded-lg bg-slate-50 dark:bg-slate-800/50">
                  <div className="space-y-1 flex-1">
                    <Label htmlFor="deepScan" className="text-base font-semibold">
                      Enable Deep Scan
                    </Label>
                    <p className="text-sm text-slate-600 dark:text-slate-400">
                      Slower but broader coverage: higher SQLMap level/risk, broader ffuf wordlist, wider ports for httpx/naabu.
                    </p>
                  </div>
                  <Switch
                    id="deepScan"
                    checked={formData.deepScan}
                    onCheckedChange={(checked) => setFormData({ ...formData, deepScan: checked })}
                    disabled={isLoading}
                    className="ml-4"
                  />
                </div>
              </CardContent>
            </Card>

            {/* AI Analysis */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Sparkles className="h-5 w-5 text-purple-600 dark:text-green-500" />
                  AI-Powered Analysis
                </CardTitle>
                <CardDescription>
                  Enhance vulnerability detection with artificial intelligence
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-6">
                {/* AI Toggle */}
                <div className="flex items-start justify-between p-4 bg-gradient-to-r from-purple-50 to-pink-50 dark:from-green-900/20 dark:to-emerald-900/20 rounded-lg border border-purple-200 dark:border-green-700">
                  <div className="space-y-1 flex-1">
                    <div className="flex items-center gap-2">
                      <Zap className="h-5 w-5 text-purple-600 dark:text-green-400" />
                      <Label htmlFor="useAI" className="text-base font-semibold">
                        Enable AI Analysis
                      </Label>
                    </div>
                    <p className="text-sm text-slate-600 dark:text-slate-400">
                      Use AI to enhance vulnerability detection, provide intelligent recommendations,
                      and prioritize remediation efforts
                    </p>
                    {!canEnableAI && (
                      <p className="text-sm text-red-600 dark:text-red-400 mt-2 font-medium">
                        ⚠️ AI analysis is not available for your account. Contact your administrator.
                      </p>
                    )}
                  </div>
                  <Switch
                    id="useAI"
                    checked={formData.useAI}
                    onCheckedChange={(checked) =>
                      setFormData({
                        ...formData,
                        useAI: checked,
                        aiProvider: checked ? formData.aiProvider : '',
                        aiModel: checked ? formData.aiModel : '',
                        aiAgentId: checked ? formData.aiAgentId : 'passive-recon-v1',
                        useExploitAgent: checked ? formData.useExploitAgent : false,
                    })
                  }
                  disabled={isLoading || !canEnableAI}
                  className="ml-4"
                />
              </div>

              {/* AI Configuration */}
              {formData.useAI && (
                <div className="space-y-6 p-6 bg-white dark:bg-slate-800 border-2 border-purple-200 dark:border-green-700 rounded-lg">
                  <div className="space-y-4">
                    <Label className="text-base font-semibold flex items-center gap-2">
                      AI Provider
                      {loadingProviders && <Loader2 className="h-4 w-4 animate-spin text-slate-400" />}
                    </Label>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                      {aiProviders.map((provider) => {
                        const isSelected = formData.aiProvider === provider.id
                        return (
                          <button
                            key={provider.id}
                            type="button"
                            onClick={() =>
                              setFormData({
                                ...formData,
                                aiProvider: provider.id,
                                aiModel: '',
                              })
                            }
                            className={`p-4 rounded-lg border-2 text-left transition-all ${
                              isSelected
                                ? 'border-purple-600 dark:border-green-500 bg-purple-50 dark:bg-green-900/20'
                                : 'border-slate-200 dark:border-slate-700 hover:border-slate-300 dark:hover:border-slate-600'
                            }`}
                          >
                            <h4 className="font-semibold text-slate-900 dark:text-white">{provider.name}</h4>
                            <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
                              {provider.models.length} models available
                            </p>
                          </button>
                        )
                      })}
                    </div>
                  </div>

                  {/* AI Model Selection */}
                  {formData.aiProvider && selectedProviderModels.length > 0 && (
                    <div className="space-y-4">
                      <Label className="text-base font-semibold">
                        AI Model ({selectedProviderModels.length} available)
                      </Label>
                      <div className="grid grid-cols-1 gap-3">
                        {selectedProviderModels.map((model) => {
                          const isSelected = formData.aiModel === model.id
                          return (
                            <button
                              key={model.id}
                              type="button"
                              onClick={() => setFormData({ ...formData, aiModel: model.id })}
                              className={`p-4 rounded-lg border-2 text-left transition-all ${
                                isSelected
                                  ? 'border-purple-600 dark:border-green-500 bg-purple-50 dark:bg-green-900/20'
                                  : 'border-slate-200 dark:border-slate-700 hover:border-slate-300 dark:hover:border-slate-600'
                              }`}
                            >
                              <div className="flex items-center justify-between">
                                <div>
                                  <h4 className="font-semibold text-slate-900 dark:text-white">{model.name}</h4>
                                  {model.description && (
                                    <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
                                      {model.description}
                                    </p>
                                  )}
                                </div>
                                {model.recommended && (
                                  <span className="px-2 py-1 text-xs font-medium bg-green-100 dark:bg-green-900 text-green-800 dark:text-green-300 rounded-full">
                                    Recommended
                                  </span>
                                )}
                              </div>
                            </button>
                          )
                        })}
                      </div>
                    </div>
                  )}

                  {/* Exploit Agent Mode */}
                  {formData.useAI && formData.aiProvider && formData.aiModel && (
                    <div className="space-y-4 p-4 bg-red-50 dark:bg-red-900/20 border-2 border-red-200 dark:border-red-700 rounded-lg">
                      <div className="flex items-start gap-3">
                        <Checkbox
                          id="useExploitAgent"
                          checked={formData.useExploitAgent}
                          onCheckedChange={(checked) =>
                            setFormData({ 
                              ...formData, 
                              useExploitAgent: checked === true,
                              // Auto-select active agent when enabling exploit mode
                              aiAgentId: checked === true ? 'active-exploit-v1' : 'passive-recon-v1'
                            })
                          }
                          className="mt-1"
                        />
                        <div className="flex-1">
                          <Label htmlFor="useExploitAgent" className="text-base font-semibold text-red-700 dark:text-red-300 flex items-center gap-2">
                            🤖 Enable Exploit Agent Mode
                          </Label>
                          <p className="text-xs text-red-600 dark:text-red-400 mt-1">
                            Execute real commands to validate vulnerabilities with proof-of-concept testing
                          </p>
                        </div>
                      </div>

                      {formData.useExploitAgent && (
                        <div className="mt-4 space-y-4">
                          {/* AI Agent Selector */}
                          <div>
                            <AgentSelector
                              value={formData.aiAgentId}
                              onChange={(agentId) => setFormData({ ...formData, aiAgentId: agentId })}
                            />
                          </div>

                          {/* Max Iterations */}
                          <div className="space-y-2">
                            <Label className="text-sm font-medium">Max iterations per vulnerability</Label>
                            <Select
                              value={formData.agentMaxIterations.toString()}
                              onValueChange={(value) => setFormData({ ...formData, agentMaxIterations: parseInt(value) })}
                            >
                              <SelectTrigger className="w-full h-12 text-base bg-white dark:bg-slate-800 border-slate-300 dark:border-slate-600">
                                <SelectValue />
                              </SelectTrigger>
                              <SelectContent className="bg-white dark:bg-slate-800 border-slate-300 dark:border-slate-700">
                                <SelectItem value="3" className="text-base cursor-pointer">3 iterations (Fast)</SelectItem>
                                <SelectItem value="5" className="text-base cursor-pointer">5 iterations (Balanced)</SelectItem>
                                <SelectItem value="8" className="text-base cursor-pointer">8 iterations (Thorough)</SelectItem>
                                <SelectItem value="10" className="text-base cursor-pointer">10 iterations (Deep)</SelectItem>
                              </SelectContent>
                            </Select>
                            <p className="text-xs text-slate-500 dark:text-slate-400">
                              More iterations = deeper exploitation attempts, but longer scan time and higher API costs.
                            </p>
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Actions */}
          <div className="flex justify-between pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => setCurrentStep(1)}
              disabled={isLoading}
            >
              Back
            </Button>
            <Button
              type="submit"
              className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700 px-8"
              size="lg"
              disabled={isLoading || (formData.useAI && (!formData.aiProvider || !formData.aiModel))}
            >
              {isLoading ? (
                <>
                  <Clock className="h-4 w-4 mr-2 animate-spin" />
                  Launching...
                </>
              ) : (
                <>
                  <Shield className="h-4 w-4 mr-2" />
                  Launch Security Scan
                </>
              )}
            </Button>
          </div>
        </div>
        )}
      </form>

      {/* Quick Add Endpoint Modal */}
      <Dialog open={showAddEndpointModal} onOpenChange={setShowAddEndpointModal}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Plus className="h-5 w-5 text-purple-600 dark:text-green-500" />
              Add New Endpoint
            </DialogTitle>
            <DialogDescription>
              Add a new endpoint to scan. You can add more details later in the Endpoints page.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleQuickAddEndpoint} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="endpoint-name">Name *</Label>
              <Input
                id="endpoint-name"
                placeholder="e.g., SIJEC, Portal Cajamag"
                value={newEndpoint.name}
                onChange={(e) => setNewEndpoint({ ...newEndpoint, name: e.target.value })}
                required
                disabled={addingEndpoint}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="endpoint-url">URL *</Label>
              <Input
                id="endpoint-url"
                type="url"
                placeholder="https://example.com"
                value={newEndpoint.url}
                onChange={(e) => setNewEndpoint({ ...newEndpoint, url: e.target.value })}
                required
                disabled={addingEndpoint}
                className={newEndpoint.url && !isValidUrl(newEndpoint.url) ? 'border-red-500 focus-visible:ring-red-500' : ''}
              />
              {newEndpoint.url && !isValidUrl(newEndpoint.url) && (
                <p className="text-sm text-red-500 dark:text-red-400">
                  Please enter a valid URL (must start with http:// or https://)
                </p>
              )}
            </div>
            <DialogFooter className="gap-2">
              <Button 
                type="button" 
                variant="outline" 
                onClick={() => setShowAddEndpointModal(false)}
                disabled={addingEndpoint}
              >
                Cancel
              </Button>
              <Button 
                type="submit" 
                className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700"
                disabled={addingEndpoint || !newEndpoint.name || !newEndpoint.url || !isValidUrl(newEndpoint.url)}
              >
                {addingEndpoint ? (
                  <>
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    Adding...
                  </>
                ) : (
                  <>
                    <Plus className="h-4 w-4 mr-2" />
                    Add & Select
                  </>
                )}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  )
}
