'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { ArrowLeft, Sparkles, Shield, Database, Globe, Code, Zap, CheckCircle2, Clock } from 'lucide-react'
import Link from 'next/link'
import { AI_PROVIDERS, getProviderModels } from '@/lib/ai-models'
import { Switch } from '@/components/ui/switch'

const TARGET_TYPES = [
  { id: 'web', name: 'Web Application', icon: Globe, description: 'Websites and web apps' },
  { id: 'api', name: 'API Endpoint', icon: Code, description: 'REST, GraphQL, SOAP APIs' },
  { id: 'database', name: 'Database Server', icon: Database, description: 'Database services' },
]

const TECHNOLOGIES = [
  { id: 'PHP', category: 'Backend' },
  { id: 'Laravel', category: 'Framework' },
  { id: 'WordPress', category: 'CMS' },
  { id: 'Drupal', category: 'CMS' },
  { id: 'Joomla', category: 'CMS' },
  { id: 'React', category: 'Frontend' },
  { id: 'Vue', category: 'Frontend' },
  { id: 'Angular', category: 'Frontend' },
  { id: 'Node.js', category: 'Backend' },
  { id: 'Express', category: 'Framework' },
  { id: 'Django', category: 'Framework' },
  { id: 'Flask', category: 'Framework' },
]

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
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [currentStep, setCurrentStep] = useState(1)

  const [formData, setFormData] = useState({
    target: '',
    tags: '',
    targetType: 'web',
    technologies: [] as string[],
    database: '',
    useAI: false,
    aiProvider: '',
    aiModel: '',
  })

  const selectedProviderModels = formData.aiProvider
    ? getProviderModels(formData.aiProvider)
    : []

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setIsLoading(true)

    try {
      const response = await fetch('/api/scans', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(formData),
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

  const toggleTechnology = (tech: string) => {
    if (formData.technologies.includes(tech)) {
      setFormData({ ...formData, technologies: formData.technologies.filter(t => t !== tech) })
    } else {
      setFormData({ ...formData, technologies: [...formData.technologies, tech] })
    }
  }

  const techsByCategory = TECHNOLOGIES.reduce((acc, tech) => {
    if (!acc[tech.category]) acc[tech.category] = []
    acc[tech.category].push(tech)
    return acc
  }, {} as Record<string, typeof TECHNOLOGIES>)

  return (
    <div className="max-w-5xl mx-auto">
      <div className="mb-8">
        <Link
          href="/dashboard"
          className="inline-flex items-center text-sm text-slate-600 hover:text-slate-900 mb-4"
        >
          <ArrowLeft className="h-4 w-4 mr-1" />
          Back to Dashboard
        </Link>
        <div className="flex items-center gap-4">
          <div className="flex items-center justify-center w-12 h-12 rounded-full bg-purple-100">
            <Shield className="h-6 w-6 text-purple-600" />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-slate-900">New Security Scan</h1>
            <p className="text-slate-600 mt-1">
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
                      ? 'border-purple-600 bg-purple-600 text-white'
                      : 'border-slate-300 bg-white text-slate-400'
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
                    currentStep >= step.num ? 'text-slate-900' : 'text-slate-500'
                  }`}
                >
                  {step.label}
                </span>
              </div>
              {idx < 2 && (
                <div
                  className={`flex-1 h-0.5 mx-4 transition-colors ${
                    currentStep > step.num ? 'bg-purple-600' : 'bg-slate-200'
                  }`}
                />
              )}
            </div>
          ))}
        </div>
      </div>

      <form onSubmit={handleSubmit}>
        {error && (
          <Card className="mb-6 border-red-200 bg-red-50">
            <CardContent className="pt-6">
              <p className="text-red-800">{error}</p>
            </CardContent>
          </Card>
        )}

        {/* Step 1: Target */}
        {currentStep === 1 && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Globe className="h-5 w-5 text-purple-600" />
                Target Configuration
              </CardTitle>
              <CardDescription>
                Specify the target URL and basic information
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              {/* Target URL */}
              <div className="space-y-2">
                <Label htmlFor="target" className="text-base font-semibold">
                  Target URL *
                </Label>
                <Input
                  id="target"
                  type="url"
                  placeholder="https://example.com"
                  value={formData.target}
                  onChange={(e) => setFormData({ ...formData, target: e.target.value })}
                  required
                  disabled={isLoading}
                  className="text-lg h-12"
                />
                <p className="text-sm text-slate-600">
                  The website, API, or service to scan for vulnerabilities
                </p>
              </div>

              {/* Tags */}
              <div className="space-y-2">
                <Label htmlFor="tags" className="text-base font-semibold">
                  Tags (optional)
                </Label>
                <Input
                  id="tags"
                  type="text"
                  placeholder="production, api, critical"
                  value={formData.tags}
                  onChange={(e) => setFormData({ ...formData, tags: e.target.value })}
                  disabled={isLoading}
                />
                <p className="text-sm text-slate-600">
                  Add tags to organize and group scans (comma-separated)
                </p>
              </div>

              <div className="flex justify-end pt-4">
                <Button
                  type="button"
                  onClick={() => setCurrentStep(2)}
                  className="bg-purple-600 hover:bg-purple-700"
                  disabled={!formData.target}
                >
                  Next: Configuration
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Step 2: Configuration */}
        {currentStep === 2 && (
          <div className="space-y-6">
            {/* Target Type */}
            <Card>
              <CardHeader>
                <CardTitle>Target Type</CardTitle>
                <CardDescription>
                  Select the type of target you're scanning
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {TARGET_TYPES.map((type) => {
                    const Icon = type.icon
                    const isSelected = formData.targetType === type.id
                    return (
                      <button
                        key={type.id}
                        type="button"
                        onClick={() => setFormData({ ...formData, targetType: type.id })}
                        className={`p-4 rounded-lg border-2 transition-all text-left ${
                          isSelected
                            ? 'border-purple-600 bg-purple-50'
                            : 'border-slate-200 hover:border-slate-300'
                        }`}
                      >
                        <Icon
                          className={`h-8 w-8 mb-3 ${
                            isSelected ? 'text-purple-600' : 'text-slate-400'
                          }`}
                        />
                        <h3 className="font-semibold text-slate-900 mb-1">{type.name}</h3>
                        <p className="text-sm text-slate-600">{type.description}</p>
                      </button>
                    )
                  })}
                </div>
              </CardContent>
            </Card>

            {/* Technologies */}
            <Card>
              <CardHeader>
                <CardTitle>Technologies</CardTitle>
                <CardDescription>
                  Select technologies used by the target for specialized testing
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {Object.entries(techsByCategory).map(([category, techs]) => (
                    <div key={category}>
                      <h4 className="text-sm font-semibold text-slate-700 mb-3">{category}</h4>
                      <div className="flex flex-wrap gap-2">
                        {techs.map((tech) => {
                          const isSelected = formData.technologies.includes(tech.id)
                          return (
                            <button
                              key={tech.id}
                              type="button"
                              onClick={() => toggleTechnology(tech.id)}
                              className={`px-4 py-2 rounded-full border-2 text-sm font-medium transition-all ${
                                isSelected
                                  ? 'border-purple-600 bg-purple-600 text-white'
                                  : 'border-slate-200 text-slate-700 hover:border-slate-300'
                              }`}
                            >
                              {tech.id}
                            </button>
                          )
                        })}
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Database Type */}
            {(formData.targetType === 'database' || formData.technologies.length > 0) && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Database className="h-5 w-5 text-purple-600" />
                    Database Type
                  </CardTitle>
                  <CardDescription>
                    Specify database type for targeted SQL injection testing
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                    <button
                      type="button"
                      onClick={() => setFormData({ ...formData, database: '' })}
                      className={`p-3 rounded-lg border-2 text-sm font-medium transition-all ${
                        formData.database === ''
                          ? 'border-purple-600 bg-purple-50 text-purple-700'
                          : 'border-slate-200 text-slate-700 hover:border-slate-300'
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
                              ? 'border-purple-600 bg-purple-50 text-purple-700'
                              : 'border-slate-200 text-slate-700 hover:border-slate-300'
                          }`}
                        >
                          {db.name}
                        </button>
                      )
                    })}
                  </div>
                </CardContent>
              </Card>
            )}

            <div className="flex justify-between pt-4">
              <Button
                type="button"
                variant="outline"
                onClick={() => setCurrentStep(1)}
              >
                Back
              </Button>
              <Button
                type="button"
                onClick={() => setCurrentStep(3)}
                className="bg-purple-600 hover:bg-purple-700"
              >
                Next: AI Analysis
              </Button>
            </div>
          </div>
        )}

        {/* Step 3: AI Analysis */}
        {currentStep === 3 && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-purple-600" />
                AI-Powered Analysis
              </CardTitle>
              <CardDescription>
                Enhance vulnerability detection with artificial intelligence
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              {/* AI Toggle */}
              <div className="flex items-start justify-between p-4 bg-gradient-to-r from-purple-50 to-pink-50 rounded-lg border border-purple-200">
                <div className="space-y-1 flex-1">
                  <div className="flex items-center gap-2">
                    <Zap className="h-5 w-5 text-purple-600" />
                    <Label htmlFor="useAI" className="text-base font-semibold">
                      Enable AI Analysis
                    </Label>
                  </div>
                  <p className="text-sm text-slate-600">
                    Use AI to enhance vulnerability detection, provide intelligent recommendations,
                    and prioritize remediation efforts
                  </p>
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
                    })
                  }
                  disabled={isLoading}
                  className="ml-4"
                />
              </div>

              {/* AI Configuration */}
              {formData.useAI && (
                <div className="space-y-6 p-6 bg-white border-2 border-purple-200 rounded-lg">
                  <div className="space-y-4">
                    <Label className="text-base font-semibold">AI Provider</Label>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                      {AI_PROVIDERS.map((provider) => {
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
                                ? 'border-purple-600 bg-purple-50'
                                : 'border-slate-200 hover:border-slate-300'
                            }`}
                          >
                            <h4 className="font-semibold text-slate-900">{provider.name}</h4>
                            <p className="text-xs text-slate-600 mt-1">{provider.description}</p>
                          </button>
                        )
                      })}
                    </div>
                  </div>

                  {/* AI Model Selection */}
                  {formData.aiProvider && selectedProviderModels.length > 0 && (
                    <div className="space-y-4">
                      <Label className="text-base font-semibold">AI Model</Label>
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
                                  ? 'border-purple-600 bg-purple-50'
                                  : 'border-slate-200 hover:border-slate-300'
                              }`}
                            >
                              <div className="flex items-center justify-between">
                                <div>
                                  <h4 className="font-semibold text-slate-900">{model.name}</h4>
                                  {model.description && (
                                    <p className="text-sm text-slate-600 mt-1">
                                      {model.description}
                                    </p>
                                  )}
                                </div>
                                {model.recommended && (
                                  <span className="px-2 py-1 text-xs font-medium bg-green-100 text-green-800 rounded-full">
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
                </div>
              )}

              {/* Actions */}
              <div className="flex justify-between pt-4 border-t">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setCurrentStep(2)}
                  disabled={isLoading}
                >
                  Back
                </Button>
                <Button
                  type="submit"
                  className="bg-purple-600 hover:bg-purple-700 px-8"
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
            </CardContent>
          </Card>
        )}
      </form>
    </div>
  )
}
