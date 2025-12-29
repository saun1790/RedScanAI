'use client'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { 
  BookOpen, 
  Shield, 
  Globe, 
  Calendar, 
  FileText, 
  Settings,
  Play,
  CheckCircle2,
  AlertTriangle,
  Zap,
  Target,
  Lock
} from 'lucide-react'

export default function UserGuidePage() {
  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-slate-900 dark:text-white flex items-center">
          <BookOpen className="h-8 w-8 mr-3 text-purple-600 dark:text-green-500" />
          User Guide
        </h1>
        <p className="text-slate-600 dark:text-slate-400 mt-2">
          Learn how to use OpenPenTest (OPT) to perform comprehensive security assessments
        </p>
      </div>

      {/* Introduction */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Shield className="h-5 w-5 mr-2 text-purple-600 dark:text-green-500" />
            What is OpenPenTest?
          </CardTitle>
        </CardHeader>
        <CardContent className="prose dark:prose-invert max-w-none">
          <p className="text-slate-600 dark:text-slate-300">
            OpenPenTest (OPT) is a comprehensive security vulnerability scanner that automates the process of 
            identifying security weaknesses in web applications. It combines multiple industry-standard security 
            tools to provide thorough vulnerability assessments aligned with OWASP Top 10 guidelines.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4">
            <div className="p-4 bg-purple-50 dark:bg-purple-900/20 rounded-lg">
              <Zap className="h-6 w-6 text-purple-600 dark:text-purple-400 mb-2" />
              <h4 className="font-semibold text-slate-900 dark:text-white">Automated Scanning</h4>
              <p className="text-sm text-slate-600 dark:text-slate-400">10 comprehensive scan phases using professional security tools</p>
            </div>
            <div className="p-4 bg-green-50 dark:bg-green-900/20 rounded-lg">
              <Target className="h-6 w-6 text-green-600 dark:text-green-400 mb-2" />
              <h4 className="font-semibold text-slate-900 dark:text-white">OWASP Aligned</h4>
              <p className="text-sm text-slate-600 dark:text-slate-400">Tests for all OWASP Top 10 vulnerabilities</p>
            </div>
            <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
              <Lock className="h-6 w-6 text-blue-600 dark:text-blue-400 mb-2" />
              <h4 className="font-semibold text-slate-900 dark:text-white">AI Analysis</h4>
              <p className="text-sm text-slate-600 dark:text-slate-400">Optional AI-powered vulnerability analysis and recommendations</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Getting Started */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Play className="h-5 w-5 mr-2 text-green-600" />
            Getting Started
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Step 1 */}
          <div className="flex gap-4">
            <div className="flex-shrink-0 w-8 h-8 bg-purple-600 dark:bg-green-600 rounded-full flex items-center justify-center text-white font-bold">
              1
            </div>
            <div>
              <h4 className="font-semibold text-slate-900 dark:text-white">Add an Endpoint</h4>
              <p className="text-slate-600 dark:text-slate-400 mt-1">
                Navigate to <strong>Endpoints</strong> and click <strong>"Add Endpoint"</strong>. Enter the target URL 
                (e.g., https://example.com), give it a name, and optionally specify technologies used (Laravel, Node.js, WordPress, etc.).
              </p>
            </div>
          </div>

          {/* Step 2 */}
          <div className="flex gap-4">
            <div className="flex-shrink-0 w-8 h-8 bg-purple-600 dark:bg-green-600 rounded-full flex items-center justify-center text-white font-bold">
              2
            </div>
            <div>
              <h4 className="font-semibold text-slate-900 dark:text-white">Start a Scan</h4>
              <p className="text-slate-600 dark:text-slate-400 mt-1">
                From the endpoint list, click the <strong>"Scan"</strong> button. You can choose to enable AI analysis 
                (requires API key in Settings) for enhanced vulnerability insights and remediation recommendations.
              </p>
            </div>
          </div>

          {/* Step 3 */}
          <div className="flex gap-4">
            <div className="flex-shrink-0 w-8 h-8 bg-purple-600 dark:bg-green-600 rounded-full flex items-center justify-center text-white font-bold">
              3
            </div>
            <div>
              <h4 className="font-semibold text-slate-900 dark:text-white">Monitor Progress</h4>
              <p className="text-slate-600 dark:text-slate-400 mt-1">
                The <strong>Dashboard</strong> shows all running and completed scans with real-time progress. 
                Each scan goes through 10 phases covering reconnaissance, vulnerability scanning, injection testing, and more.
              </p>
            </div>
          </div>

          {/* Step 4 */}
          <div className="flex gap-4">
            <div className="flex-shrink-0 w-8 h-8 bg-purple-600 dark:bg-green-600 rounded-full flex items-center justify-center text-white font-bold">
              4
            </div>
            <div>
              <h4 className="font-semibold text-slate-900 dark:text-white">Review Results</h4>
              <p className="text-slate-600 dark:text-slate-400 mt-1">
                Click on a completed scan to see detailed findings. Vulnerabilities are categorized by severity 
                (Critical, High, Medium, Low, Info) with descriptions, affected resources, and remediation steps.
              </p>
            </div>
          </div>

          {/* Step 5 */}
          <div className="flex gap-4">
            <div className="flex-shrink-0 w-8 h-8 bg-purple-600 dark:bg-green-600 rounded-full flex items-center justify-center text-white font-bold">
              5
            </div>
            <div>
              <h4 className="font-semibold text-slate-900 dark:text-white">Generate Reports</h4>
              <p className="text-slate-600 dark:text-slate-400 mt-1">
                Go to <strong>Reports</strong> to generate professional PDF reports for completed scans. 
                Reports include executive summary, vulnerability details, and remediation recommendations.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Features Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Endpoints */}
        <Card className="dark:bg-slate-800 dark:border-slate-700">
          <CardHeader>
            <CardTitle className="flex items-center text-slate-900 dark:text-white">
              <Globe className="h-5 w-5 mr-2 text-blue-600" />
              Endpoints
            </CardTitle>
          </CardHeader>
          <CardContent className="text-slate-600 dark:text-slate-300">
            <ul className="space-y-2">
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Add and manage target URLs for scanning
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Specify target type (web, API, mobile backend)
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Configure technologies for specialized scans
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Quick scan launch directly from endpoint list
              </li>
            </ul>
          </CardContent>
        </Card>

        {/* Scheduled Scans */}
        <Card className="dark:bg-slate-800 dark:border-slate-700">
          <CardHeader>
            <CardTitle className="flex items-center text-slate-900 dark:text-white">
              <Calendar className="h-5 w-5 mr-2 text-orange-600" />
              Scheduled Scans
            </CardTitle>
          </CardHeader>
          <CardContent className="text-slate-600 dark:text-slate-300">
            <ul className="space-y-2">
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Schedule scans for a specific date and time
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Timezone-aware scheduling (defaults to your local time)
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                View upcoming and completed scheduled scans
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Cancel pending scheduled scans if needed
              </li>
            </ul>
          </CardContent>
        </Card>

        {/* Reports */}
        <Card className="dark:bg-slate-800 dark:border-slate-700">
          <CardHeader>
            <CardTitle className="flex items-center text-slate-900 dark:text-white">
              <FileText className="h-5 w-5 mr-2 text-purple-600" />
              Reports
            </CardTitle>
          </CardHeader>
          <CardContent className="text-slate-600 dark:text-slate-300">
            <ul className="space-y-2">
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Generate professional PDF vulnerability reports
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Executive summary with risk scores
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Detailed vulnerability descriptions and evidence
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Actionable remediation recommendations
              </li>
            </ul>
          </CardContent>
        </Card>

        {/* Settings */}
        <Card className="dark:bg-slate-800 dark:border-slate-700">
          <CardHeader>
            <CardTitle className="flex items-center text-slate-900 dark:text-white">
              <Settings className="h-5 w-5 mr-2 text-slate-600" />
              Settings
            </CardTitle>
          </CardHeader>
          <CardContent className="text-slate-600 dark:text-slate-300">
            <ul className="space-y-2">
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Configure AI providers (OpenAI, Anthropic, Google)
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Securely store API keys (encrypted at rest)
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Select AI models for vulnerability analysis
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Test API key connectivity before scanning
              </li>
            </ul>
          </CardContent>
        </Card>
      </div>

      {/* Scan Phases */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Target className="h-5 w-5 mr-2 text-red-600" />
            Scan Phases
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-slate-600 dark:text-slate-300 mb-4">
            Each scan goes through 10 comprehensive phases to ensure thorough coverage:
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {[
              { phase: 0, name: 'Intelligent Detection', desc: 'Technology fingerprinting and specialized scanner selection' },
              { phase: 1, name: 'Reconnaissance', desc: 'DNS enumeration, subdomain discovery, port scanning' },
              { phase: 2, name: 'Vulnerability Scanning', desc: 'Nikto, Nuclei, SSL/TLS analysis' },
              { phase: 3, name: 'Injection Testing', desc: 'SQL injection, command injection, XSS testing' },
              { phase: 4, name: 'Authentication Testing', desc: 'Login bypass, session management, password policies' },
              { phase: 5, name: 'Directory Enumeration', desc: 'Hidden files, backup files, sensitive directories' },
              { phase: 6, name: 'CMS Detection', desc: 'WordPress, Laravel, Node.js specific vulnerabilities' },
              { phase: 7, name: 'API Testing', desc: 'REST/GraphQL endpoint discovery and testing' },
              { phase: 8, name: 'Advanced Tools', desc: 'WAF evasion, custom payloads, deep scanning' },
              { phase: 9, name: 'Nuclei Scanning', desc: 'Template-based vulnerability detection' },
            ].map((phase) => (
              <div key={phase.phase} className="flex items-start p-3 bg-slate-50 dark:bg-slate-900 rounded-lg">
                <div className="flex-shrink-0 w-6 h-6 bg-purple-600 dark:bg-green-600 rounded text-white text-xs flex items-center justify-center font-bold">
                  {phase.phase}
                </div>
                <div className="ml-3">
                  <p className="font-medium text-slate-900 dark:text-white text-sm">{phase.name}</p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">{phase.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Best Practices */}
      <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-yellow-500">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <AlertTriangle className="h-5 w-5 mr-2 text-yellow-600" />
            Best Practices & Disclaimer
          </CardTitle>
        </CardHeader>
        <CardContent className="text-slate-600 dark:text-slate-300 space-y-3">
          <p>
            <strong>⚠️ Only scan systems you own or have explicit authorization to test.</strong> 
            Unauthorized scanning may be illegal in your jurisdiction.
          </p>
          <ul className="list-disc pl-5 space-y-1">
            <li>Always get written permission before scanning third-party systems</li>
            <li>Schedule scans during off-peak hours to minimize impact</li>
            <li>Start with a single endpoint before scanning multiple targets</li>
            <li>Review and validate findings manually before reporting</li>
            <li>Keep your API keys secure and rotate them periodically</li>
            <li>Use AI analysis for enhanced insights but verify recommendations</li>
          </ul>
        </CardContent>
      </Card>
    </div>
  )
}
