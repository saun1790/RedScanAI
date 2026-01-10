'use client'

import { useState, useEffect } from 'react'
import { useSession } from 'next-auth/react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Settings as SettingsIcon, User, AlertCircle, Key, Check, X, Eye, EyeOff, Loader2 } from 'lucide-react'
import { toast } from 'sonner'

interface ApiKeyStatus {
  aiKeySource: string
  canUseAI: boolean
  aiAnalysisEnabled: boolean
  keys: {
    openai: { configured: boolean; masked: string | null }
    anthropic: { configured: boolean; masked: string | null }
    gemini: { configured: boolean; masked: string | null }
  }
}

export default function SettingsPage() {
  const { data: session, status } = useSession()
  const [apiKeyStatus, setApiKeyStatus] = useState<ApiKeyStatus | null>(null)
  const [loadingKeys, setLoadingKeys] = useState(true)
  
  // Form states for each provider
  const [showOpenaiInput, setShowOpenaiInput] = useState(false)
  const [showAnthropicInput, setShowAnthropicInput] = useState(false)
  const [showGeminiInput, setShowGeminiInput] = useState(false)
  
  const [openaiKey, setOpenaiKey] = useState('')
  const [anthropicKey, setAnthropicKey] = useState('')
  const [geminiKey, setGeminiKey] = useState('')
  
  const [savingProvider, setSavingProvider] = useState<string | null>(null)

  useEffect(() => {
    if (status === 'authenticated') {
      loadApiKeyStatus()
    }
  }, [status])

  const loadApiKeyStatus = async () => {
    try {
      const response = await fetch('/api/users/me/api-keys')
      if (response.ok) {
        const data = await response.json()
        setApiKeyStatus(data)
      }
    } catch (error) {
      console.error('Failed to load API key status:', error)
    } finally {
      setLoadingKeys(false)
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
        loadApiKeyStatus()
        // Reset form
        if (provider === 'openai') { setOpenaiKey(''); setShowOpenaiInput(false) }
        if (provider === 'anthropic') { setAnthropicKey(''); setShowAnthropicInput(false) }
        if (provider === 'gemini') { setGeminiKey(''); setShowGeminiInput(false) }
      } else {
        const data = await response.json()
        toast.error(data.detail || 'Failed to save API key')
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
        loadApiKeyStatus()
      } else {
        toast.error('Failed to delete API key')
      }
    } catch (error) {
      toast.error('Failed to delete API key')
    } finally {
      setSavingProvider(null)
    }
  }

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

  const renderKeyInput = (
    provider: 'openai' | 'anthropic' | 'gemini',
    showInput: boolean,
    setShowInput: (v: boolean) => void,
    keyValue: string,
    setKeyValue: (v: string) => void
  ) => {
    const keyInfo = apiKeyStatus?.keys[provider]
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

      {/* API Keys Card - Only show if user has AI access and uses own keys */}
      {apiKeyStatus?.canUseAI && (
        <Card className="dark:bg-slate-800 dark:border-slate-700">
          <CardHeader>
            <CardTitle className="flex items-center text-slate-900 dark:text-white">
              <Key className="h-5 w-5 mr-2 text-purple-600 dark:text-green-400" />
              AI API Keys
            </CardTitle>
            <CardDescription className="dark:text-slate-400">
              {apiKeyStatus?.aiKeySource === 'own' ? (
                'Configure your own API keys for AI-powered vulnerability analysis'
              ) : (
                'Your account uses organization API keys managed by administrators'
              )}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {apiKeyStatus?.aiKeySource === 'own' ? (
              <>
                {loadingKeys ? (
                  <div className="flex items-center justify-center py-8">
                    <Loader2 className="h-6 w-6 animate-spin text-purple-600" />
                  </div>
                ) : (
                  <div className="space-y-3">
                    {renderKeyInput('openai', showOpenaiInput, setShowOpenaiInput, openaiKey, setOpenaiKey)}
                    {renderKeyInput('anthropic', showAnthropicInput, setShowAnthropicInput, anthropicKey, setAnthropicKey)}
                    {renderKeyInput('gemini', showGeminiInput, setShowGeminiInput, geminiKey, setGeminiKey)}
                  </div>
                )}
                <div className="p-3 rounded-lg bg-amber-50 dark:bg-amber-900/20 text-amber-800 dark:text-amber-400 text-sm border border-amber-200 dark:border-amber-700">
                  <p className="font-medium">Security Note</p>
                  <p className="mt-1">Your API keys are encrypted before being stored. Never share your API keys with anyone.</p>
                </div>
              </>
            ) : (
              <div className="p-4 rounded-lg bg-blue-50 dark:bg-blue-900/30 text-blue-800 dark:text-blue-400 border border-blue-200 dark:border-blue-700">
                <div className="flex items-start gap-3">
                  <AlertCircle className="h-5 w-5 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="font-semibold">Organization API Keys</p>
                    <p className="text-sm mt-1">
                      Your account is configured to use organization-level API keys. These are managed by your administrator and shared across the organization.
                      {session?.user?.role === 'SUPER_ADMIN' || session?.user?.role === 'ADMIN' ? (
                        <> Go to <a href="/dashboard/ai-status" className="underline font-medium">AI Status</a> to manage settings.</>
                      ) : (
                        <> Contact your administrator if you have questions.</>
                      )}
                    </p>
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* AI Not Enabled */}
      {!apiKeyStatus?.canUseAI && !loadingKeys && (
        <div className="p-4 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 border border-slate-200 dark:border-slate-700">
          <div className="flex items-start gap-3">
            <AlertCircle className="h-5 w-5 flex-shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold">AI Access Disabled</p>
              <p className="text-sm mt-1">
                AI-powered analysis is not enabled for your account. Contact your administrator to request access.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
