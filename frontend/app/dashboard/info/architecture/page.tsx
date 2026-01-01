'use client'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { 
  GitBranch,
  Globe,
  Server,
  Database,
  Cpu,
  Brain,
  Shield,
  FileText,
  Zap,
  ArrowRight,
  ArrowDown,
  CheckCircle2,
  AlertCircle,
  Search,
  Terminal,
  Code,
  RefreshCw,
  Filter,
  Lock
} from 'lucide-react'

export default function ArchitecturePage() {
  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-slate-900 dark:text-white flex items-center">
          <GitBranch className="h-8 w-8 mr-3 text-purple-600 dark:text-green-500" />
          System Architecture
        </h1>
        <p className="text-slate-600 dark:text-slate-400 mt-2">
          Complete flow diagram of how OpenPenTest processes a scan request
        </p>
      </div>

      {/* Main Flow Diagram */}
      <Card className="dark:bg-slate-800 dark:border-slate-700">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Zap className="h-5 w-5 mr-2 text-yellow-500" />
            Request to Result Flow
          </CardTitle>
        </CardHeader>
        <CardContent>
          {/* Visual Flow */}
          <div className="relative">
            {/* Row 1: Request Entry */}
            <div className="flex items-center justify-center gap-4 mb-6">
              <div className="p-4 bg-blue-100 dark:bg-blue-900/30 rounded-xl border-2 border-blue-500 text-center">
                <Globe className="h-8 w-8 mx-auto text-blue-600 dark:text-blue-400 mb-2" />
                <p className="font-bold text-slate-900 dark:text-white">User Request</p>
                <p className="text-xs text-slate-600 dark:text-slate-400">POST /scans</p>
              </div>
              <ArrowRight className="h-6 w-6 text-slate-400" />
              <div className="p-4 bg-purple-100 dark:bg-purple-900/30 rounded-xl border-2 border-purple-500 text-center">
                <Server className="h-8 w-8 mx-auto text-purple-600 dark:text-purple-400 mb-2" />
                <p className="font-bold text-slate-900 dark:text-white">FastAPI</p>
                <p className="text-xs text-slate-600 dark:text-slate-400">Port 8000</p>
              </div>
              <ArrowRight className="h-6 w-6 text-slate-400" />
              <div className="p-4 bg-red-100 dark:bg-red-900/30 rounded-xl border-2 border-red-500 text-center">
                <Zap className="h-8 w-8 mx-auto text-red-600 dark:text-red-400 mb-2" />
                <p className="font-bold text-slate-900 dark:text-white">Redis Queue</p>
                <p className="text-xs text-slate-600 dark:text-slate-400">Task Enqueue</p>
              </div>
              <ArrowRight className="h-6 w-6 text-slate-400" />
              <div className="p-4 bg-green-100 dark:bg-green-900/30 rounded-xl border-2 border-green-500 text-center">
                <Cpu className="h-8 w-8 mx-auto text-green-600 dark:text-green-400 mb-2" />
                <p className="font-bold text-slate-900 dark:text-white">Celery Worker</p>
                <p className="text-xs text-slate-600 dark:text-slate-400">run_scan task</p>
              </div>
            </div>

            <div className="flex justify-center mb-6">
              <ArrowDown className="h-8 w-8 text-slate-400" />
            </div>

            {/* Row 2: Scan Phases */}
            <div className="bg-slate-50 dark:bg-slate-900 p-6 rounded-xl border dark:border-slate-700 mb-6">
              <h3 className="font-bold text-lg text-slate-900 dark:text-white mb-4 flex items-center">
                <Terminal className="h-5 w-5 mr-2 text-green-500" />
                11 Scan Phases (OWASP Auditor)
              </h3>
              <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
                {[
                  { phase: '00', name: 'Intelligent Detection', tools: 'httpx, tech_detector', color: 'bg-blue-500' },
                  { phase: '01', name: 'Reconnaissance', tools: 'nmap, subfinder', color: 'bg-blue-600' },
                  { phase: '02', name: 'Vuln Scanning', tools: 'nikto, smart_crawler', color: 'bg-yellow-500' },
                  { phase: '03', name: 'Injection Testing', tools: 'sqlmap, ssti_scanner', color: 'bg-red-500' },
                  { phase: '04', name: 'Auth Testing', tools: 'brute_force, session', color: 'bg-red-600' },
                  { phase: '05', name: 'Directory Enum', tools: 'gobuster, ffuf', color: 'bg-orange-500' },
                  { phase: '06', name: 'CMS Detection', tools: 'wordpress_scanner', color: 'bg-purple-500' },
                  { phase: '07', name: 'API Testing', tools: 'graphql_scanner', color: 'bg-purple-600' },
                  { phase: '08', name: 'Advanced Tools', tools: 'xxe, nosql_scanner', color: 'bg-pink-500' },
                  { phase: '09', name: 'Nuclei Scan', tools: '9000+ templates', color: 'bg-green-500' },
                  { phase: '10', name: 'Active Testing', tools: 'form_analyzer, AI', color: 'bg-cyan-500' },
                  { phase: '11', name: 'AI Analysis', tools: 'self_refine', color: 'bg-indigo-500' },
                ].map((p) => (
                  <div key={p.phase} className="p-3 bg-white dark:bg-slate-800 rounded-lg border dark:border-slate-600 text-center">
                    <Badge className={`${p.color} text-white mb-2`}>Phase {p.phase}</Badge>
                    <p className="text-xs font-semibold text-slate-900 dark:text-white">{p.name}</p>
                    <p className="text-[10px] text-slate-500 dark:text-slate-400 mt-1">{p.tools}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="flex justify-center mb-6">
              <ArrowDown className="h-8 w-8 text-slate-400" />
            </div>

            {/* Row 3: Post-Processing */}
            <div className="flex items-center justify-center gap-4 flex-wrap mb-6">
              <div className="p-4 bg-orange-100 dark:bg-orange-900/30 rounded-xl border-2 border-orange-500 text-center">
                <Filter className="h-8 w-8 mx-auto text-orange-600 dark:text-orange-400 mb-2" />
                <p className="font-bold text-slate-900 dark:text-white">Deduplication</p>
                <p className="text-xs text-slate-600 dark:text-slate-400">Remove duplicates</p>
              </div>
              <ArrowRight className="h-6 w-6 text-slate-400" />
              <div className="p-4 bg-indigo-100 dark:bg-indigo-900/30 rounded-xl border-2 border-indigo-500 text-center">
                <Brain className="h-8 w-8 mx-auto text-indigo-600 dark:text-indigo-400 mb-2" />
                <p className="font-bold text-slate-900 dark:text-white">AI Self-Refine</p>
                <p className="text-xs text-slate-600 dark:text-slate-400">Generate→Critique→Refine</p>
              </div>
              <ArrowRight className="h-6 w-6 text-slate-400" />
              <div className="p-4 bg-teal-100 dark:bg-teal-900/30 rounded-xl border-2 border-teal-500 text-center">
                <CheckCircle2 className="h-8 w-8 mx-auto text-teal-600 dark:text-teal-400 mb-2" />
                <p className="font-bold text-slate-900 dark:text-white">Merge & Validate</p>
                <p className="text-xs text-slate-600 dark:text-slate-400">AI validation merge</p>
              </div>
              <ArrowRight className="h-6 w-6 text-slate-400" />
              <div className="p-4 bg-emerald-100 dark:bg-emerald-900/30 rounded-xl border-2 border-emerald-500 text-center">
                <FileText className="h-8 w-8 mx-auto text-emerald-600 dark:text-emerald-400 mb-2" />
                <p className="font-bold text-slate-900 dark:text-white">Final Report</p>
                <p className="text-xs text-slate-600 dark:text-slate-400">JSON + PDF</p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* AI Self-Refine Flow */}
      <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-indigo-500">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Brain className="h-5 w-5 mr-2 text-indigo-500" />
            AI Self-Refine Loop
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-around flex-wrap gap-4">
            <div className="text-center p-4">
              <div className="w-16 h-16 mx-auto bg-blue-100 dark:bg-blue-900/30 rounded-full flex items-center justify-center mb-2">
                <Code className="h-8 w-8 text-blue-600 dark:text-blue-400" />
              </div>
              <p className="font-bold text-slate-900 dark:text-white">1. Generate</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 max-w-[120px]">Create PoC/exploit for vulnerability</p>
            </div>
            <ArrowRight className="h-6 w-6 text-slate-400 hidden md:block" />
            <div className="text-center p-4">
              <div className="w-16 h-16 mx-auto bg-yellow-100 dark:bg-yellow-900/30 rounded-full flex items-center justify-center mb-2">
                <Search className="h-8 w-8 text-yellow-600 dark:text-yellow-400" />
              </div>
              <p className="font-bold text-slate-900 dark:text-white">2. Critique</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 max-w-[120px]">Validate code quality & accuracy</p>
            </div>
            <ArrowRight className="h-6 w-6 text-slate-400 hidden md:block" />
            <div className="text-center p-4">
              <div className="w-16 h-16 mx-auto bg-green-100 dark:bg-green-900/30 rounded-full flex items-center justify-center mb-2">
                <RefreshCw className="h-8 w-8 text-green-600 dark:text-green-400" />
              </div>
              <p className="font-bold text-slate-900 dark:text-white">3. Refine</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 max-w-[120px]">Improve based on critique feedback</p>
            </div>
            <ArrowRight className="h-6 w-6 text-slate-400 hidden md:block" />
            <div className="text-center p-4">
              <div className="w-16 h-16 mx-auto bg-purple-100 dark:bg-purple-900/30 rounded-full flex items-center justify-center mb-2">
                <CheckCircle2 className="h-8 w-8 text-purple-600 dark:text-purple-400" />
              </div>
              <p className="font-bold text-slate-900 dark:text-white">4. Final</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 max-w-[120px]">Return validated analysis</p>
            </div>
          </div>
          <div className="mt-6 p-4 bg-slate-100 dark:bg-slate-900 rounded-lg">
            <h4 className="font-semibold text-slate-900 dark:text-white mb-2">Configuration</h4>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div>
                <code className="text-xs bg-slate-200 dark:bg-slate-700 px-2 py-1 rounded">AI_SELF_REFINE_ENABLED</code>
                <p className="text-slate-600 dark:text-slate-400 mt-1">Enable/disable loop</p>
              </div>
              <div>
                <code className="text-xs bg-slate-200 dark:bg-slate-700 px-2 py-1 rounded">AI_SELF_REFINE_MAX_ITER</code>
                <p className="text-slate-600 dark:text-slate-400 mt-1">Max refinement iterations (default: 2)</p>
              </div>
              <div>
                <code className="text-xs bg-slate-200 dark:bg-slate-700 px-2 py-1 rounded">AI_SELF_REFINE_MAX_FINDINGS</code>
                <p className="text-slate-600 dark:text-slate-400 mt-1">Max findings to analyze (default: 30)</p>
              </div>
              <div>
                <code className="text-xs bg-slate-200 dark:bg-slate-700 px-2 py-1 rounded">AI_TOKEN_BUDGET_PER_FINDING</code>
                <p className="text-slate-600 dark:text-slate-400 mt-1">Token limit per finding (default: 4000)</p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Rate Limiting & Validations */}
      <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-red-500">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Lock className="h-5 w-5 mr-2 text-red-500" />
            Rate Limits & Validations
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <h4 className="font-semibold text-slate-900 dark:text-white mb-3 flex items-center">
                <AlertCircle className="h-4 w-4 mr-2 text-yellow-500" />
                Rate Limits
              </h4>
              <ul className="space-y-2 text-sm text-slate-600 dark:text-slate-400">
                <li className="flex items-center gap-2">
                  <Badge variant="outline">User</Badge>
                  <code>maxScansPerDay</code> - Max scans per day per user
                </li>
                <li className="flex items-center gap-2">
                  <Badge variant="outline">System</Badge>
                  <code>MAX_CONCURRENT_SCANS</code> - Max parallel scans
                </li>
                <li className="flex items-center gap-2">
                  <Badge variant="outline">System</Badge>
                  <code>USER_MAX_ACTIVE_SCANS</code> - Max active per user (5)
                </li>
                <li className="flex items-center gap-2">
                  <Badge variant="outline">AI</Badge>
                  <code>AI_MAX_TOKENS_PER_SCAN</code> - Token budget per scan
                </li>
              </ul>
            </div>
            <div>
              <h4 className="font-semibold text-slate-900 dark:text-white mb-3 flex items-center">
                <Shield className="h-4 w-4 mr-2 text-green-500" />
                Validations
              </h4>
              <ul className="space-y-2 text-sm text-slate-600 dark:text-slate-400">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-green-500" />
                  URL validation & normalization
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-green-500" />
                  Connectivity check before scanning
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-green-500" />
                  User authentication (JWT)
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-green-500" />
                  API key encryption (Fernet)
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-green-500" />
                  Role-based access control
                </li>
              </ul>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Deduplication Process */}
      <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-orange-500">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Filter className="h-5 w-5 mr-2 text-orange-500" />
            Vulnerability Deduplication
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-slate-600 dark:text-slate-400 mb-4">
            Two-pass deduplication to remove duplicate findings from multiple scanners:
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 bg-orange-50 dark:bg-orange-900/20 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white mb-2">Pass 1: Post-Scanning</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• URL + Title similarity matching</li>
                <li>• Evidence fingerprint comparison</li>
                <li>• Severity-based deduplication</li>
                <li>• Source tracking (which scanner found it)</li>
              </ul>
            </div>
            <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white mb-2">Pass 2: Post-AI Merge</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• Semantic duplicate detection</li>
                <li>• AI validation score comparison</li>
                <li>• Keep highest confidence finding</li>
                <li>• Merge evidence from duplicates</li>
              </ul>
            </div>
          </div>
          <div className="mt-4 p-3 bg-slate-100 dark:bg-slate-900 rounded-lg text-center">
            <p className="text-sm text-slate-600 dark:text-slate-400">
              Example: <strong className="text-red-600">89 raw findings</strong> → 
              <strong className="text-orange-600"> Pass 1</strong> → 
              <strong className="text-green-600"> 11 unique vulnerabilities</strong>
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Database Schema Overview */}
      <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-blue-500">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Database className="h-5 w-5 mr-2 text-blue-500" />
            Data Flow & Storage
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white mb-2">MySQL</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• User accounts & sessions</li>
                <li>• Scan metadata & status</li>
                <li>• Endpoints & scheduled scans</li>
                <li>• AI model configurations</li>
                <li>• Encrypted API keys</li>
              </ul>
            </div>
            <div className="p-4 bg-red-50 dark:bg-red-900/20 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white mb-2">Redis</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• Celery task queue</li>
                <li>• Beat scheduler (redbeat)</li>
                <li>• Task results cache</li>
                <li>• Rate limiting counters</li>
              </ul>
            </div>
            <div className="p-4 bg-green-50 dark:bg-green-900/20 rounded-lg">
              <h4 className="font-semibold text-slate-900 dark:text-white mb-2">File System</h4>
              <ul className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
                <li>• <code>scans/[scan_id]/</code> directory</li>
                <li>• <code>final_vulnerabilities.json</code></li>
                <li>• <code>ai_analysis.json</code></li>
                <li>• <code>technology_detection.json</code></li>
                <li>• Phase-specific results</li>
              </ul>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* External Tools Used */}
      <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-green-500">
        <CardHeader>
          <CardTitle className="flex items-center text-slate-900 dark:text-white">
            <Terminal className="h-5 w-5 mr-2 text-green-500" />
            Security Tools by Phase
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b dark:border-slate-700">
                  <th className="text-left py-2 px-3 text-slate-900 dark:text-white">Phase</th>
                  <th className="text-left py-2 px-3 text-slate-900 dark:text-white">External Tools</th>
                  <th className="text-left py-2 px-3 text-slate-900 dark:text-white">Built-in Scanners</th>
                </tr>
              </thead>
              <tbody className="text-slate-600 dark:text-slate-400">
                <tr className="border-b dark:border-slate-700">
                  <td className="py-2 px-3">Reconnaissance</td>
                  <td className="py-2 px-3"><code>nmap, subfinder, httpx</code></td>
                  <td className="py-2 px-3"><code>smart_crawler.py</code></td>
                </tr>
                <tr className="border-b dark:border-slate-700">
                  <td className="py-2 px-3">Vuln Scanning</td>
                  <td className="py-2 px-3"><code>nikto</code></td>
                  <td className="py-2 px-3"><code>generic_web_scanner.py</code></td>
                </tr>
                <tr className="border-b dark:border-slate-700">
                  <td className="py-2 px-3">Injection</td>
                  <td className="py-2 px-3"><code>sqlmap</code></td>
                  <td className="py-2 px-3"><code>ssti_scanner.py, xxe_scanner.py, nosql_scanner.py</code></td>
                </tr>
                <tr className="border-b dark:border-slate-700">
                  <td className="py-2 px-3">Directory Enum</td>
                  <td className="py-2 px-3"><code>gobuster</code></td>
                  <td className="py-2 px-3">-</td>
                </tr>
                <tr className="border-b dark:border-slate-700">
                  <td className="py-2 px-3">CMS</td>
                  <td className="py-2 px-3">-</td>
                  <td className="py-2 px-3"><code>wordpress_scanner.py, laravel_scanner.py</code></td>
                </tr>
                <tr className="border-b dark:border-slate-700">
                  <td className="py-2 px-3">API</td>
                  <td className="py-2 px-3">-</td>
                  <td className="py-2 px-3"><code>graphql_scanner.py</code></td>
                </tr>
                <tr className="border-b dark:border-slate-700">
                  <td className="py-2 px-3">Nuclei</td>
                  <td className="py-2 px-3"><code>nuclei</code></td>
                  <td className="py-2 px-3">9,000+ YAML templates</td>
                </tr>
                <tr>
                  <td className="py-2 px-3">SSL/TLS</td>
                  <td className="py-2 px-3">-</td>
                  <td className="py-2 px-3"><code>ssl_certificate_scanner.py</code> (SSLyze lib)</td>
                </tr>
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
