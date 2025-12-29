'use client'

import { useEffect, useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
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
  Zap
} from 'lucide-react'

interface ToolStatus {
  name: string
  installed: boolean
  version: string | null
}

interface ToolInfo {
  description: string
  category: string
  website: string
  icon: React.ReactNode
  purpose: string
  owaspCategories: string[]
  required: boolean
}

// Tool metadata - only tools that OPT actually uses
const toolMetadata: Record<string, ToolInfo> = {
  'Nmap': {
    description: 'Network exploration and security auditing tool',
    category: 'Reconnaissance',
    website: 'https://nmap.org',
    icon: <Globe className="h-5 w-5" />,
    purpose: 'Port scanning (top 1000 ports), service detection, OS fingerprinting',
    owaspCategories: ['A05:2021 - Security Misconfiguration'],
    required: true
  },
  'Nikto': {
    description: 'Web server vulnerability scanner',
    category: 'Vulnerability Scanning',
    website: 'https://cirt.net/Nikto2',
    icon: <Search className="h-5 w-5" />,
    purpose: 'Detect dangerous files, outdated software, server misconfigurations',
    owaspCategories: ['A05:2021 - Security Misconfiguration', 'A06:2021 - Vulnerable Components'],
    required: true
  },
  'Nuclei': {
    description: 'Fast and customizable vulnerability scanner',
    category: 'Vulnerability Scanning',
    website: 'https://nuclei.projectdiscovery.io',
    icon: <Zap className="h-5 w-5" />,
    purpose: 'Template-based scanning for CVEs, misconfigurations, exposed panels',
    owaspCategories: ['A03:2021 - Injection', 'A05:2021 - Security Misconfiguration', 'A06:2021 - Vulnerable Components'],
    required: true
  },
  'SQLMap': {
    description: 'Automatic SQL injection and database takeover tool',
    category: 'Injection Testing',
    website: 'https://sqlmap.org',
    icon: <Database className="h-5 w-5" />,
    purpose: 'Detect and exploit SQL injection vulnerabilities',
    owaspCategories: ['A03:2021 - Injection'],
    required: true
  },
  'Subfinder': {
    description: 'Subdomain discovery tool',
    category: 'Reconnaissance',
    website: 'https://github.com/projectdiscovery/subfinder',
    icon: <Globe className="h-5 w-5" />,
    purpose: 'Passive subdomain enumeration using multiple sources',
    owaspCategories: ['A05:2021 - Security Misconfiguration'],
    required: true
  },
  'Gobuster': {
    description: 'Directory and file brute-forcing tool',
    category: 'Directory Enumeration',
    website: 'https://github.com/OJ/gobuster',
    icon: <Terminal className="h-5 w-5" />,
    purpose: 'Discover hidden directories, files, and virtual hosts',
    owaspCategories: ['A01:2021 - Broken Access Control', 'A05:2021 - Security Misconfiguration'],
    required: true
  },
  'Httpx': {
    description: 'Fast HTTP toolkit',
    category: 'Reconnaissance',
    website: 'https://github.com/projectdiscovery/httpx',
    icon: <Globe className="h-5 w-5" />,
    purpose: 'HTTP probing, technology detection, and content discovery',
    owaspCategories: ['A05:2021 - Security Misconfiguration'],
    required: true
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

export default function ToolsPage() {
  const [toolStatuses, setToolStatuses] = useState<ToolStatus[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchToolVersions = async () => {
      try {
        const response = await fetch('http://localhost:8000/tools/versions')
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

    fetchToolVersions()
  }, [])

  // Separate installed and not installed tools
  const installedTools = toolStatuses.filter(t => t.installed)
  const notInstalledTools = toolStatuses.filter(t => !t.installed)

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-slate-900 dark:text-white flex items-center">
          <Wrench className="h-8 w-8 mr-3 text-purple-600 dark:text-green-500" />
          Security Tools
        </h1>
        <p className="text-slate-600 dark:text-slate-400 mt-2">
          Security tools used by OpenPenTest for vulnerability scanning.
        </p>
      </div>

      {/* Summary Card */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardContent className="pt-6">
          <div className="grid grid-cols-2 gap-4">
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
          </div>
        </CardContent>
      </Card>

      {/* External Tools */}
      <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-green-500">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <CheckCircle2 className="h-5 w-5 mr-2 text-green-500" />
            External Tools
            <Badge className="ml-2 bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300">
              {loading ? '...' : `${installedTools.length}/7 Installed`}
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
                
                return (
                  <div 
                    key={tool.name} 
                    className={`flex items-start p-4 rounded-lg border ${tool.installed ? 'bg-slate-50 dark:bg-slate-900 border-slate-200 dark:border-slate-700' : 'bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800'}`}
                  >
                    <div className={`flex-shrink-0 w-10 h-10 rounded-lg flex items-center justify-center ${tool.installed ? 'bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400' : 'bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400'}`}>
                      {meta.icon}
                    </div>
                    <div className="ml-4 flex-1">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center">
                          <h3 className="font-semibold text-slate-900 dark:text-white">{tool.name}</h3>
                          <a 
                            href={meta.website} 
                            target="_blank" 
                            rel="noopener noreferrer"
                            className="ml-2 text-slate-400 hover:text-green-600 dark:hover:text-green-400"
                          >
                            <ExternalLink className="h-4 w-4" />
                          </a>
                          <Badge className={`ml-2 ${categoryColors[meta.category] || 'bg-slate-100'}`}>
                            {meta.category}
                          </Badge>
                        </div>
                        {tool.installed ? (
                          <span className="text-sm font-mono bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 px-2 py-0.5 rounded">
                            v{tool.version || 'installed'}
                          </span>
                        ) : (
                          <span className="text-sm font-mono bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400 px-2 py-0.5 rounded flex items-center">
                            <XCircle className="h-3 w-3 mr-1" /> Not Installed
                          </span>
                        )}
                      </div>
                      <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
                        {meta.description}
                      </p>
                      <p className="text-xs text-slate-500 dark:text-slate-500 mt-2">
                        <strong>Purpose:</strong> {meta.purpose}
                      </p>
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
            OpenPenTest tools are selected to provide comprehensive coverage of the OWASP Top 10 Web Application Security Risks:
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
