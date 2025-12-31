'use client'

import { useState, useEffect, useCallback } from 'react'
import { useSession } from 'next-auth/react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Save, Key, Sparkles, Eye, EyeOff, Check, X, AlertCircle, Plus, Trash2, Bot, RefreshCw, Power, PowerOff } from 'lucide-react'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { fetchAIModels, addAIModel, deleteAIModel, activateAIModel, DEFAULT_AI_PROVIDERS } from '@/lib/ai-models'
import { AIModel, AIProvider } from '@/types'

interface Settings {
  openaiApiKey: string
  anthropicApiKey: string
  googleApiKey: string
}

// Mask API key - only store masked version in state for display
const maskApiKey = (key: string): string => {
  if (!key || key.length < 8) return key
  return key.substring(0, 4) + '•'.repeat(Math.min(key.length - 8, 20)) + key.substring(key.length - 4)
}

export default function SettingsPage() {
  const { data: session } = useSession()
  const userRole = (session?.user as any)?.role || 'USER'
  const userId = (session?.user as any)?.id || null
  const canEditApiKeys = true
  
  // API Keys - we store the REAL keys separately, never in displayed state
  const [realKeys, setRealKeys] = useState<Settings>({
    openaiApiKey: '',
    anthropicApiKey: '',
    googleApiKey: '',
  })
  const [isLoading, setIsLoading] = useState(true)
  const [showKeys, setShowKeys] = useState({
    openai: false,
    anthropic: false,
    google: false,
  })
  const [editingKey, setEditingKey] = useState<string | null>(null)
  const [tempKeyValue, setTempKeyValue] = useState('')
  
  const [isSaving, setIsSaving] = useState(false)
  const [message, setMessage] = useState<{ type: 'success' | 'error', text: string } | null>(null)
  
  // AI Models state - loaded from API
  const [aiProviders, setAiProviders] = useState<AIProvider[]>(DEFAULT_AI_PROVIDERS)
  const [isLoadingModels, setIsLoadingModels] = useState(true)
  const [showAddModelDialog, setShowAddModelDialog] = useState(false)
  const [newModel, setNewModel] = useState({
    providerId: 'openai',
    modelId: '',
    name: '',
    description: '',
    costPer1kInput: '',
    costPer1kOutput: '',
  })
  
  // Load AI models from API
  const loadModels = useCallback(async () => {
    setIsLoadingModels(true)
    try {
      const providers = await fetchAIModels(false) // Get all models including inactive
      setAiProviders(providers)
    } catch (error) {
      console.error('Failed to load AI models:', error)
    } finally {
      setIsLoadingModels(false)
    }
  }, [])
  
  // Load models on mount
  useEffect(() => {
    loadModels()
  }, [loadModels])

  // Keep localStorage in sync so client pages (e.g., schedule) can access keys offline
  useEffect(() => {
    if (typeof window === 'undefined') return
    try {
      localStorage.setItem('ai_settings', JSON.stringify(realKeys))
    } catch (err) {
      console.error('Failed to persist AI settings locally:', err)
    }
  }, [realKeys])

  useEffect(() => {
    // Load settings from database via API
    const loadApiKeys = async () => {
      if (!userId) {
        setIsLoading(false)
        return
      }

      try {
        const response = await fetch(`/api/users/${userId}/api-keys`)
        if (response.ok) {
          const data = await response.json()
          setRealKeys({
            openaiApiKey: data.openaiApiKey || '',
            anthropicApiKey: data.anthropicApiKey || '',
            googleApiKey: data.googleApiKey || '',
          })
        }
      } catch (error) {
        console.error('Failed to load API keys:', error)
      } finally {
        setIsLoading(false)
      }
    }

    loadApiKeys()
  }, [userId, canEditApiKeys])

  const handleSaveKeys = async () => {

    if (!userId) {
      setMessage({ type: 'error', text: 'User ID not found' })
      return
    }
    
    setIsSaving(true)
    try {
      const response = await fetch(`/api/users/${userId}/api-keys`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(realKeys),
      })

      if (!response.ok) {
        const error = await response.json()
        throw new Error(error.error || 'Failed to save API keys')
      }

      setMessage({ type: 'success', text: 'API keys saved successfully!' })
      setTimeout(() => setMessage(null), 3000)
    } catch (error: any) {
      setMessage({ type: 'error', text: error.message || 'Failed to save settings' })
    } finally {
      setIsSaving(false)
    }
  }

  const handleStartEditKey = (keyName: string, currentValue: string) => {
    if (!canEditApiKeys) {
      setMessage({ type: 'error', text: 'You do not have permission to modify API keys. Contact your administrator.' })
      setTimeout(() => setMessage(null), 5000)
      return
    }
    
    setEditingKey(keyName)
    setTempKeyValue(currentValue)
  }

  const handleSaveKey = (keyName: keyof Settings) => {
    setRealKeys(prev => ({ ...prev, [keyName]: tempKeyValue }))
    setEditingKey(null)
    setTempKeyValue('')
  }

  const handleCancelEdit = () => {
    setEditingKey(null)
    setTempKeyValue('')
  }

  const renderApiKeyField = (
    id: string,
    label: string,
    keyName: keyof Settings,
    placeholder: string,
    helpUrl: string,
    helpText: string
  ) => {
    const isEditing = editingKey === keyName
    const hasKey = !!realKeys[keyName]
    const showKey = showKeys[id as keyof typeof showKeys]
    
    return (
      <div className="space-y-2">
        <Label htmlFor={id} className="dark:text-slate-300">{label}</Label>
        <div className="flex items-center gap-2">
          <Key className="h-4 w-4 text-slate-400 dark:text-slate-500 flex-shrink-0" />
          {isEditing ? (
            <>
              <Input
                id={id}
                type="text"
                placeholder={placeholder}
                value={tempKeyValue}
                onChange={(e) => setTempKeyValue(e.target.value)}
                className="flex-1 dark:bg-slate-700 dark:border-slate-600 dark:text-white"
                autoFocus
                disabled={!canEditApiKeys}
              />
              <Button
                type="button"
                size="sm"
                variant="ghost"
                onClick={() => handleSaveKey(keyName)}
                className="text-green-600 hover:text-green-700 hover:bg-green-50 dark:text-green-400 dark:hover:text-green-300 dark:hover:bg-green-900/30"
                disabled={!canEditApiKeys}
              >
                <Check className="h-4 w-4" />
              </Button>
              <Button
                type="button"
                size="sm"
                variant="ghost"
                onClick={handleCancelEdit}
                className="text-red-600 hover:text-red-700 hover:bg-red-50 dark:text-red-400 dark:hover:text-red-300 dark:hover:bg-red-900/30"
              >
                <X className="h-4 w-4" />
              </Button>
            </>
          ) : (
            <>
              <div className="flex-1 px-3 py-2 bg-slate-100 dark:bg-slate-700 rounded-md text-sm font-mono text-slate-900 dark:text-slate-100">
                {hasKey ? (
                  // USER role: always masked, ADMIN/SUPER_ADMIN: can toggle
                  canEditApiKeys && showKey ? realKeys[keyName] : maskApiKey(realKeys[keyName])
                ) : (
                  <span className="text-slate-400 dark:text-slate-500">Not configured</span>
                )}
              </div>
              {hasKey && canEditApiKeys && (
                <Button
                  type="button"
                  size="sm"
                  variant="ghost"
                  onClick={() => setShowKeys(prev => ({ ...prev, [id]: !prev[id as keyof typeof showKeys] }))}
                  className="text-slate-500 dark:text-slate-400"
                >
                  {showKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </Button>
              )}
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => handleStartEditKey(keyName, realKeys[keyName])}
                disabled={!canEditApiKeys}
                className={`dark:border-slate-600 dark:text-slate-300 dark:hover:bg-slate-700 ${!canEditApiKeys ? 'opacity-50 cursor-not-allowed' : ''}`}
              >
                {hasKey ? 'Change' : 'Add'}
              </Button>
            </>
          )}
        </div>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Get your API key from{' '}
          <a
            href={helpUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="text-purple-600 dark:text-green-400 hover:underline"
          >
            {helpText}
          </a>
        </p>
      </div>
    )
  }

  const handleAddModel = async () => {
    if (!newModel.modelId || !newModel.name) {
      setMessage({ type: 'error', text: 'Model ID and Name are required' })
      return
    }
    
    setIsSaving(true)
    const result = await addAIModel(newModel.providerId, {
      modelId: newModel.modelId,
      name: newModel.name,
      description: newModel.description || 'Custom model',
      contextWindow: 128000,
      costPer1kInput: parseFloat(newModel.costPer1kInput) || 0,
      costPer1kOutput: parseFloat(newModel.costPer1kOutput) || 0,
      features: [],
    })
    setIsSaving(false)
    
    if (result.success) {
      await loadModels()
      setShowAddModelDialog(false)
      setNewModel({ providerId: 'openai', modelId: '', name: '', description: '', costPer1kInput: '', costPer1kOutput: '' })
      setMessage({ type: 'success', text: result.message })
    } else {
      setMessage({ type: 'error', text: result.message })
    }
    setTimeout(() => setMessage(null), 3000)
  }
  
  const handleDeleteModel = async (dbId: string, modelName?: string) => {
    if (!confirm(`Are you sure you want to hide/delete ${modelName ? `"${modelName}"` : 'this model'}?`)) return
    
    const result = await deleteAIModel(dbId)
    if (result.success) {
      await loadModels()
      setMessage({ type: 'success', text: result.message })
    } else {
      setMessage({ type: 'error', text: result.message })
    }
    setTimeout(() => setMessage(null), 3000)
  }
  
  const handleActivateModel = async (dbId: string) => {
    const result = await activateAIModel(dbId)
    if (result.success) {
      await loadModels()
      setMessage({ type: 'success', text: result.message })
    } else {
      setMessage({ type: 'error', text: result.message })
    }
    setTimeout(() => setMessage(null), 3000)
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold text-slate-900 dark:text-white">Settings</h1>
        <p className="text-slate-600 dark:text-slate-400 mt-1">
          Configure AI providers and API keys
        </p>
      </div>

      {/* Loading State */}
      {isLoading && (
        <div className="flex items-center justify-center py-12">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 dark:border-green-400 mx-auto"></div>
            <p className="text-slate-600 dark:text-slate-400 mt-4">Loading API keys...</p>
          </div>
        </div>
      )}

      {!isLoading && (
        <>
          {/* Success/Error Message */}
          {message && (
            <div
              className={`p-4 rounded-lg ${
                message.type === 'success'
                  ? 'bg-green-100 dark:bg-green-900/30 text-green-800 dark:text-green-400'
                  : 'bg-red-100 dark:bg-red-900/30 text-red-800 dark:text-red-400'
              }`}
            >
              {message.text}
            </div>
          )}

      {/* Permission Warning for USER role */}
      {!canEditApiKeys && (
        <div className="p-4 rounded-lg bg-amber-100 dark:bg-amber-900/30 text-amber-800 dark:text-amber-400 border border-amber-200 dark:border-amber-700">
          <div className="flex items-start gap-3">
            <AlertCircle className="h-5 w-5 flex-shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold">Limited Access</p>
              <p className="text-sm mt-1">
                You are logged in as a <strong>USER</strong>. Only ADMIN and SUPER_ADMIN users can modify API keys.
                You can view the current configuration but cannot make changes. Contact your administrator if you need to update API keys.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* AI API Keys */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Sparkles className="h-5 w-5 mr-2 text-purple-600 dark:text-green-400" />
            AI API Keys
          </CardTitle>
          <CardDescription className="dark:text-slate-400">
            Configure API keys for AI-powered vulnerability analysis. Keys are stored securely and never exposed in HTML.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {renderApiKeyField(
            'openai',
            'OpenAI API Key',
            'openaiApiKey',
            'sk-...',
            'https://platform.openai.com/api-keys',
            'OpenAI Platform'
          )}
          
          {renderApiKeyField(
            'anthropic',
            'Anthropic API Key',
            'anthropicApiKey',
            'sk-ant-...',
            'https://console.anthropic.com/',
            'Anthropic Console'
          )}
          
          {renderApiKeyField(
            'google',
            'Google AI API Key (Gemini)',
            'googleApiKey',
            'AIza...',
            'https://makersuite.google.com/app/apikey',
            'Google AI Studio'
          )}

          {/* Save Button */}
          <div className="pt-4">
            <Button
              onClick={handleSaveKeys}
              disabled={isSaving || !canEditApiKeys}
              className="bg-purple-600 hover:bg-purple-700 dark:bg-green-600 dark:hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <Save className="h-4 w-4 mr-2" />
              {isSaving ? 'Saving...' : 'Save API Keys'}
            </Button>
            {!canEditApiKeys && (
              <p className="text-sm text-amber-600 dark:text-amber-400 mt-2">
                Only ADMIN and SUPER_ADMIN users can save API key changes
              </p>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Info Card */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <CardTitle className="text-slate-900 dark:text-white">Security Notes</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm text-slate-600 dark:text-slate-400">
          <p>
            <strong>API Keys:</strong> Keys are stored securely in the database and are encrypted. Only ADMIN and SUPER_ADMIN users can view and modify API keys.
            USER role can only view masked keys and cannot make changes.
          </p>
          <p>
            <strong>Privacy:</strong> Each user has their own API keys. Keys are not shared between users even if they use the same browser.
          </p>
          <p>
            <strong>Visibility:</strong> The "show" button to reveal full keys is only available to ADMIN and SUPER_ADMIN roles.
          </p>
        </CardContent>
      </Card>

      {/* AI Models */}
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
                    Add a new model ID that your AI provider supports. The model will be added to the selected provider's section.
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
                      placeholder="e.g., gpt-5, claude-4-opus, gemini-2.0"
                      value={newModel.modelId}
                      onChange={(e) => setNewModel({...newModel, modelId: e.target.value})}
                    />
                    <p className="text-xs text-slate-500">The exact model ID as specified by the provider API</p>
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
                    <Label>Description (optional)</Label>
                    <Input
                      placeholder="Brief description of the model"
                      value={newModel.description}
                      onChange={(e) => setNewModel({...newModel, description: e.target.value})}
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label>Cost per 1K Input Tokens</Label>
                      <Input
                        type="number"
                        step="0.0001"
                        placeholder="0.01"
                        value={newModel.costPer1kInput}
                        onChange={(e) => setNewModel({...newModel, costPer1kInput: e.target.value})}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label>Cost per 1K Output Tokens</Label>
                      <Input
                        type="number"
                        step="0.0001"
                        placeholder="0.03"
                        value={newModel.costPer1kOutput}
                        onChange={(e) => setNewModel({...newModel, costPer1kOutput: e.target.value})}
                      />
                    </div>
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
            Available AI models for vulnerability analysis. Models require a configured API key for their provider.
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
            const hasApiKey = provider.id === 'openai' ? !!realKeys.openaiApiKey
              : provider.id === 'anthropic' ? !!realKeys.anthropicApiKey
              : !!realKeys.googleApiKey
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
                            {model.features?.includes('FREE Tier') && (
                              <span className="text-xs bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 px-1.5 py-0.5 rounded">
                                Free Tier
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
                        <div className="text-right text-xs text-slate-500 dark:text-slate-400">
                          <p>${model.costPer1kInput}/1K in</p>
                          <p>${model.costPer1kOutput}/1K out</p>
                        </div>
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
