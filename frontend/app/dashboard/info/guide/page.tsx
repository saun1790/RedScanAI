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
  Lock,
  Brain,
  Search,
  Users,
  Code,
  Database,
  Bug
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
          Learn how to use OpenPenTest (OPT) to perform comprehensive security assessments with AI analysis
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
            OpenPenTest (OPT) is an intelligent vulnerability scanner that combines 15+ professional 
            security tools with advanced AI analysis. It automatically detects technologies, 
            runs specialized tests, and generates functional exploits/PoCs for each vulnerability found.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mt-4">
            <div className="p-4 bg-purple-50 dark:bg-purple-900/20 rounded-lg">
              <Zap className="h-6 w-6 text-purple-600 dark:text-purple-400 mb-2" />
              <h4 className="font-semibold text-slate-900 dark:text-white">15+ Tools</h4>
              <p className="text-sm text-slate-600 dark:text-slate-400">Nmap, Nikto, SQLMap, Nuclei, WPScan, and more</p>
            </div>
            <div className="p-4 bg-green-50 dark:bg-green-900/20 rounded-lg">
              <Target className="h-6 w-6 text-green-600 dark:text-green-400 mb-2" />
              <h4 className="font-semibold text-slate-900 dark:text-white">OWASP Top 10</h4>
              <p className="text-sm text-slate-600 dark:text-slate-400">Covers all OWASP 2021 categories</p>
            </div>
            <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
              <Brain className="h-6 w-6 text-blue-600 dark:text-blue-400 mb-2" />
              <h4 className="font-semibold text-slate-900 dark:text-white">Advanced AI</h4>
              <p className="text-sm text-slate-600 dark:text-slate-400">Generates functional PoCs and exploits automatically</p>
            </div>
            <div className="p-4 bg-orange-50 dark:bg-orange-900/20 rounded-lg">
              <Search className="h-6 w-6 text-orange-600 dark:text-orange-400 mb-2" />
              <h4 className="font-semibold text-slate-900 dark:text-white">Smart Detection</h4>
              <p className="text-sm text-slate-600 dark:text-slate-400">Detects Laravel, WordPress, Node.js, Django, etc.</p>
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
                Go to <strong>Endpoints</strong> and click <strong>"Add Endpoint"</strong>. Enter the target URL 
                (e.g., https://example.com). The system will automatically detect the technologies used.
              </p>
            </div>
          </div>

          {/* Step 2 */}
          <div className="flex gap-4">
            <div className="flex-shrink-0 w-8 h-8 bg-purple-600 dark:bg-green-600 rounded-full flex items-center justify-center text-white font-bold">
              2
            </div>
            <div>
              <h4 className="font-semibold text-slate-900 dark:text-white">Configure AI (Optional but Recommended)</h4>
              <p className="text-slate-600 dark:text-slate-400 mt-1">
                In <strong>Settings</strong>, configure your OpenAI, Anthropic, or Google API key. The AI will validate 
                vulnerabilities, eliminate false positives, and generate <strong>executable exploits/PoCs</strong> 
                for each finding.
              </p>
            </div>
          </div>

          {/* Step 3 */}
          <div className="flex gap-4">
            <div className="flex-shrink-0 w-8 h-8 bg-purple-600 dark:bg-green-600 rounded-full flex items-center justify-center text-white font-bold">
              3
            </div>
            <div>
              <h4 className="font-semibold text-slate-900 dark:text-white">Start Scan</h4>
              <p className="text-slate-600 dark:text-slate-400 mt-1">
                From the endpoints list, click <strong>"Scan"</strong>. Choose the scan type 
                (Quick, Full, Deep) and whether you want AI analysis. The system will run 10+ test phases automatically.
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
                Click on a completed scan to view vulnerabilities. Each one includes description, 
                evidence, AI-generated exploit code, and remediation recommendations.
              </p>
            </div>
          </div>

          {/* Step 5 */}
          <div className="flex gap-4">
            <div className="flex-shrink-0 w-8 h-8 bg-purple-600 dark:bg-green-600 rounded-full flex items-center justify-center text-white font-bold">
              5
            </div>
            <div>
              <h4 className="font-semibold text-slate-900 dark:text-white">Generate PDF Report</h4>
              <p className="text-slate-600 dark:text-slate-400 mt-1">
                In <strong>Reports</strong>, generate professional PDF reports with executive summary, 
                technical details, exploits, and prioritized remediation plan.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* What We Scan */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Bug className="h-5 w-5 mr-2 text-red-600" />
            What Do We Detect?
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            <div className="p-4 border dark:border-slate-700 rounded-lg">
              <h4 className="font-semibold text-red-600 dark:text-red-400 mb-2">🔴 Critical/High</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• SQL Injection (SQLMap)</li>
                <li>• Remote Code Execution (RCE)</li>
                <li>• Server-Side Template Injection (SSTI)</li>
                <li>• XML External Entity (XXE)</li>
                <li>• Exposed .git/config files</li>
                <li>• Backup files (.bak, .sql, .zip)</li>
                <li>• Debug mode enabled</li>
              </ul>
            </div>
            <div className="p-4 border dark:border-slate-700 rounded-lg">
              <h4 className="font-semibold text-orange-600 dark:text-orange-400 mb-2">🟠 Medium</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• Cross-Site Scripting (XSS)</li>
                <li>• CSRF without protection</li>
                <li>• Mass registration without rate limit</li>
                <li>• Missing security headers</li>
                <li>• Insecure cookies</li>
                <li>• Misconfigured SSL/TLS</li>
                <li>• Vulnerable software versions</li>
              </ul>
            </div>
            <div className="p-4 border dark:border-slate-700 rounded-lg">
              <h4 className="font-semibold text-blue-600 dark:text-blue-400 mb-2">🔵 Low/Info</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• Information disclosure</li>
                <li>• Exposed directories</li>
                <li>• Detected technologies</li>
                <li>• Open ports</li>
                <li>• Discovered subdomains</li>
                <li>• Sensitive robots.txt</li>
                <li>• Meta tags with info</li>
              </ul>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Special Scanners */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Code className="h-5 w-5 mr-2 text-purple-600" />
            Technology-Specific Scanners
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-slate-600 dark:text-slate-300 mb-4">
            The system automatically detects the technology and activates specialized scanners:
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            <div className="p-3 bg-red-50 dark:bg-red-900/20 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white">🔴 Laravel/PHP</h4>
              <p className="text-xs text-slate-600 dark:text-slate-400">APP_DEBUG, .env exposure, Telescope, Horizon, Log Viewer</p>
            </div>
            <div className="p-3 bg-green-50 dark:bg-green-900/20 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white">🟢 Node.js/Express</h4>
              <p className="text-xs text-slate-600 dark:text-slate-400">npm dependencies, prototype pollution, SSRF</p>
            </div>
            <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white">🔵 WordPress</h4>
              <p className="text-xs text-slate-600 dark:text-slate-400">WPScan, vulnerable plugins, xmlrpc, users</p>
            </div>
            <div className="p-3 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white">🟡 Django/Flask</h4>
              <p className="text-xs text-slate-600 dark:text-slate-400">DEBUG mode, admin panel, SSTI, secret key</p>
            </div>
            <div className="p-3 bg-purple-50 dark:bg-purple-900/20 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white">🟣 Spring Boot</h4>
              <p className="text-xs text-slate-600 dark:text-slate-400">Actuators, heapdump, env exposure, RCE</p>
            </div>
            <div className="p-3 bg-cyan-50 dark:bg-cyan-900/20 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white">🔷 GraphQL</h4>
              <p className="text-xs text-slate-600 dark:text-slate-400">Introspection, DoS, injection, auth bypass</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Authentication Testing */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Users className="h-5 w-5 mr-2 text-orange-600" />
            Authentication Testing
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-slate-600 dark:text-slate-300 mb-4">
            We automatically detect and test login/registration forms:
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <h4 className="font-semibold text-slate-900 dark:text-white">🔐 Login</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• Authentication bypass</li>
                <li>• Rate limiting on failed attempts</li>
                <li>• User enumeration</li>
                <li>• Insecure session tokens</li>
                <li>• Vulnerable remember me</li>
              </ul>
            </div>
            <div className="space-y-2">
              <h4 className="font-semibold text-slate-900 dark:text-white">📝 Registration</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• <strong>Mass registration without CAPTCHA</strong></li>
                <li>• Weak email validation</li>
                <li>• Weak password policies</li>
                <li>• Fields with sensitive data</li>
                <li>• CSRF in forms</li>
              </ul>
            </div>
          </div>
          <div className="mt-4 p-3 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg">
            <p className="text-sm text-slate-600 dark:text-slate-400">
              <strong>💡 Mass Registration:</strong> The system automatically detects registration forms, 
              generates intelligent test data (emails, IDs, dates), and verifies if multiple 
              accounts can be created without CAPTCHA or rate limiting protection.
            </p>
          </div>
        </CardContent>
      </Card>

      {/* AI Analysis */}
      <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-purple-500">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Brain className="h-5 w-5 mr-2 text-purple-600" />
            AI Analysis
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-slate-600 dark:text-slate-300">
            AI doesn't just describe vulnerabilities, <strong>it generates functional exploit code</strong>:
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 border dark:border-slate-700 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white mb-2">✅ Validation</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• Confirms if vulnerability is real</li>
                <li>• Detects false positives</li>
                <li>• Assigns precise severity</li>
                <li>• Classifies by OWASP/CWE</li>
              </ul>
            </div>
            <div className="p-4 border dark:border-slate-700 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white mb-2">💻 Exploits/PoCs</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• Ready-to-execute curl commands</li>
                <li>• Functional Python scripts</li>
                <li>• Specific payloads</li>
                <li>• Reproduction steps</li>
              </ul>
            </div>
          </div>
          
          {/* Self-Refine */}
          <div className="p-4 bg-purple-50 dark:bg-purple-900/20 rounded-lg border border-purple-200 dark:border-purple-700">
            <h4 className="font-semibold text-slate-900 dark:text-white mb-2">🔄 Self-Refine Analysis</h4>
            <p className="text-sm text-slate-600 dark:text-slate-400 mb-3">
              Advanced 3-phase iterative analysis for higher quality results:
            </p>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div className="p-3 bg-white dark:bg-slate-800 rounded-lg text-center">
                <div className="text-lg font-bold text-purple-600 dark:text-purple-400">1. Generate</div>
                <p className="text-xs text-slate-500 dark:text-slate-400">Initial vulnerability analysis</p>
              </div>
              <div className="p-3 bg-white dark:bg-slate-800 rounded-lg text-center">
                <div className="text-lg font-bold text-orange-600 dark:text-orange-400">2. Critique</div>
                <p className="text-xs text-slate-500 dark:text-slate-400">AI self-evaluation & improvements</p>
              </div>
              <div className="p-3 bg-white dark:bg-slate-800 rounded-lg text-center">
                <div className="text-lg font-bold text-green-600 dark:text-green-400">3. Refine</div>
                <p className="text-xs text-slate-500 dark:text-slate-400">Final enhanced output</p>
              </div>
            </div>
          </div>

          <div className="p-4 bg-slate-100 dark:bg-slate-900 rounded-lg">
            <p className="text-sm font-mono text-slate-700 dark:text-slate-300">
              <strong>Generated PoC Example:</strong><br/>
              <code className="text-green-600 dark:text-green-400">
                curl -X POST https://target.com/register -d "email=test@mail.com&password=weak" --rate 100/min
              </code>
            </p>
          </div>
        </CardContent>
      </Card>

      {/* AI Usage & Cost Tracking */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Zap className="h-5 w-5 mr-2 text-yellow-600" />
            AI Usage & Cost Tracking
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-slate-600 dark:text-slate-300">
            Monitor your AI token consumption and costs in real-time:
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 border dark:border-slate-700 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white mb-2">📊 Usage Statistics</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• View usage by time period (24h to all time)</li>
                <li>• Total tokens consumed per scan</li>
                <li>• Breakdown by AI provider & model</li>
                <li>• Average cost per scan</li>
              </ul>
            </div>
            <div className="p-4 border dark:border-slate-700 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white mb-2">💰 Cost Control</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• Real-time cost estimation per scan</li>
                <li>• Token budget limits (configurable)</li>
                <li>• Per-model pricing tracking</li>
                <li>• Historical cost trends</li>
              </ul>
            </div>
          </div>
          <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
            <p className="text-sm text-slate-600 dark:text-slate-400">
              <strong>💡 Tip:</strong> Access AI usage statistics from <strong>AI Status</strong> in the admin menu. 
              Configure token limits in <code>.env</code> with <code>AI_MAX_TOKENS_PER_SCAN</code>.
            </p>
          </div>
        </CardContent>
      </Card>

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
            Each scan automatically executes these phases:
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {[
              { phase: 0, name: 'Smart Detection', desc: 'Technology fingerprinting (Laravel, WordPress, Node.js, etc.)' },
              { phase: 1, name: 'Reconnaissance', desc: 'Subdomains, DNS, ports with Nmap, Subfinder, HTTPX' },
              { phase: 2, name: 'Web Vulnerabilities', desc: 'Nikto, Nuclei, SSL/TLS analysis with testssl.sh' },
              { phase: 3, name: 'Injections', desc: 'SQLMap for SQL injection, SSTI, XXE, command injection' },
              { phase: 4, name: 'Authentication', desc: 'Login bypass, mass registration, rate limiting, sessions' },
              { phase: 5, name: 'Directories', desc: 'Gobuster/FFUF: .git files, .env, backups, admin panels' },
              { phase: 6, name: 'CMS Specific', desc: 'WPScan, Laravel debug, Spring actuators, Django admin' },
              { phase: 7, name: 'APIs', desc: 'GraphQL introspection, REST endpoints, auth bypass' },
              { phase: 8, name: 'Advanced', desc: 'WAF evasion, NoSQL injection, prototype pollution' },
              { phase: 9, name: 'Nuclei Templates', desc: '6000+ templates for known vulnerabilities' },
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

      {/* Tools Used */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Database className="h-5 w-5 mr-2 text-blue-600" />
            Integrated Tools
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
            {[
              'Nmap', 'Nikto', 'SQLMap', 'Nuclei', 'WPScan', 'Gobuster',
              'FFUF', 'Subfinder', 'HTTPX', 'testssl.sh', 'SSLyze', 'Commix',
              'Wapiti', 'WhatWeb', 'wafw00f', 'Playwright'
            ].map((tool) => (
              <div key={tool} className="p-2 bg-slate-100 dark:bg-slate-900 rounded text-center">
                <p className="text-sm font-medium text-slate-700 dark:text-slate-300">{tool}</p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Features Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Reports */}
        <Card className="dark:bg-slate-800 dark:border-slate-700">
          <CardHeader>
            <CardTitle className="flex items-center text-slate-900 dark:text-white">
              <FileText className="h-5 w-5 mr-2 text-purple-600" />
              PDF Reports
            </CardTitle>
          </CardHeader>
          <CardContent className="text-slate-600 dark:text-slate-300">
            <ul className="space-y-2">
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Executive summary with risk score
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Vulnerabilities with included PoCs/exploits
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                OWASP and CWE classification
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Prioritized remediation plan
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                AI-generated attack scenarios
              </li>
            </ul>
          </CardContent>
        </Card>

        {/* Settings */}
        <Card className="dark:bg-slate-800 dark:border-slate-700">
          <CardHeader>
            <CardTitle className="flex items-center text-slate-900 dark:text-white">
              <Settings className="h-5 w-5 mr-2 text-slate-600" />
              Configuration
            </CardTitle>
          </CardHeader>
          <CardContent className="text-slate-600 dark:text-slate-300">
            <ul className="space-y-2">
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                AI Providers: OpenAI, Anthropic, Google Gemini
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                21+ AI models: GPT-5, GPT-4o, Claude 4, Gemini 2.5
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                API keys encrypted with Fernet (AES-128)
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Token usage & cost tracking per scan
              </li>
              <li className="flex items-start">
                <CheckCircle2 className="h-4 w-4 mr-2 mt-1 text-green-500 flex-shrink-0" />
                Self-Refine mode for enhanced analysis
              </li>
            </ul>
          </CardContent>
        </Card>
      </div>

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
            <li>Obtain written permission before scanning third-party systems</li>
            <li>Schedule scans during low-traffic hours</li>
            <li>Start with one endpoint before scanning multiple targets</li>
            <li>Manually validate findings before reporting</li>
            <li>Keep your API keys secure and rotate them periodically</li>
            <li>Use AI analysis for enhanced insights but verify recommendations</li>
          </ul>
        </CardContent>
      </Card>
    </div>
  )
}
