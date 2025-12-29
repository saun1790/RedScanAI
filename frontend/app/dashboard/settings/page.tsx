'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Save, Key, Sparkles } from 'lucide-react'

interface Settings {
  openaiApiKey: string
  anthropicApiKey: string
  googleApiKey: string
}

export default function SettingsPage() {
  const [settings, setSettings] = useState<Settings>({
    openaiApiKey: '',
    anthropicApiKey: '',
    googleApiKey: '',
  })
  const [isSaving, setIsSaving] = useState(false)
  const [message, setMessage] = useState<{ type: 'success' | 'error', text: string } | null>(null)

  useEffect(() => {
    // Load settings from localStorage
    const saved = localStorage.getItem('ai_settings')
    if (saved) {
      setSettings(JSON.parse(saved))
    }
  }, [])

  const handleSave = () => {
    setIsSaving(true)
    try {
      // Save to localStorage (in production, this would be saved to backend)
      localStorage.setItem('ai_settings', JSON.stringify(settings))
      setMessage({ type: 'success', text: 'Settings saved successfully!' })
      setTimeout(() => setMessage(null), 3000)
    } catch (error) {
      setMessage({ type: 'error', text: 'Failed to save settings' })
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Settings</h1>
        <p className="text-slate-600 mt-1">
          Configure your AI providers and API keys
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
            Configure API keys for AI-powered vulnerability analysis
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* OpenAI */}
          <div className="space-y-2">
            <Label htmlFor="openai">OpenAI API Key</Label>
            <div className="flex items-center gap-2">
              <Key className="h-4 w-4 text-slate-400" />
              <Input
                id="openai"
                type="password"
                placeholder="sk-..."
                value={settings.openaiApiKey}
                onChange={(e) =>
                  setSettings({ ...settings, openaiApiKey: e.target.value })
                }
              />
            </div>
            <p className="text-xs text-slate-500">
              Get your API key from{' '}
              <a
                href="https://platform.openai.com/api-keys"
                target="_blank"
                rel="noopener noreferrer"
                className="text-purple-600 hover:underline"
              >
                OpenAI Platform
              </a>
            </p>
          </div>

          {/* Anthropic */}
          <div className="space-y-2">
            <Label htmlFor="anthropic">Anthropic API Key</Label>
            <div className="flex items-center gap-2">
              <Key className="h-4 w-4 text-slate-400" />
              <Input
                id="anthropic"
                type="password"
                placeholder="sk-ant-..."
                value={settings.anthropicApiKey}
                onChange={(e) =>
                  setSettings({ ...settings, anthropicApiKey: e.target.value })
                }
              />
            </div>
            <p className="text-xs text-slate-500">
              Get your API key from{' '}
              <a
                href="https://console.anthropic.com/"
                target="_blank"
                rel="noopener noreferrer"
                className="text-purple-600 hover:underline"
              >
                Anthropic Console
              </a>
            </p>
          </div>

          {/* Google/Gemini */}
          <div className="space-y-2">
            <Label htmlFor="google">Google AI API Key (Gemini)</Label>
            <div className="flex items-center gap-2">
              <Key className="h-4 w-4 text-slate-400" />
              <Input
                id="google"
                type="password"
                placeholder="AIza..."
                value={settings.googleApiKey}
                onChange={(e) =>
                  setSettings({ ...settings, googleApiKey: e.target.value })
                }
              />
            </div>
            <p className="text-xs text-slate-500">
              Get your API key from{' '}
              <a
                href="https://makersuite.google.com/app/apikey"
                target="_blank"
                rel="noopener noreferrer"
                className="text-purple-600 hover:underline"
              >
                Google AI Studio
              </a>
            </p>
          </div>

          {/* Save Button */}
          <div className="pt-4">
            <Button
              onClick={handleSave}
              disabled={isSaving}
              className="bg-purple-600 hover:bg-purple-700"
            >
              <Save className="h-4 w-4 mr-2" />
              {isSaving ? 'Saving...' : 'Save Settings'}
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Info Card */}
      <Card>
        <CardHeader>
          <CardTitle>About AI Analysis</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm text-slate-600">
          <p>
            AI-powered analysis provides intelligent vulnerability assessment and recommendations.
          </p>
          <p>
            <strong>Note:</strong> API keys are stored locally in your browser. For production use,
            configure these in your environment variables on the server.
          </p>
        </CardContent>
      </Card>
    </div>
  )
}
