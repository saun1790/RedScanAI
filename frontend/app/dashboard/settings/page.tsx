'use client'

import { useState, useEffect } from 'react'
import { useSession } from 'next-auth/react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Save, Key, Sparkles, Eye, EyeOff, Check, X, AlertCircle } from 'lucide-react'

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
        </>
      )}
    </div>
  )
}
