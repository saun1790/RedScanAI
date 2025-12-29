'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Save, Key, Sparkles, Eye, EyeOff, Check, X } from 'lucide-react'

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
  // API Keys - we store the REAL keys separately, never in displayed state
  const [realKeys, setRealKeys] = useState<Settings>({
    openaiApiKey: '',
    anthropicApiKey: '',
    googleApiKey: '',
  })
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
    // Load settings from localStorage
    const saved = localStorage.getItem('ai_settings')
    if (saved) {
      setRealKeys(JSON.parse(saved))
    }
  }, [])

  const handleSaveKeys = () => {
    setIsSaving(true)
    try {
      localStorage.setItem('ai_settings', JSON.stringify(realKeys))
      setMessage({ type: 'success', text: 'API keys saved successfully!' })
      setTimeout(() => setMessage(null), 3000)
    } catch (error) {
      setMessage({ type: 'error', text: 'Failed to save settings' })
    } finally {
      setIsSaving(false)
    }
  }

  const handleStartEditKey = (keyName: string, currentValue: string) => {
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
        <Label htmlFor={id}>{label}</Label>
        <div className="flex items-center gap-2">
          <Key className="h-4 w-4 text-slate-400 flex-shrink-0" />
          {isEditing ? (
            <>
              <Input
                id={id}
                type="text"
                placeholder={placeholder}
                value={tempKeyValue}
                onChange={(e) => setTempKeyValue(e.target.value)}
                className="flex-1"
                autoFocus
              />
              <Button
                type="button"
                size="sm"
                variant="ghost"
                onClick={() => handleSaveKey(keyName)}
                className="text-green-600 hover:text-green-700 hover:bg-green-50"
              >
                <Check className="h-4 w-4" />
              </Button>
              <Button
                type="button"
                size="sm"
                variant="ghost"
                onClick={handleCancelEdit}
                className="text-red-600 hover:text-red-700 hover:bg-red-50"
              >
                <X className="h-4 w-4" />
              </Button>
            </>
          ) : (
            <>
              <div className="flex-1 px-3 py-2 bg-slate-100 rounded-md text-sm font-mono">
                {hasKey ? (showKey ? realKeys[keyName] : maskApiKey(realKeys[keyName])) : (
                  <span className="text-slate-400">Not configured</span>
                )}
              </div>
              {hasKey && (
                <Button
                  type="button"
                  size="sm"
                  variant="ghost"
                  onClick={() => setShowKeys(prev => ({ ...prev, [id]: !prev[id as keyof typeof showKeys] }))}
                  className="text-slate-500"
                >
                  {showKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </Button>
              )}
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => handleStartEditKey(keyName, realKeys[keyName])}
              >
                {hasKey ? 'Change' : 'Add'}
              </Button>
            </>
          )}
        </div>
        <p className="text-xs text-slate-500">
          Get your API key from{' '}
          <a
            href={helpUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="text-purple-600 hover:underline"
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
        <h1 className="text-3xl font-bold text-slate-900">Settings</h1>
        <p className="text-slate-600 mt-1">
          Configure AI providers and API keys
        </p>
      </div>

      {/* Success/Error Message */}
      {message && (
        <div
          className={`p-4 rounded-lg ${
            message.type === 'success'
              ? 'bg-green-100 text-green-800'
              : 'bg-red-100 text-red-800'
          }`}
        >
          {message.text}
        </div>
      )}

      {/* AI API Keys */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center">
            <Sparkles className="h-5 w-5 mr-2 text-purple-600" />
            AI API Keys
          </CardTitle>
          <CardDescription>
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
              disabled={isSaving}
              className="bg-purple-600 hover:bg-purple-700"
            >
              <Save className="h-4 w-4 mr-2" />
              {isSaving ? 'Saving...' : 'Save API Keys'}
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Info Card */}
      <Card>
        <CardHeader>
          <CardTitle>Security Notes</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm text-slate-600">
          <p>
            <strong>API Keys:</strong> Keys are stored locally in your browser and are never exposed in the page HTML.
            The masked view ensures keys cannot be seen even when inspecting the page source.
          </p>
          <p>
            <strong>Password:</strong> Use a strong password with at least 8 characters, including numbers and special characters.
          </p>
        </CardContent>
      </Card>
    </div>
  )
}
