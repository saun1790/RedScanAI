'use client'

import { useEffect, useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { 
  Wrench, 
  CheckCircle2, 
  XCircle, 
  Loader2,
  ExternalLink,
  Shield,
  Search,
  Database,
  Globe,
  Terminal,
  Zap,
  RefreshCw,
  ArrowUpCircle,
  AlertTriangle,
  Download,
  Brain,
  Plus
} from 'lucide-react'
import { toast } from 'sonner'

interface ToolStatus {
  name: string
  installed: boolean
  version: string | null
  github?: string
}

interface UpdateInfo {
  latest_version: string
  tag: string
  url: string
  published_at: string | null
  error?: string
  // AI-specific fields
  new_models?: string[]
  new_count?: number
  all_available?: string[]
}

interface AIProvider {
  name: string
  installed: boolean
  version: string | null
  website?: string
  latest_version?: string
  latest_models?: string[]
}

interface ToolInfo {
  description: string
  category: string
  website: string
  icon: React.ReactNode
  purpose: string
  owaspCategories: string[]
  required: boolean
  installCmd: string
}

// Tool metadata - only tools that RedScanAI actually uses
// Install commands optimized for Ubuntu/Debian and Rocky Linux/RHEL production servers
const toolMetadata: Record<string, ToolInfo> = {
  'Nmap': {
    description: 'Network exploration and security auditing tool',
    category: 'Reconnaissance',
    website: 'https://nmap.org',
    icon: <Globe className="h-5 w-5" />,
    purpose: 'Port scanning (top 1000 ports), service detection, OS fingerprinting',
    owaspCategories: ['A05:2021 - Security Misconfiguration'],
    required: true,
    installCmd: '# Ubuntu/Debian:\nsudo apt update && sudo apt install -y nmap\n\n# Rocky Linux/RHEL:\nsudo dnf install -y nmap'
  },
  'Nikto': {
    description: 'Web server vulnerability scanner',
    category: 'Vulnerability Scanning',
    website: 'https://cirt.net/Nikto2',
    icon: <Search className="h-5 w-5" />,
    purpose: 'Detect dangerous files, outdated software, server misconfigurations',
    owaspCategories: ['A05:2021 - Security Misconfiguration', 'A06:2021 - Vulnerable Components'],
    required: true,
    installCmd: '# Ubuntu/Debian:\nsudo apt update && sudo apt install -y nikto\n\n# Rocky Linux/RHEL:\nsudo dnf install -y epel-release && sudo dnf install -y nikto'
  },
  'Nuclei': {
    description: 'Fast and customizable vulnerability scanner',
    category: 'Vulnerability Scanning',
    website: 'https://nuclei.projectdiscovery.io',
    icon: <Zap className="h-5 w-5" />,
    purpose: 'Template-based scanning for CVEs, misconfigurations, exposed panels',
    owaspCategories: ['A03:2021 - Injection', 'A05:2021 - Security Misconfiguration', 'A06:2021 - Vulnerable Components'],
    required: true,
    installCmd: '# Download binary (recommended for production):\nwget -qO /tmp/nuclei.zip https://github.com/projectdiscovery/nuclei/releases/latest/download/nuclei_$(uname -s)_$(uname -m).zip\nsudo unzip -o /tmp/nuclei.zip -d /usr/local/bin/ && sudo chmod +x /usr/local/bin/nuclei\nnuclei -update-templates'
  },
  'SQLMap': {
    description: 'Automatic SQL injection and database takeover tool',
    category: 'Injection Testing',
    website: 'https://sqlmap.org',
    icon: <Database className="h-5 w-5" />,
    purpose: 'Detect and exploit SQL injection vulnerabilities',
    owaspCategories: ['A03:2021 - Injection'],
    required: true,
    installCmd: '# Ubuntu/Debian:\nsudo apt update && sudo apt install -y sqlmap\n\n# Rocky Linux/RHEL (from source):\nsudo dnf install -y python3 git\ngit clone --depth 1 https://github.com/sqlmapproject/sqlmap.git /opt/sqlmap\nsudo ln -sf /opt/sqlmap/sqlmap.py /usr/local/bin/sqlmap'
  },
  'Subfinder': {
    description: 'Subdomain discovery tool',
    category: 'Reconnaissance',
    website: 'https://github.com/projectdiscovery/subfinder',
    icon: <Globe className="h-5 w-5" />,
    purpose: 'Passive subdomain enumeration using multiple sources',
    owaspCategories: ['A05:2021 - Security Misconfiguration'],
    required: true,
    installCmd: '# Download binary (recommended for production):\nwget -qO /tmp/subfinder.zip https://github.com/projectdiscovery/subfinder/releases/latest/download/subfinder_$(uname -s)_$(uname -m).zip\nsudo unzip -o /tmp/subfinder.zip -d /usr/local/bin/ && sudo chmod +x /usr/local/bin/subfinder'
  },
  'Gobuster': {
    description: 'Directory and file brute-forcing tool',
    category: 'Directory Enumeration',
    website: 'https://github.com/OJ/gobuster',
    icon: <Terminal className="h-5 w-5" />,
    purpose: 'Discover hidden directories, files, and virtual hosts',
    owaspCategories: ['A01:2021 - Broken Access Control', 'A05:2021 - Security Misconfiguration'],
    required: true,
    installCmd: '# Ubuntu/Debian:\nsudo apt update && sudo apt install -y gobuster\n\n# Rocky Linux/RHEL (from releases):\nwget -qO /tmp/gobuster.gz https://github.com/OJ/gobuster/releases/latest/download/gobuster-linux-amd64.tar.gz\ntar -xzf /tmp/gobuster.gz -C /tmp && sudo mv /tmp/gobuster /usr/local/bin/ && sudo chmod +x /usr/local/bin/gobuster'
  },
  'Httpx': {
    description: 'Fast HTTP toolkit',
    category: 'Reconnaissance',
    website: 'https://github.com/projectdiscovery/httpx',
    icon: <Globe className="h-5 w-5" />,
    purpose: 'HTTP probing, technology detection, and content discovery',
    owaspCategories: ['A05:2021 - Security Misconfiguration'],
    required: true,
    installCmd: '# Download binary (recommended for production):\nwget -qO /tmp/httpx.zip https://github.com/projectdiscovery/httpx/releases/latest/download/httpx_$(uname -s)_$(uname -m).zip\nsudo unzip -o /tmp/httpx.zip -d /usr/local/bin/ && sudo chmod +x /usr/local/bin/httpx'
  },
  'Dalfox': {
    description: 'Fast XSS parameter analysis and scanner',
    category: 'Injection Testing',
    website: 'https://github.com/hahwul/dalfox',
    icon: <Zap className="h-5 w-5" />,
    purpose: 'Advanced XSS detection with DOM analysis and WAF bypass',
    owaspCategories: ['A03:2021 - Injection', 'A07:2021 - XSS'],
    required: false,
    installCmd: '# Go install (recommended):\ngo install github.com/hahwul/dalfox/v2@latest\n\n# Or binary download:\nwget -qO /tmp/dalfox.tar.gz https://github.com/hahwul/dalfox/releases/latest/download/dalfox_linux_amd64.tar.gz\ntar -xzf /tmp/dalfox.tar.gz -C /tmp && sudo mv /tmp/dalfox /usr/local/bin/'
  },
  'Ghauri': {
    description: 'Advanced SQL injection detection and exploitation tool',
    category: 'Injection Testing',
    website: 'https://github.com/r0oth3x49/ghauri',
    icon: <Database className="h-5 w-5" />,
    purpose: 'Alternative to SQLMap with advanced detection techniques',
    owaspCategories: ['A03:2021 - Injection'],
    required: false,
    installCmd: '# Python pip install:\npip3 install ghauri\n\n# Or from source:\ngit clone https://github.com/r0oth3x49/ghauri.git\ncd ghauri && pip3 install -r requirements.txt && python3 setup.py install'
  },
  'Arjun': {
    description: 'HTTP parameter discovery suite',
    category: 'Reconnaissance',
    website: 'https://github.com/s0md3v/Arjun',
    icon: <Search className="h-5 w-5" />,
    purpose: 'Find hidden GET/POST parameters for injection points',
    owaspCategories: ['A03:2021 - Injection', 'A01:2021 - Broken Access Control'],
    required: false,
    installCmd: '# Python pip install:\npip3 install arjun'
  },
  'Dirsearch': {
    description: 'Advanced web path brute-forcer',
    category: 'Directory Enumeration',
    website: 'https://github.com/maurosoria/dirsearch',
    icon: <Terminal className="h-5 w-5" />,
    purpose: 'Discover hidden directories and files with smart fuzzing',
    owaspCategories: ['A01:2021 - Broken Access Control', 'A05:2021 - Security Misconfiguration'],
    required: false,
    installCmd: '# Python pip install:\npip3 install dirsearch\n\n# Or from source:\ngit clone https://github.com/maurosoria/dirsearch.git\ncd dirsearch && pip3 install -r requirements.txt'
  },
  'Katana': {
    description: 'Next-generation crawling and spidering framework',
    category: 'Reconnaissance',
    website: 'https://github.com/projectdiscovery/katana',
    icon: <Globe className="h-5 w-5" />,
    purpose: 'Deep web crawling with JavaScript rendering support',
    owaspCategories: ['A05:2021 - Security Misconfiguration'],
    required: false,
    installCmd: '# Go install:\ngo install github.com/projectdiscovery/katana/cmd/katana@latest\n\n# Or binary download:\nwget -qO /tmp/katana.zip https://github.com/projectdiscovery/katana/releases/latest/download/katana_linux_amd64.zip\nsudo unzip -o /tmp/katana.zip -d /usr/local/bin/'
  },
  'Naabu': {
    description: 'Fast port scanner written in Go',
    category: 'Reconnaissance',
    website: 'https://github.com/projectdiscovery/naabu',
    icon: <Globe className="h-5 w-5" />,
    purpose: 'Quick port discovery for large-scale scanning',
    owaspCategories: ['A05:2021 - Security Misconfiguration'],
    required: false,
    installCmd: '# Go install:\ngo install github.com/projectdiscovery/naabu/v2/cmd/naabu@latest\n\n# Or binary download:\nwget -qO /tmp/naabu.zip https://github.com/projectdiscovery/naabu/releases/latest/download/naabu_linux_amd64.zip\nsudo unzip -o /tmp/naabu.zip -d /usr/local/bin/'
  },
  'Wafw00f': {
    description: 'Web Application Firewall detection tool',
    category: 'Reconnaissance',
    website: 'https://github.com/EnableSecurity/wafw00f',
    icon: <Shield className="h-5 w-5" />,
    purpose: 'Identify and fingerprint Web Application Firewalls (WAF)',
    owaspCategories: ['A05:2021 - Security Misconfiguration'],
    required: false,
    installCmd: '# Python pip install:\npip3 install wafw00f'
  },
  'Commix': {
    description: 'Command injection exploitation tool',
    category: 'Injection Testing',
    website: 'https://github.com/commixproject/commix',
    icon: <Terminal className="h-5 w-5" />,
    purpose: 'Detect and exploit command injection vulnerabilities',
    owaspCategories: ['A03:2021 - Injection'],
    required: false,
    installCmd: '# Python pip install:\npip3 install commix\n\n# Or from source:\ngit clone https://github.com/commixproject/commix.git\ncd commix && sudo python3 setup.py install'
  },
}

const categoryColors: Record<string, string> = {
  'Reconnaissance': 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300',
  'Vulnerability Scanning': 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300',
  'Injection Testing': 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-300',
  'Cryptography': 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-300',
  'CMS Specific': 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300',
  'Directory Enumeration': 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300',
}

// Compare semantic versions
function compareVersions(current: string, latest: string): 'outdated' | 'current' | 'unknown' {
  if (!current || !latest) return 'unknown'
  
  // Clean versions
  const cleanCurrent = current.replace(/[^0-9.]/g, '')
  const cleanLatest = latest.replace(/[^0-9.]/g, '')
  
  const currentParts = cleanCurrent.split('.').map(Number)
  const latestParts = cleanLatest.split('.').map(Number)
  
  for (let i = 0; i < Math.max(currentParts.length, latestParts.length); i++) {
    const c = currentParts[i] || 0
    const l = latestParts[i] || 0
    if (l > c) return 'outdated'
    if (c > l) return 'current'
  }
  
  return 'current'
}

// Extract the first real command from installCmd (skip comments starting with #)
function getFirstCommand(installCmd: string): string {
  const lines = installCmd.split('\n')
  for (const line of lines) {
    const trimmed = line.trim()
    // Skip empty lines and comments
    if (trimmed && !trimmed.startsWith('#')) {
      return trimmed
    }
  }
  return installCmd.split('\n')[0] // fallback
}

export default function ToolsPage() {
  const [toolStatuses, setToolStatuses] = useState<ToolStatus[]>([])
  const [updates, setUpdates] = useState<Record<string, UpdateInfo>>({})
  const [aiProviders, setAiProviders] = useState<AIProvider[]>([])
  const [loading, setLoading] = useState(true)
  const [loadingAI, setLoadingAI] = useState(true)
  const [checkingUpdates, setCheckingUpdates] = useState(false)

  useEffect(() => {
    fetchToolVersions()
    fetchAIProviders()
  }, [])

  const fetchAIProviders = async () => {
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || ''}/ai/versions`)
      if (response.ok) {
        const data = await response.json()
        setAiProviders(data.tools || [])
      }
    } catch (error) {
      console.error('Failed to fetch AI versions:', error)
    } finally {
      setLoadingAI(false)
    }
  }

  const fetchToolVersions = async () => {
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || ''}/tools/versions`)
      if (response.ok) {
        const data = await response.json()
        setToolStatuses(data.tools || [])
      }
    } catch (error) {
      console.error('Failed to fetch tool versions:', error)
    } finally {
      setLoading(false)
    }
  }

  const checkForUpdates = async () => {
    setCheckingUpdates(true)
    try {
      // Check tool updates
      const toolsResponse = await fetch(`${process.env.NEXT_PUBLIC_API_URL || ''}/tools/check-updates`)
      // Check AI updates
      const aiResponse = await fetch(`${process.env.NEXT_PUBLIC_API_URL || ''}/ai/check-updates`)
      
      let allUpdates: Record<string, UpdateInfo> = {}
      let updatesAvailable = 0
      
      if (toolsResponse.ok) {
        const toolsData = await toolsResponse.json()
        allUpdates = { ...allUpdates, ...toolsData.updates }
        
        // Count tool updates
        for (const tool of toolStatuses) {
          if (tool.installed && tool.version && toolsData.updates[tool.name]) {
            const status = compareVersions(tool.version, toolsData.updates[tool.name].latest_version)
            if (status === 'outdated') updatesAvailable++
          }
        }
      }
      
      if (aiResponse.ok) {
        const aiData = await aiResponse.json()
        allUpdates = { ...allUpdates, ...aiData.updates }
        
        // Count AI updates (new models not in our DB)
        for (const ai of aiProviders) {
          if (ai.installed && aiData.updates[ai.name]) {
            const newCount = aiData.updates[ai.name].new_count || 0
            if (newCount > 0) {
              updatesAvailable++
            }
          }
        }
      }
      
      setUpdates(allUpdates)
      
      if (updatesAvailable > 0) {
        toast.warning(`${updatesAvailable} update${updatesAvailable > 1 ? 's' : ''} available`)
      } else {
        toast.success('All tools are up to date!')
      }
    } catch (error) {
      console.error('Failed to check for updates:', error)
      toast.error('Failed to check for updates')
    } finally {
      setCheckingUpdates(false)
    }
  }

  const installedTools = toolStatuses.filter(t => t.installed)
  const installedAI = aiProviders.filter(t => t.installed)

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 dark:text-white flex items-center">
            <Wrench className="h-8 w-8 mr-3 text-purple-600 dark:text-green-500" />
            Security Tools
          </h1>
          <p className="text-slate-600 dark:text-slate-400 mt-2">
            Security tools used by RedScanAI for vulnerability scanning.
          </p>
        </div>
        <Button
          onClick={checkForUpdates}
          disabled={checkingUpdates || loading}
          variant="outline"
          className="dark:border-slate-600 dark:text-slate-300 dark:hover:bg-slate-700"
        >
          {checkingUpdates ? (
            <Loader2 className="h-4 w-4 mr-2 animate-spin" />
          ) : (
            <RefreshCw className="h-4 w-4 mr-2" />
          )}
          Check for Updates
        </Button>
      </div>

      {/* Summary Card */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardContent className="pt-6">
          <div className="grid grid-cols-4 gap-4">
            <div className="text-center">
              <p className="text-3xl font-bold text-purple-600">
                {loadingAI ? <Loader2 className="h-8 w-8 animate-spin mx-auto" /> : aiProviders.filter(p => p.installed).length}
              </p>
              <p className="text-sm text-slate-600 dark:text-slate-400">AI Providers</p>
            </div>
            <div className="text-center">
              <p className="text-3xl font-bold text-green-600">
                {loading ? <Loader2 className="h-8 w-8 animate-spin mx-auto" /> : installedTools.length}
              </p>
              <p className="text-sm text-slate-600 dark:text-slate-400">External Tools</p>
            </div>
            <div className="text-center">
              <p className="text-3xl font-bold text-blue-600">8</p>
              <p className="text-sm text-slate-600 dark:text-slate-400">Built-in Scanners</p>
            </div>
            <div className="text-center">
              <p className="text-3xl font-bold text-orange-600">
                {Object.keys(updates).length > 0 ? 
                  toolStatuses.filter(t => t.installed && t.version && updates[t.name] && 
                    compareVersions(t.version, updates[t.name].latest_version) === 'outdated'
                  ).length : '-'
                }
              </p>
              <p className="text-sm text-slate-600 dark:text-slate-400">Updates Available</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* AI Models */}
      <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-purple-500">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Brain className="h-5 w-5 mr-2 text-purple-500" />
            AI Models
            <Badge className="ml-2 bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-300">
              {loadingAI ? '...' : `${installedAI.length}/${aiProviders.length} Configured`}
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent>
          {loadingAI ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-8 w-8 animate-spin text-slate-400" />
            </div>
          ) : (
            <div className="space-y-4">
              {aiProviders.map((ai) => {
                const updateInfo = updates[ai.name]
                // Check if there are new models not in our DB
                const hasUpdate = ai.installed && updateInfo && (
                  (updateInfo.new_models && updateInfo.new_models.length > 0) ||
                  (updateInfo.new_count && updateInfo.new_count > 0)
                )
                
                return (
                  <div 
                    key={ai.name} 
                    className={`flex items-start p-4 rounded-lg border ${
                      ai.installed 
                        ? hasUpdate
                          ? 'bg-orange-50 dark:bg-orange-900/20 border-orange-300 dark:border-orange-700'
                          : 'bg-slate-50 dark:bg-slate-900 border-slate-200 dark:border-slate-700'
                        : 'bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800'
                    }`}
                  >
                    <div className={`flex-shrink-0 w-10 h-10 rounded-lg flex items-center justify-center ${
                      ai.installed 
                        ? hasUpdate
                          ? 'bg-orange-100 dark:bg-orange-900/30 text-orange-600 dark:text-orange-400'
                          : 'bg-purple-100 dark:bg-purple-900/30 text-purple-600 dark:text-purple-400'
                        : 'bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400'
                    }`}>
                      <Brain className="h-5 w-5" />
                    </div>
                    <div className="ml-4 flex-1">
                      <div className="flex items-center justify-between flex-wrap gap-2">
                        <div className="flex items-center flex-wrap gap-2">
                          <h3 className="font-semibold text-slate-900 dark:text-white">{ai.name}</h3>
                          {ai.website && (
                            <a 
                              href={ai.website} 
                              target="_blank" 
                              rel="noopener noreferrer"
                              className="text-slate-400 hover:text-purple-600 dark:hover:text-purple-400"
                            >
                              <ExternalLink className="h-4 w-4" />
                            </a>
                          )}
                          <Badge className="bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-300">
                            AI Provider
                          </Badge>
                        </div>
                        <div className="flex items-center gap-2">
                          {ai.installed ? (
                            <>
                              <span className={`text-sm font-mono px-2 py-0.5 rounded ${
                                hasUpdate
                                  ? 'bg-orange-100 dark:bg-orange-900/30 text-orange-700 dark:text-orange-400'
                                  : 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400'
                              }`}>
                                {ai.version}
                              </span>
                              {hasUpdate && updateInfo && (
                                <a
                                  href={updateInfo.url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="flex items-center text-xs bg-orange-500 hover:bg-orange-600 text-white px-2 py-1 rounded"
                                >
                                  <ArrowUpCircle className="h-3 w-3 mr-1" />
                                  → {updateInfo.latest_version}
                                </a>
                              )}
                            </>
                          ) : (
                            <span className="text-sm font-mono bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400 px-2 py-0.5 rounded flex items-center">
                              <XCircle className="h-3 w-3 mr-1" /> Not Configured
                            </span>
                          )}
                        </div>
                      </div>
                      
                      {ai.installed && ai.latest_models && ai.latest_models.length > 0 && (
                        <div className="mt-2">
                          <p className="text-xs text-slate-500 dark:text-slate-500 mb-1">Available models:</p>
                          <div className="flex flex-wrap gap-1">
                            {ai.latest_models.slice(0, 5).map((model) => (
                              <Badge 
                                key={model} 
                                variant="outline" 
                                className={`text-xs border-slate-300 dark:border-slate-600 ${
                                  model === ai.version 
                                    ? 'bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-400 border-purple-400' 
                                    : 'text-slate-600 dark:text-slate-400'
                                }`}
                              >
                                {model}
                              </Badge>
                            ))}
                          </div>
                        </div>
                      )}
                      
                      {!ai.installed && (
                        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                          Set <code className="bg-slate-200 dark:bg-slate-700 px-1 rounded text-xs">
                            {ai.name === 'OpenAI' ? 'OPENAI_API_KEY' : 
                             ai.name === 'Anthropic' ? 'ANTHROPIC_API_KEY' : 'GEMINI_API_KEY'}
                          </code> to enable
                        </p>
                      )}
                      
                      {hasUpdate && updateInfo && (
                        <div className="mt-2 p-3 bg-orange-100 dark:bg-orange-900/30 rounded border border-orange-200 dark:border-orange-800">
                          <p className="text-sm font-medium text-orange-700 dark:text-orange-300 flex items-center mb-2">
                            <AlertTriangle className="h-4 w-4 mr-1" />
                            {updateInfo.new_count || 1} new model{(updateInfo.new_count || 1) > 1 ? 's' : ''} available
                          </p>
                          
                          {/* Show up to 5 new models */}
                          {updateInfo.new_models && updateInfo.new_models.length > 0 && (
                            <div className="flex flex-wrap gap-1 mb-2">
                              {updateInfo.new_models.slice(0, 5).map((model: string) => (
                                <Badge 
                                  key={model} 
                                  className="text-xs bg-orange-200 dark:bg-orange-800 text-orange-800 dark:text-orange-200 border-orange-300"
                                >
                                  {model}
                                </Badge>
                              ))}
                              {(updateInfo.new_count ?? 0) > 5 && (
                                <Badge 
                                  variant="outline"
                                  className="text-xs border-orange-400 text-orange-600 dark:text-orange-400"
                                >
                                  +{(updateInfo.new_count ?? 0) - 5} more
                                </Badge>
                              )}
                            </div>
                          )}
                          
                          <div className="flex flex-wrap gap-2">
                            <a 
                              href="/dashboard/ai-status"
                              className="inline-flex items-center text-xs bg-purple-600 hover:bg-purple-700 text-white px-3 py-1.5 rounded"
                            >
                              <Plus className="h-3 w-3 mr-1" />
                              Add in AI Settings
                            </a>
                            {updateInfo.url && (updateInfo.new_count ?? 0) > 5 && (
                              <a 
                                href={updateInfo.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex items-center text-xs bg-slate-600 hover:bg-slate-700 text-white px-3 py-1.5 rounded"
                              >
                                <ExternalLink className="h-3 w-3 mr-1" />
                                View all at {ai.name}
                              </a>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </CardContent>
      </Card>

      {/* External Tools */}
      <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-green-500">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <CheckCircle2 className="h-5 w-5 mr-2 text-green-500" />
            External Tools
            <Badge className="ml-2 bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300">
              {loading ? '...' : `${installedTools.length}/${toolStatuses.length} Installed`}
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-8 w-8 animate-spin text-slate-400" />
            </div>
          ) : toolStatuses.length === 0 ? (
            <p className="text-slate-500 dark:text-slate-400 text-center py-4">
              No tools detected. Make sure the backend is running.
            </p>
          ) : (
            <div className="space-y-4">
              {toolStatuses.map((tool) => {
                const meta = toolMetadata[tool.name]
                if (!meta) return null
                
                const updateInfo = updates[tool.name]
                const versionStatus = tool.installed && tool.version && updateInfo?.latest_version
                  ? compareVersions(tool.version, updateInfo.latest_version)
                  : 'unknown'
                
                return (
                  <div 
                    key={tool.name} 
                    className={`flex items-start p-4 rounded-lg border ${
                      tool.installed 
                        ? versionStatus === 'outdated'
                          ? 'bg-orange-50 dark:bg-orange-900/20 border-orange-300 dark:border-orange-700'
                          : 'bg-slate-50 dark:bg-slate-900 border-slate-200 dark:border-slate-700'
                        : 'bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800'
                    }`}
                  >
                    <div className={`flex-shrink-0 w-10 h-10 rounded-lg flex items-center justify-center ${
                      tool.installed 
                        ? versionStatus === 'outdated'
                          ? 'bg-orange-100 dark:bg-orange-900/30 text-orange-600 dark:text-orange-400'
                          : 'bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400'
                        : 'bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400'
                    }`}>
                      {meta.icon}
                    </div>
                    <div className="ml-4 flex-1">
                      <div className="flex items-center justify-between flex-wrap gap-2">
                        <div className="flex items-center flex-wrap gap-2">
                          <h3 className="font-semibold text-slate-900 dark:text-white">{tool.name}</h3>
                          <a 
                            href={meta.website} 
                            target="_blank" 
                            rel="noopener noreferrer"
                            className="text-slate-400 hover:text-green-600 dark:hover:text-green-400"
                          >
                            <ExternalLink className="h-4 w-4" />
                          </a>
                          <Badge className={categoryColors[meta.category] || 'bg-slate-100'}>
                            {meta.category}
                          </Badge>
                          {!meta.required && (
                            <Badge variant="outline" className="text-xs">Optional</Badge>
                          )}
                        </div>
                        <div className="flex items-center gap-2">
                          {tool.installed ? (
                            <>
                              <span className={`text-sm font-mono px-2 py-0.5 rounded ${
                                versionStatus === 'outdated'
                                  ? 'bg-orange-100 dark:bg-orange-900/30 text-orange-700 dark:text-orange-400'
                                  : 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400'
                              }`}>
                                v{tool.version || 'installed'}
                              </span>
                              {versionStatus === 'outdated' && updateInfo && (
                                <a
                                  href={updateInfo.url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="flex items-center text-xs bg-orange-500 hover:bg-orange-600 text-white px-2 py-1 rounded"
                                >
                                  <ArrowUpCircle className="h-3 w-3 mr-1" />
                                  → v{updateInfo.latest_version}
                                </a>
                              )}
                            </>
                          ) : (
                            <span className="text-sm font-mono bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400 px-2 py-0.5 rounded flex items-center">
                              <XCircle className="h-3 w-3 mr-1" /> Not Installed
                            </span>
                          )}
                        </div>
                      </div>
                      <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
                        {meta.description}
                      </p>
                      <p className="text-xs text-slate-500 dark:text-slate-500 mt-2">
                        <strong>Purpose:</strong> {meta.purpose}
                      </p>
                      
                      {/* Show install command if not installed */}
                      {!tool.installed && (
                        <div 
                          className="mt-3 p-2 bg-slate-800 dark:bg-slate-950 rounded text-xs font-mono text-green-400 cursor-pointer"
                          onClick={() => {
                            navigator.clipboard.writeText(getFirstCommand(meta.installCmd))
                            toast.success('Command copied to clipboard!')
                          }}
                          title="Click to copy"
                        >
                          <div className="flex items-center justify-between">
                            <span>$ {getFirstCommand(meta.installCmd)}</span>
                            <Download className="h-3 w-3 text-slate-400" />
                          </div>
                        </div>
                      )}
                      
                      {/* Show update info if outdated */}
                      {versionStatus === 'outdated' && updateInfo && (
                        <div className="mt-3 p-2 bg-orange-100 dark:bg-orange-900/30 rounded">
                          <p className="text-xs text-orange-700 dark:text-orange-300 flex items-center">
                            <AlertTriangle className="h-3 w-3 mr-1" />
                            Update available! Current: v{tool.version} → Latest: v{updateInfo.latest_version}
                          </p>
                          <div 
                            className="mt-2 p-2 bg-slate-800 dark:bg-slate-950 rounded text-xs font-mono text-green-400 cursor-pointer"
                            onClick={() => {
                              navigator.clipboard.writeText(getFirstCommand(meta.installCmd))
                              toast.success('Command copied to clipboard!')
                            }}
                            title="Click to copy update command"
                          >
                            <span>$ {getFirstCommand(meta.installCmd)}</span>
                          </div>
                        </div>
                      )}
                      
                      <div className="flex flex-wrap gap-1 mt-2">
                        {meta.owaspCategories.map((owasp) => (
                          <Badge 
                            key={owasp} 
                            variant="outline" 
                            className="text-xs border-slate-300 dark:border-slate-600 text-slate-600 dark:text-slate-400"
                          >
                            {owasp}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Built-in Python Scanners */}
      <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-blue-500">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Zap className="h-5 w-5 mr-2 text-blue-500" />
            Built-in Python Scanners
            <Badge className="ml-2 bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300">
              Always Available
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-slate-600 dark:text-slate-400 mb-4">
            Custom Python scanners that don&apos;t require external tools:
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {[
              { name: 'ssl_certificate_scanner.py', desc: 'SSL/TLS certificate validation' },
              { name: 'wordpress_scanner.py', desc: 'WordPress vulnerability detection' },
              { name: 'advanced_tech_detector.py', desc: 'Technology fingerprinting' },
              { name: 'waf_evasion.py', desc: 'WAF detection & evasion' },
              { name: 'laravel_scanner.py', desc: 'Laravel framework vulnerabilities' },
              { name: 'nodejs_scanner.py', desc: 'Node.js specific vulnerabilities' },
              { name: 'smart_crawler.py', desc: 'Intelligent web crawler' },
              { name: 'generic_web_scanner.py', desc: 'General web vulnerabilities' },
            ].map((scanner) => (
              <div 
                key={scanner.name} 
                className="flex items-center p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg border border-blue-200 dark:border-blue-800"
              >
                <div className="flex-shrink-0 w-8 h-8 bg-blue-100 dark:bg-blue-900/30 rounded-lg flex items-center justify-center text-blue-600 dark:text-blue-400">
                  <Terminal className="h-4 w-4" />
                </div>
                <div className="ml-3 flex-1">
                  <h3 className="font-medium text-slate-900 dark:text-white text-sm">{scanner.name}</h3>
                  <p className="text-xs text-slate-600 dark:text-slate-400">{scanner.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* OWASP Reference */}
      <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-purple-500 dark:border-l-green-500">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Shield className="h-5 w-5 mr-2 text-purple-600 dark:text-green-500" />
            OWASP Top 10 Coverage
          </CardTitle>
        </CardHeader>
        <CardContent className="text-slate-600 dark:text-slate-300">
          <p className="mb-4">
            RedScanAI tools are selected to provide comprehensive coverage of the OWASP Top 10 Web Application Security Risks:
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm">
            {[
              'A01:2021 - Broken Access Control',
              'A02:2021 - Cryptographic Failures',
              'A03:2021 - Injection',
              'A04:2021 - Insecure Design',
              'A05:2021 - Security Misconfiguration',
              'A06:2021 - Vulnerable and Outdated Components',
              'A07:2021 - Identification and Authentication Failures',
              'A08:2021 - Software and Data Integrity Failures',
              'A09:2021 - Security Logging and Monitoring Failures',
              'A10:2021 - Server-Side Request Forgery (SSRF)',
            ].map((item, index) => (
              <div key={item} className="flex items-center p-2 bg-slate-50 dark:bg-slate-900 rounded">
                <div className="w-6 h-6 bg-purple-600 dark:bg-green-600 rounded text-white text-xs flex items-center justify-center font-bold mr-2">
                  {index + 1}
                </div>
                <span>{item.split(' - ')[1]}</span>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
