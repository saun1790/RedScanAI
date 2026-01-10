'use client'

import { useState, useEffect, useCallback, useMemo } from 'react'
import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Sparkles, CheckCircle, XCircle, AlertCircle, RefreshCcw, Plus, Trash2, Bot, Key, TrendingUp, DollarSign, Cpu, Calendar, Check, X, Loader2, Search, Users } from 'lucide-react'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { Command, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from '@/components/ui/command'
import { fetchAIModels, addAIModel, deleteAIModel, activateAIModel, DEFAULT_AI_PROVIDERS } from '@/lib/ai-models'
import { AIProvider } from '@/types'
import { toast } from 'sonner'

interface GlobalKeyStatus {
  openai: boolean
  anthropic: boolean
  google: boolean
}

interface UserApiKeyStatus {
  aiKeySource: string
  canUseAI: boolean
  aiAnalysisEnabled: boolean
  keys: {
    openai: { configured: boolean; masked: string | null }
    anthropic: { configured: boolean; masked: string | null }
    gemini: { configured: boolean; masked: string | null }
  }
}

export default function AIStatusPage() {
  const { data: session, status } = useSession()
  const router = useRouter()
  const [keyStatus, setKeyStatus] = useState<GlobalKeyStatus | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isRefreshing, setIsRefreshing] = useState(false)

  // User's own API keys state
  const [userKeyStatus, setUserKeyStatus] = useState<UserApiKeyStatus | null>(null)
  const [showOpenaiInput, setShowOpenaiInput] = useState(false)
  const [showAnthropicInput, setShowAnthropicInput] = useState(false)
  const [showGeminiInput, setShowGeminiInput] = useState(false)
  const [openaiKey, setOpenaiKey] = useState('')
  const [anthropicKey, setAnthropicKey] = useState('')
  const [geminiKey, setGeminiKey] = useState('')
  const [savingProvider, setSavingProvider] = useState<string | null>(null)

  // AI Models state
  const [aiProviders, setAiProviders] = useState<AIProvider[]>(DEFAULT_AI_PROVIDERS)
  const [isLoadingModels, setIsLoadingModels] = useState(true)
  const [showAddModelDialog, setShowAddModelDialog] = useState(false)
  const [newModel, setNewModel] = useState({
    providerId: 'openai',
    modelId: '',
    name: '',
    description: '',
  })

  // Usage stats state
  const [usagePeriod, setUsagePeriod] = useState('7d')
  const [usageStats, setUsageStats] = useState<{
    summary: {
      total_scans: number
      total_tokens: number
      total_cost_usd: number
      avg_tokens_per_scan: number
      avg_cost_per_scan: number
    }
    by_provider: Record<string, { scans: number; tokens: number; cost: number }>
    by_model: Array<{ model: string; provider: string; scans: number; tokens: number; cost: number }>
  } | null>(null)
  const [isLoadingUsage, setIsLoadingUsage] = useState(true)
  
  // User filter for admin stats
  const [userFilter, setUserFilter] = useState<string>('all')
  const [usersList, setUsersList] = useState<Array<{ id: string; email: string; name: string | null }>>([])
  const [userSearchOpen, setUserSearchOpen] = useState(false)

  const isAdmin = session?.user?.role === 'SUPER_ADMIN' || session?.user?.role === 'ADMIN'
  const hasAIAccess = session?.user?.canUseAI !== false

  // Get selected user display name
  const selectedUserName = useMemo(() => {
    if (userFilter === 'all') return 'All Users'
    const user = usersList.find(u => u.id === userFilter)
    return user ? (user.name || user.email) : 'Select user...'
  }, [userFilter, usersList])

  // Check authorization - Allow users with AI access
  useEffect(() => {
    if (status === 'unauthenticated') {
      router.push('/auth/login')
    }
    // No redirect for authenticated users - we show different content based on role
  }, [status, router])

  useEffect(() => {
    if (status === 'authenticated') {
      loadUserKeys()
      loadMyUsageStats() // Load user's own usage stats
      if (isAdmin) {
        checkGlobalKeys()
        loadModels()
        loadUsageStats()
        loadUsersList() // Load users for filter dropdown
      } else {
        setIsLoading(false)
        setIsLoadingModels(false)
      }
    }
  }, [status, isAdmin])

  useEffect(() => {
    if (status === 'authenticated' && isAdmin) {
      loadUsageStats()
    }
  }, [usagePeriod, userFilter])

  useEffect(() => {
    if (status === 'authenticated') {
      loadMyUsageStats()
    }
  }, [usagePeriod, status])

  const loadUserKeys = async () => {
    try {
      const response = await fetch('/api/users/me/api-keys')
      if (response.ok) {
        const data = await response.json()
        setUserKeyStatus(data)
      }
    } catch (error) {
      console.error('Failed to load user API keys:', error)
    }
  }

  const loadMyUsageStats = async () => {
    setIsLoadingUsage(true)
    try {
      const response = await fetch(`/api/users/me/ai-usage-stats?period=${usagePeriod}`)
      if (response.ok) {
        const data = await response.json()
        setUsageStats(data)
      }
    } catch (error) {
      console.error('Failed to load AI usage stats:', error)
    } finally {
      setIsLoadingUsage(false)
    }
  }

  const saveApiKey = async (provider: string, key: string) => {
    setSavingProvider(provider)
    try {
      const response = await fetch(`/api/users/me/api-keys/${provider}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider, apiKey: key })
      })
      
      if (response.ok) {
        toast.success(`${provider.charAt(0).toUpperCase() + provider.slice(1)} API key saved`)
        loadUserKeys()
        if (provider === 'openai') { setOpenaiKey(''); setShowOpenaiInput(false) }
        if (provider === 'anthropic') { setAnthropicKey(''); setShowAnthropicInput(false) }
        if (provider === 'gemini') { setGeminiKey(''); setShowGeminiInput(false) }
      } else {
        const data = await response.json()
        toast.error(data.error || 'Failed to save API key')
      }
    } catch (error) {
      toast.error('Failed to save API key')
    } finally {
      setSavingProvider(null)
    }
  }

  const deleteApiKey = async (provider: string) => {
    setSavingProvider(provider)
    try {
      const response = await fetch(`/api/users/me/api-keys/${provider}`, {
        method: 'DELETE'
      })
      
      if (response.ok) {
        toast.success(`${provider.charAt(0).toUpperCase() + provider.slice(1)} API key deleted`)
        loadUserKeys()
      } else {
        toast.error('Failed to delete API key')
      }
    } catch (error) {
      toast.error('Failed to delete API key')
    } finally {
      setSavingProvider(null)
    }
  }

  const checkGlobalKeys = async () => {
    setIsRefreshing(true)
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/ai/check-keys`)
      if (response.ok) {
        const data = await response.json()
        setKeyStatus(data)
      }
    } catch (error) {
      console.error('Failed to check global API keys:', error)
    } finally {
      setIsLoading(false)
      setIsRefreshing(false)
    }
  }

  const loadModels = useCallback(async () => {
    setIsLoadingModels(true)
    try {
      const providers = await fetchAIModels(false)
      setAiProviders(providers)
    } catch (error) {
      console.error('Failed to load AI models:', error)
    } finally {
      setIsLoadingModels(false)
    }
  }, [])

  const loadUsersList = async () => {
    try {
      const response = await fetch('/api/admin/users')
      if (response.ok) {
        const data = await response.json()
        // Filter to only users with AI access
        const aiUsers = data.filter((u: any) => u.canUseAI)
        setUsersList(aiUsers.map((u: any) => ({ id: u.id, email: u.email, name: u.name })))
      }
    } catch (error) {
      console.error('Failed to load users list:', error)
    }
  }

  const loadUsageStats = useCallback(async () => {
    setIsLoadingUsage(true)
    try {
      let url = `${process.env.NEXT_PUBLIC_API_URL}/ai/usage-stats?period=${usagePeriod}`
      if (userFilter && userFilter !== 'all') {
        url += `&user_id=${userFilter}`
      }
      const response = await fetch(url, {
        credentials: 'include'
      })
      if (response.ok) {
        const data = await response.json()
        setUsageStats(data)
      }
    } catch (error) {
      console.error('Failed to load usage stats:', error)
    } finally {
      setIsLoadingUsage(false)
    }
  }, [usagePeriod, userFilter])

  const handleAddModel = async () => {
    if (!newModel.modelId || !newModel.name) {
      toast.error('Model ID and Display Name are required')
      return
    }

    try {
      await addAIModel(newModel.providerId, {
        modelId: newModel.modelId,
        name: newModel.name,
        description: newModel.description || undefined,
      })

      toast.success('Model added successfully!')
      setShowAddModelDialog(false)
      setNewModel({
        providerId: 'openai',
        modelId: '',
        name: '',
        description: '',
      })
      await loadModels()
    } catch (error: any) {
      toast.error(error.message || 'Failed to add model')
    }
  }

  const handleDeleteModel = async (dbId: string, modelName: string) => {
    if (!confirm(`Are you sure you want to delete/hide "${modelName}"?`)) return

    try {
      await deleteAIModel(dbId)
      toast.success('Model removed successfully!')
      await loadModels()
    } catch (error: any) {
      toast.error(error.message || 'Failed to delete model')
    }
  }

  const handleActivateModel = async (dbId: string) => {
    try {
      await activateAIModel(dbId)
      toast.success('Model restored successfully!')
      await loadModels()
    } catch (error: any) {
      toast.error(error.message || 'Failed to restore model')
    }
  }

  // Helper function to render user key input
  const renderUserKeyInput = (
    provider: 'openai' | 'anthropic' | 'gemini',
    showInput: boolean,
    setShowInput: (v: boolean) => void,
    keyValue: string,
    setKeyValue: (v: string) => void
  ) => {
    const keyInfo = userKeyStatus?.keys[provider]
    const isConfigured = keyInfo?.configured
    
    return (
      <div className="flex items-center justify-between p-4 border rounded-lg dark:border-slate-700">
        <div className="flex items-center gap-3">
          <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
            provider === 'openai' ? 'bg-green-100 dark:bg-green-900/30' :
            provider === 'anthropic' ? 'bg-orange-100 dark:bg-orange-900/30' :
            'bg-blue-100 dark:bg-blue-900/30'
          }`}>
            <Key className={`h-5 w-5 ${
              provider === 'openai' ? 'text-green-600 dark:text-green-400' :
              provider === 'anthropic' ? 'text-orange-600 dark:text-orange-400' :
              'text-blue-600 dark:text-blue-400'
            }`} />
          </div>
          <div>
            <p className="font-medium text-slate-900 dark:text-white capitalize">{provider}</p>
            {isConfigured ? (
              <p className="text-sm text-green-600 dark:text-green-400 flex items-center gap-1">
                <Check className="h-3 w-3" /> Configured: {keyInfo?.masked}
              </p>
            ) : (
              <p className="text-sm text-slate-500 dark:text-slate-400">Not configured</p>
            )}
          </div>
        </div>
        
        <div className="flex items-center gap-2">
          {showInput ? (
            <div className="flex items-center gap-2">
              <Input
                type="password"
                value={keyValue}
                onChange={(e) => setKeyValue(e.target.value)}
                placeholder={`Enter ${provider} API key`}
                className="w-64 dark:bg-slate-800"
              />
              <Button
                size="sm"
                onClick={() => saveApiKey(provider, keyValue)}
                disabled={!keyValue || savingProvider === provider}
                className="bg-green-600 hover:bg-green-700"
              >
                {savingProvider === provider ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />}
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={() => { setShowInput(false); setKeyValue('') }}
              >
                <X className="h-4 w-4" />
              </Button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <Button
                size="sm"
                variant="outline"
                onClick={() => setShowInput(true)}
              >
                {isConfigured ? 'Update' : 'Add Key'}
              </Button>
              {isConfigured && (
                <Button
                  size="sm"
                  variant="destructive"
                  onClick={() => deleteApiKey(provider)}
                  disabled={savingProvider === provider}
                >
                  {savingProvider === provider ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Delete'}
                </Button>
              )}
            </div>
          )}
        </div>
      </div>
    )
  }

  if (status === 'loading' || isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 dark:border-green-400 mx-auto"></div>
          <p className="text-slate-600 dark:text-slate-400 mt-4">Loading AI status...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6 max-w-6xl">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold text-slate-900 dark:text-white">AI Status & Configuration</h1>
        <p className="text-slate-600 dark:text-slate-400 mt-1">
          {isAdmin ? 'Manage global AI API keys and available models' : 'Manage your AI API keys'}
        </p>
      </div>

      {/* User's Own API Keys Section - Show for users with aiKeySource='own' */}
      {userKeyStatus?.aiKeySource === 'own' && (
        <Card className="dark:bg-slate-800 dark:border-slate-700">
          <CardHeader>
            <CardTitle className="flex items-center text-slate-900 dark:text-white">
              <Key className="h-5 w-5 mr-2 text-purple-600 dark:text-green-400" />
              Your API Keys
            </CardTitle>
            <CardDescription className="dark:text-slate-400">
              Configure your personal API keys for AI-powered vulnerability analysis
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {renderUserKeyInput('openai', showOpenaiInput, setShowOpenaiInput, openaiKey, setOpenaiKey)}
            {renderUserKeyInput('anthropic', showAnthropicInput, setShowAnthropicInput, anthropicKey, setAnthropicKey)}
            {renderUserKeyInput('gemini', showGeminiInput, setShowGeminiInput, geminiKey, setGeminiKey)}
            
            <div className="p-3 rounded-lg bg-amber-50 dark:bg-amber-900/20 text-amber-800 dark:text-amber-400 text-sm border border-amber-200 dark:border-amber-700 mt-4">
              <p className="font-medium">Security Note</p>
              <p className="mt-1">Your API keys are encrypted before being stored. Never share your API keys with anyone.</p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Organization Keys Notice - Show for users with aiKeySource='organization' */}
      {userKeyStatus?.aiKeySource === 'organization' && !isAdmin && (
        <div className="p-4 rounded-lg bg-blue-50 dark:bg-blue-900/30 text-blue-800 dark:text-blue-400 border border-blue-200 dark:border-blue-700">
          <div className="flex items-start gap-3">
            <AlertCircle className="h-5 w-5 flex-shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold">Organization API Keys</p>
              <p className="text-sm mt-1">
                Your account is configured to use organization-level API keys managed by your administrator.
                You don&apos;t need to configure any keys yourself.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Your AI Usage Stats - Show only for non-admin users (admins have the full stats section) */}
      {!isAdmin && (
        <Card className="dark:bg-slate-800 dark:border-slate-700">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="flex items-center text-slate-900 dark:text-white">
                  <TrendingUp className="h-5 w-5 mr-2 text-purple-600 dark:text-green-400" />
                  Your AI Usage
                </CardTitle>
                <CardDescription className="dark:text-slate-400">
                  Token usage and costs for your scans
                </CardDescription>
              </div>
              <Select value={usagePeriod} onValueChange={setUsagePeriod}>
                <SelectTrigger className="w-32">
                  <Calendar className="h-4 w-4 mr-2" />
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="1d">Last 24h</SelectItem>
                <SelectItem value="7d">Last 7 days</SelectItem>
                <SelectItem value="30d">Last 30 days</SelectItem>
                <SelectItem value="90d">Last 90 days</SelectItem>
                <SelectItem value="1y">Last year</SelectItem>
                <SelectItem value="all">All time</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardHeader>
        <CardContent>
          {isLoadingUsage ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin text-purple-600" />
            </div>
          ) : usageStats ? (
            <div className="space-y-6">
              {/* Summary Cards */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="p-4 rounded-lg bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-700">
                  <div className="flex items-center gap-2 text-slate-500 dark:text-slate-400 text-sm mb-1">
                    <Cpu className="h-4 w-4" />
                    Total Scans
                  </div>
                  <p className="text-2xl font-bold text-slate-900 dark:text-white">
                    {usageStats.summary.total_scans}
                  </p>
                </div>
                <div className="p-4 rounded-lg bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-700">
                  <div className="flex items-center gap-2 text-slate-500 dark:text-slate-400 text-sm mb-1">
                    <TrendingUp className="h-4 w-4" />
                    Total Tokens
                  </div>
                  <p className="text-2xl font-bold text-slate-900 dark:text-white">
                    {usageStats.summary.total_tokens.toLocaleString()}
                  </p>
                </div>
                <div className="p-4 rounded-lg bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-700">
                  <div className="flex items-center gap-2 text-slate-500 dark:text-slate-400 text-sm mb-1">
                    <DollarSign className="h-4 w-4" />
                    Total Cost
                  </div>
                  <p className="text-2xl font-bold text-green-600 dark:text-green-400">
                    ${usageStats.summary.total_cost_usd.toFixed(4)}
                  </p>
                </div>
                <div className="p-4 rounded-lg bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-700">
                  <div className="flex items-center gap-2 text-slate-500 dark:text-slate-400 text-sm mb-1">
                    <DollarSign className="h-4 w-4" />
                    Avg per Scan
                  </div>
                  <p className="text-2xl font-bold text-slate-900 dark:text-white">
                    ${usageStats.summary.avg_cost_per_scan.toFixed(4)}
                  </p>
                </div>
              </div>

              {/* By Provider */}
              {Object.keys(usageStats.by_provider).length > 0 && (
                <div>
                  <h4 className="font-medium text-slate-900 dark:text-white mb-3">By Provider</h4>
                  <div className="space-y-2">
                    {Object.entries(usageStats.by_provider).map(([provider, stats]) => (
                      <div key={provider} className="flex items-center justify-between p-3 rounded-lg bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-700">
                        <div className="flex items-center gap-3">
                          <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                            provider.toLowerCase() === 'openai' ? 'bg-green-100 dark:bg-green-900/30' :
                            provider.toLowerCase() === 'anthropic' ? 'bg-orange-100 dark:bg-orange-900/30' :
                            'bg-blue-100 dark:bg-blue-900/30'
                          }`}>
                            <Bot className={`h-4 w-4 ${
                              provider.toLowerCase() === 'openai' ? 'text-green-600 dark:text-green-400' :
                              provider.toLowerCase() === 'anthropic' ? 'text-orange-600 dark:text-orange-400' :
                              'text-blue-600 dark:text-blue-400'
                            }`} />
                          </div>
                          <span className="font-medium text-slate-900 dark:text-white capitalize">{provider}</span>
                        </div>
                        <div className="flex items-center gap-6 text-sm">
                          <span className="text-slate-500 dark:text-slate-400">{stats.scans} scans</span>
                          <span className="text-slate-500 dark:text-slate-400">{stats.tokens.toLocaleString()} tokens</span>
                          <span className="font-medium text-green-600 dark:text-green-400">${stats.cost.toFixed(4)}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* By Model */}
              {usageStats.by_model.length > 0 && (
                <div>
                  <h4 className="font-medium text-slate-900 dark:text-white mb-3">By Model</h4>
                  <div className="space-y-2">
                    {usageStats.by_model.slice(0, 5).map((stat, idx) => (
                      <div key={idx} className="flex items-center justify-between p-3 rounded-lg bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-700">
                        <div>
                          <span className="font-medium text-slate-900 dark:text-white">{stat.model}</span>
                          <span className="text-xs text-slate-500 dark:text-slate-400 ml-2">({stat.provider})</span>
                        </div>
                        <div className="flex items-center gap-6 text-sm">
                          <span className="text-slate-500 dark:text-slate-400">{stat.scans} scans</span>
                          <span className="font-medium text-green-600 dark:text-green-400">${stat.cost.toFixed(4)}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {usageStats.summary.total_scans === 0 && (
                <div className="text-center py-8 text-slate-500 dark:text-slate-400">
                  <Cpu className="h-12 w-12 mx-auto mb-3 opacity-50" />
                  <p>No AI-powered scans in this period</p>
                </div>
              )}
            </div>
          ) : (
            <div className="text-center py-8 text-slate-500 dark:text-slate-400">
              <p>Failed to load usage statistics</p>
            </div>
          )}
        </CardContent>
      </Card>
      )}

      {/* Admin-only sections */}
      {isAdmin && (
        <>
          {/* Info Notice */}
          <div className="p-4 rounded-lg bg-blue-50 dark:bg-blue-900/30 text-blue-800 dark:text-blue-400 border border-blue-200 dark:border-blue-700">
            <div className="flex items-start gap-3">
              <AlertCircle className="h-5 w-5 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold">Administrator Configuration</p>
                <p className="text-sm mt-1">
                  Global AI API keys are configured in the .env file on the server. 
                  To modify keys, edit <code className="bg-blue-100 dark:bg-blue-800 px-1 rounded">/.env</code> and restart services.
                </p>
              </div>
            </div>
          </div>

          {/* Global AI Keys Status */}
          <Card className="dark:bg-slate-800 dark:border-slate-700">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center text-slate-900 dark:text-white">
                    <Sparkles className="h-5 w-5 mr-2 text-purple-600 dark:text-green-400" />
                    Global AI API Keys Status
                  </CardTitle>
                  <CardDescription className="dark:text-slate-400 mt-2">
                    These keys are configured globally in the .env file and used by all users with &quot;Organization&quot; key source
                  </CardDescription>
                </div>
                <Button
                  onClick={checkGlobalKeys}
                  disabled={isRefreshing}
                  variant="outline"
                  size="sm"
                  className="dark:border-slate-600 dark:text-slate-300"
                >
                  <RefreshCcw className={`h-4 w-4 mr-2 ${isRefreshing ? 'animate-spin' : ''}`} />
                  Refresh
                </Button>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              {/* OpenAI */}
              <div className="flex items-center justify-between p-4 bg-slate-50 dark:bg-slate-900/50 rounded-lg border border-slate-200 dark:border-slate-700">
                <div className="flex items-center gap-3">
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center ${
                    keyStatus?.openai 
                      ? 'bg-green-100 dark:bg-green-900/30' 
                      : 'bg-red-100 dark:bg-red-900/30'
                  }`}>
                    {keyStatus?.openai ? (
                      <CheckCircle className="h-5 w-5 text-green-600 dark:text-green-400" />
                    ) : (
                      <XCircle className="h-5 w-5 text-red-600 dark:text-red-400" />
                    )}
                  </div>
                  <div>
                    <h3 className="font-medium text-slate-900 dark:text-white">OpenAI</h3>
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  GPT-4, GPT-3.5, and other OpenAI models
                </p>
              </div>
            </div>
            <span className={`px-3 py-1 rounded-full text-xs font-medium ${
              keyStatus?.openai
                ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400'
                : 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400'
            }`}>
              {keyStatus?.openai ? 'Configured' : 'Not Configured'}
            </span>
          </div>

          {/* Anthropic */}
          <div className="flex items-center justify-between p-4 bg-slate-50 dark:bg-slate-900/50 rounded-lg border border-slate-200 dark:border-slate-700">
            <div className="flex items-center gap-3">
              <div className={`w-10 h-10 rounded-full flex items-center justify-center ${
                keyStatus?.anthropic 
                  ? 'bg-green-100 dark:bg-green-900/30' 
                  : 'bg-red-100 dark:bg-red-900/30'
              }`}>
                {keyStatus?.anthropic ? (
                  <CheckCircle className="h-5 w-5 text-green-600 dark:text-green-400" />
                ) : (
                  <XCircle className="h-5 w-5 text-red-600 dark:text-red-400" />
                )}
              </div>
              <div>
                <h3 className="font-medium text-slate-900 dark:text-white">Anthropic</h3>
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  Claude 3.5 Sonnet and other Claude models
                </p>
              </div>
            </div>
            <span className={`px-3 py-1 rounded-full text-xs font-medium ${
              keyStatus?.anthropic
                ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400'
                : 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400'
            }`}>
              {keyStatus?.anthropic ? 'Configured' : 'Not Configured'}
            </span>
          </div>

          {/* Google Gemini */}
          <div className="flex items-center justify-between p-4 bg-slate-50 dark:bg-slate-900/50 rounded-lg border border-slate-200 dark:border-slate-700">
            <div className="flex items-center gap-3">
              <div className={`w-10 h-10 rounded-full flex items-center justify-center ${
                keyStatus?.google 
                  ? 'bg-green-100 dark:bg-green-900/30' 
                  : 'bg-red-100 dark:bg-red-900/30'
              }`}>
                {keyStatus?.google ? (
                  <CheckCircle className="h-5 w-5 text-green-600 dark:text-green-400" />
                ) : (
                  <XCircle className="h-5 w-5 text-red-600 dark:text-red-400" />
                )}
              </div>
              <div>
                <h3 className="font-medium text-slate-900 dark:text-white">Google Gemini</h3>
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  Gemini Pro and Gemini models
                </p>
              </div>
            </div>
            <span className={`px-3 py-1 rounded-full text-xs font-medium ${
              keyStatus?.google
                ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400'
                : 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400'
            }`}>
              {keyStatus?.google ? 'Configured' : 'Not Configured'}
            </span>
          </div>
        </CardContent>
      </Card>

      {/* AI Usage Statistics */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="flex items-center text-slate-900 dark:text-white">
                <TrendingUp className="h-5 w-5 mr-2 text-purple-600 dark:text-green-400" />
                AI Usage Statistics
              </CardTitle>
              <CardDescription className="dark:text-slate-400 mt-2">
                Token usage and cost tracking for AI-powered scans
                {userFilter !== 'all' && (
                  <span className="ml-2 text-purple-600 dark:text-green-400">
                    (Filtered by user)
                  </span>
                )}
              </CardDescription>
            </div>
            <div className="flex items-center gap-2">
              {/* User Filter - Searchable Combobox */}
              <Popover open={userSearchOpen} onOpenChange={setUserSearchOpen}>
                <PopoverTrigger asChild>
                  <Button
                    variant="outline"
                    role="combobox"
                    aria-expanded={userSearchOpen}
                    className="w-[220px] justify-between"
                  >
                    <Users className="h-4 w-4 mr-2 flex-shrink-0 opacity-50" />
                    <span className="truncate">{selectedUserName}</span>
                    <Search className="ml-2 h-4 w-4 shrink-0 opacity-50" />
                  </Button>
                </PopoverTrigger>
                <PopoverContent className="w-[280px] p-0" align="end">
                  <Command>
                    <CommandInput placeholder="Search users..." />
                    <CommandList>
                      <CommandEmpty>No user found.</CommandEmpty>
                      <CommandGroup>
                        <CommandItem
                          value="all"
                          onSelect={() => {
                            setUserFilter('all')
                            setUserSearchOpen(false)
                          }}
                        >
                          <Check className={`mr-2 h-4 w-4 ${userFilter === 'all' ? 'opacity-100' : 'opacity-0'}`} />
                          All Users
                        </CommandItem>
                        {usersList.map((user) => (
                          <CommandItem
                            key={user.id}
                            value={`${user.name || ''} ${user.email}`}
                            onSelect={() => {
                              setUserFilter(user.id)
                              setUserSearchOpen(false)
                            }}
                          >
                            <Check className={`mr-2 h-4 w-4 ${userFilter === user.id ? 'opacity-100' : 'opacity-0'}`} />
                            <div className="flex flex-col">
                              <span>{user.name || user.email}</span>
                              {user.name && <span className="text-xs text-slate-500">{user.email}</span>}
                            </div>
                          </CommandItem>
                        ))}
                      </CommandGroup>
                    </CommandList>
                  </Command>
                </PopoverContent>
              </Popover>
              {/* Period Filter */}
              <Select value={usagePeriod} onValueChange={setUsagePeriod}>
                <SelectTrigger className="w-[160px]">
                  <Calendar className="h-4 w-4 mr-2 flex-shrink-0" />
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="1d">Last 24h</SelectItem>
                  <SelectItem value="7d">Last 7 days</SelectItem>
                  <SelectItem value="30d">Last 30 days</SelectItem>
                  <SelectItem value="90d">Last 90 days</SelectItem>
                  <SelectItem value="1y">Last year</SelectItem>
                  <SelectItem value="all">All time</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {isLoadingUsage ? (
            <div className="flex items-center justify-center py-8">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-purple-600 dark:border-green-400"></div>
            </div>
          ) : usageStats ? (
            <div className="space-y-6">
              {/* Summary Stats */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="p-4 bg-slate-50 dark:bg-slate-900/50 rounded-lg border border-slate-200 dark:border-slate-700">
                  <div className="flex items-center gap-2 text-slate-500 dark:text-slate-400 text-sm mb-1">
                    <Bot className="h-4 w-4" />
                    AI Scans
                  </div>
                  <p className="text-2xl font-bold text-slate-900 dark:text-white">
                    {usageStats.summary.total_scans.toLocaleString()}
                  </p>
                </div>
                <div className="p-4 bg-slate-50 dark:bg-slate-900/50 rounded-lg border border-slate-200 dark:border-slate-700">
                  <div className="flex items-center gap-2 text-slate-500 dark:text-slate-400 text-sm mb-1">
                    <Cpu className="h-4 w-4" />
                    Total Tokens
                  </div>
                  <p className="text-2xl font-bold text-slate-900 dark:text-white">
                    {usageStats.summary.total_tokens.toLocaleString()}
                  </p>
                </div>
                <div className="p-4 bg-purple-50 dark:bg-purple-900/30 rounded-lg border border-purple-200 dark:border-purple-700">
                  <div className="flex items-center gap-2 text-purple-600 dark:text-purple-400 text-sm mb-1">
                    <DollarSign className="h-4 w-4" />
                    Total Cost
                  </div>
                  <p className="text-2xl font-bold text-purple-700 dark:text-purple-300">
                    ${usageStats.summary.total_cost_usd.toFixed(2)}
                  </p>
                </div>
                <div className="p-4 bg-slate-50 dark:bg-slate-900/50 rounded-lg border border-slate-200 dark:border-slate-700">
                  <div className="flex items-center gap-2 text-slate-500 dark:text-slate-400 text-sm mb-1">
                    <TrendingUp className="h-4 w-4" />
                    Avg/Scan
                  </div>
                  <p className="text-2xl font-bold text-slate-900 dark:text-white">
                    ${usageStats.summary.avg_cost_per_scan.toFixed(3)}
                  </p>
                </div>
              </div>

              {/* By Model Breakdown */}
              {usageStats.by_model.length > 0 && (
                <div>
                  <h4 className="text-sm font-medium text-slate-700 dark:text-slate-300 mb-3">Usage by Model</h4>
                  <div className="space-y-2">
                    {usageStats.by_model.slice(0, 5).map((stat, idx) => (
                      <div 
                        key={idx}
                        className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-900/50 rounded-lg border border-slate-200 dark:border-slate-700"
                      >
                        <div className="flex items-center gap-2">
                          <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                            stat.provider === 'OPENAI' ? 'bg-emerald-100 dark:bg-emerald-900/30 text-emerald-700 dark:text-emerald-400' :
                            stat.provider === 'ANTHROPIC' ? 'bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-400' :
                            'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400'
                          }`}>
                            {stat.provider}
                          </span>
                          <span className="font-medium text-slate-900 dark:text-white">{stat.model}</span>
                        </div>
                        <div className="flex items-center gap-4 text-sm">
                          <span className="text-slate-500 dark:text-slate-400">
                            {stat.scans} scans
                          </span>
                          <span className="text-slate-500 dark:text-slate-400">
                            {stat.tokens.toLocaleString()} tokens
                          </span>
                          <span className="font-medium text-purple-600 dark:text-purple-400">
                            ${stat.cost.toFixed(4)}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {usageStats.summary.total_scans === 0 && (
                <div className="text-center py-8 text-slate-500 dark:text-slate-400">
                  <Bot className="h-12 w-12 mx-auto mb-3 opacity-50" />
                  <p>No AI scans completed in this period</p>
                </div>
              )}
            </div>
          ) : (
            <div className="text-center py-8 text-slate-500 dark:text-slate-400">
              <p>Failed to load usage statistics</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* AI Models Configuration */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <CardTitle className="flex items-center justify-between text-slate-900 dark:text-white">
            <div className="flex items-center">
              <Bot className="h-5 w-5 mr-2 text-purple-600 dark:text-green-400" />
              AI Models
              {isLoadingModels && (
                <span className="ml-2 text-xs text-slate-500 dark:text-slate-400">(Loading...)</span>
              )}
            </div>
            <Dialog open={showAddModelDialog} onOpenChange={setShowAddModelDialog}>
              <DialogTrigger asChild>
                <Button size="sm" className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700">
                  <Plus className="h-4 w-4 mr-1" /> Add Model
                </Button>
              </DialogTrigger>
              <DialogContent className="sm:max-w-md">
                <DialogHeader>
                  <DialogTitle>Add AI Model</DialogTitle>
                  <DialogDescription>
                    Add a new model ID that your AI provider supports
                  </DialogDescription>
                </DialogHeader>
                <div className="space-y-4 py-4">
                  <div className="space-y-2">
                    <Label>Provider</Label>
                    <Select value={newModel.providerId} onValueChange={(v) => setNewModel({...newModel, providerId: v})}>
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {aiProviders.map(p => (
                          <SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-2">
                    <Label>Model ID *</Label>
                    <Input
                      placeholder="e.g., gpt-5, claude-4-opus"
                      value={newModel.modelId}
                      onChange={(e) => setNewModel({...newModel, modelId: e.target.value})}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>Display Name *</Label>
                    <Input
                      placeholder="e.g., GPT-5, Claude 4 Opus"
                      value={newModel.name}
                      onChange={(e) => setNewModel({...newModel, name: e.target.value})}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>Description</Label>
                    <Input
                      placeholder="Brief description"
                      value={newModel.description}
                      onChange={(e) => setNewModel({...newModel, description: e.target.value})}
                    />
                  </div>

                </div>
                <DialogFooter>
                  <Button variant="outline" onClick={() => setShowAddModelDialog(false)}>Cancel</Button>
                  <Button onClick={handleAddModel} className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700">
                    Add Model
                  </Button>
                </DialogFooter>
              </DialogContent>
            </Dialog>
          </CardTitle>
          <CardDescription className="dark:text-slate-400">
            Available AI models for vulnerability analysis
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {aiProviders.map(provider => {
            const providerColors: Record<string, { bg: string; text: string; dot: string }> = {
              openai: { bg: 'bg-green-100 dark:bg-green-900/30', text: 'text-green-600 dark:text-green-400', dot: '#10a37f' },
              anthropic: { bg: 'bg-amber-100 dark:bg-amber-900/30', text: 'text-amber-600 dark:text-amber-400', dot: '#d97706' },
              gemini: { bg: 'bg-blue-100 dark:bg-blue-900/30', text: 'text-blue-600 dark:text-blue-400', dot: '#4285f4' },
            }
            const colors = providerColors[provider.id] || { bg: 'bg-purple-100 dark:bg-purple-900/30', text: 'text-purple-600 dark:text-purple-400', dot: '#9333ea' }
            const hasApiKey = provider.id === 'openai' ? keyStatus?.openai
              : provider.id === 'anthropic' ? keyStatus?.anthropic
              : keyStatus?.google
            const activeModels = provider.models.filter(m => m.isActive !== false)
            const inactiveModels = provider.models.filter(m => m.isActive === false)
            
            return (
              <div key={provider.id} className="space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="font-semibold text-slate-900 dark:text-white flex items-center gap-2">
                    <span className="w-3 h-3 rounded-full" style={{ backgroundColor: colors.dot }}></span>
                    {provider.name}
                    <span className="text-xs text-slate-500 dark:text-slate-400">
                      ({activeModels.length} active{inactiveModels.length > 0 ? `, ${inactiveModels.length} hidden` : ''})
                    </span>
                  </h3>
                  <span className={`text-xs px-2 py-1 rounded-full flex items-center gap-1 ${
                    hasApiKey
                      ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
                      : 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'
                  }`}>
                    <Key className="h-3 w-3" />
                    {hasApiKey ? 'API Key Configured' : 'No API Key'}
                  </span>
                </div>
                <div className="grid gap-2">
                  {activeModels.map(model => (
                    <div key={model.id} className={`flex items-center justify-between p-3 rounded-lg border ${
                      hasApiKey
                        ? 'bg-slate-50 dark:bg-slate-700/50 border-slate-200 dark:border-slate-600'
                        : 'bg-slate-100 dark:bg-slate-800 border-slate-200 dark:border-slate-700 opacity-60'
                    }`}>
                      <div className="flex items-center gap-3">
                        <div className={`w-8 h-8 rounded-full flex items-center justify-center ${hasApiKey ? colors.bg : 'bg-slate-200 dark:bg-slate-700'}`}>
                          <Bot className={`h-4 w-4 ${hasApiKey ? colors.text : 'text-slate-400'}`} />
                        </div>
                        <div>
                          <p className="font-medium text-slate-900 dark:text-white flex items-center gap-2">
                            {model.name}
                            {model.recommended && (
                              <span className="text-xs bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-400 px-1.5 py-0.5 rounded">
                                Recommended
                              </span>
                            )}
                            {!model.isBuiltIn && (
                              <span className="text-xs bg-slate-200 dark:bg-slate-600 text-slate-600 dark:text-slate-300 px-1.5 py-0.5 rounded">
                                Custom
                              </span>
                            )}
                          </p>
                          <p className="text-xs text-slate-500 dark:text-slate-400">
                            <code className="bg-slate-200 dark:bg-slate-600 px-1 rounded">{model.id}</code>
                            <span className="mx-2">•</span>
                            {model.description}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Button
                          size="sm"
                          variant="ghost"
                          className="text-red-500 hover:text-red-700 hover:bg-red-50 dark:hover:bg-red-900/20"
                          onClick={() => handleDeleteModel(model.dbId!, model.name)}
                          title={model.isBuiltIn ? 'Hide model' : 'Delete model'}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  ))}
                  {/* Inactive/Hidden Models */}
                  {inactiveModels.length > 0 && (
                    <div className="border-t border-dashed border-slate-300 dark:border-slate-600 pt-2 mt-2">
                      <p className="text-xs text-slate-500 dark:text-slate-400 mb-2">Hidden models (click to restore):</p>
                      <div className="flex flex-wrap gap-2">
                        {inactiveModels.map(model => (
                          <Button
                            key={model.id}
                            size="sm"
                            variant="outline"
                            className="text-xs opacity-60 hover:opacity-100"
                            onClick={() => handleActivateModel(model.dbId!)}
                          >
                            <Plus className="h-3 w-3 mr-1" />
                            {model.name}
                          </Button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )
          })}
        </CardContent>
      </Card>
        </>
      )}
    </div>
  )
}
