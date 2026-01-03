'use client'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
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
  Lock,
  Network,
  Key,
  Users,
  Cloud,
  Layers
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
          Complete technical architecture: system communication & scan workflow
        </p>
      </div>

      {/* Tabs for two architecture views */}
      <Tabs defaultValue="system" className="w-full">
        <TabsList className="grid w-full grid-cols-2 max-w-md">
          <TabsTrigger value="system" className="flex items-center gap-2">
            <Network className="h-4 w-4" />
            System Architecture
          </TabsTrigger>
          <TabsTrigger value="workflow" className="flex items-center gap-2">
            <Layers className="h-4 w-4" />
            Scan Workflow
          </TabsTrigger>
        </TabsList>

        {/* System Architecture Tab */}
        <TabsContent value="system" className="space-y-6 mt-6">
          
          {/* Frontend-Backend Communication */}
          <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-blue-500">
            <CardHeader>
              <CardTitle className="flex items-center text-slate-900 dark:text-white">
                <Network className="h-5 w-5 mr-2 text-blue-500" />
                Frontend ↔ Backend Communication
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-6">
                {/* Architecture Diagram */}
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                  
                  {/* Frontend */}
                  <div className="space-y-4">
                    <div className="p-4 bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl text-white">
                      <h3 className="font-bold text-lg mb-2 flex items-center">
                        <Globe className="h-5 w-5 mr-2" />
                        Frontend (Next.js)
                      </h3>
                      <p className="text-xs opacity-90">Port 3000 • TypeScript • React</p>
                    </div>
                    
                    <div className="p-4 bg-slate-50 dark:bg-slate-900 rounded-lg border dark:border-slate-700 space-y-2">
                      <h4 className="font-semibold text-sm text-slate-900 dark:text-white">Components</h4>
                      <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                        <li>• <code>AuthContext</code> - JWT state</li>
                        <li>• <code>apiClient.ts</code> - HTTP client</li>
                        <li>• <code>useAuth()</code> - Auth hook</li>
                        <li>• <code>middleware.ts</code> - Route protection</li>
                      </ul>
                    </div>

                    <div className="p-4 bg-slate-50 dark:bg-slate-900 rounded-lg border dark:border-slate-700 space-y-2">
                      <h4 className="font-semibold text-sm text-slate-900 dark:text-white">Storage</h4>
                      <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                        <li>• <code>localStorage</code> - JWT token</li>
                        <li>• <code>cookies</code> - Remember me</li>
                        <li>• Auto-refresh on 401</li>
                      </ul>
                    </div>
                  </div>

                  {/* Communication Layer */}
                  <div className="flex flex-col justify-center space-y-4">
                    <div className="p-4 bg-purple-100 dark:bg-purple-900/30 rounded-xl border-2 border-purple-500">
                      <h4 className="font-bold text-center text-slate-900 dark:text-white mb-3">
                        HTTP/REST API
                      </h4>
                      <div className="space-y-2 text-xs">
                        <div className="flex items-center justify-between p-2 bg-white dark:bg-slate-800 rounded">
                          <code className="text-green-600">GET</code>
                          <span className="text-slate-600 dark:text-slate-400">/api/scans</span>
                        </div>
                        <div className="flex items-center justify-between p-2 bg-white dark:bg-slate-800 rounded">
                          <code className="text-blue-600">POST</code>
                          <span className="text-slate-600 dark:text-slate-400">/api/scans</span>
                        </div>
                        <div className="flex items-center justify-between p-2 bg-white dark:bg-slate-800 rounded">
                          <code className="text-green-600">GET</code>
                          <span className="text-slate-600 dark:text-slate-400">/api/scans/:id</span>
                        </div>
                        <div className="flex items-center justify-between p-2 bg-white dark:bg-slate-800 rounded">
                          <code className="text-blue-600">POST</code>
                          <span className="text-slate-600 dark:text-slate-400">/api/auth/login</span>
                        </div>
                        <div className="flex items-center justify-between p-2 bg-white dark:bg-slate-800 rounded">
                          <code className="text-orange-600">DELETE</code>
                          <span className="text-slate-600 dark:text-slate-400">/api/scans/:id</span>
                        </div>
                      </div>
                    </div>

                    <div className="p-3 bg-yellow-100 dark:bg-yellow-900/30 rounded-lg border border-yellow-500 text-center">
                      <Key className="h-5 w-5 mx-auto text-yellow-600 mb-1" />
                      <p className="text-xs font-semibold text-slate-900 dark:text-white">
                        Authorization: Bearer {'{JWT}'}
                      </p>
                      <p className="text-[10px] text-slate-600 dark:text-slate-400 mt-1">
                        Auto-injected by apiClient
                      </p>
                    </div>
                  </div>

                  {/* Backend */}
                  <div className="space-y-4">
                    <div className="p-4 bg-gradient-to-br from-green-500 to-green-600 rounded-xl text-white">
                      <h3 className="font-bold text-lg mb-2 flex items-center">
                        <Server className="h-5 w-5 mr-2" />
                        Backend (FastAPI)
                      </h3>
                      <p className="text-xs opacity-90">Port 8000 • Python 3.11 • Async</p>
                    </div>

                    <div className="p-4 bg-slate-50 dark:bg-slate-900 rounded-lg border dark:border-slate-700 space-y-2">
                      <h4 className="font-semibold text-sm text-slate-900 dark:text-white">Middleware</h4>
                      <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                        <li>• <code>CORS</code> - localhost:3000</li>
                        <li>• <code>JWT decode</code> - Verify token</li>
                        <li>• <code>Rate limiter</code> - Per user/IP</li>
                        <li>• <code>Request ID</code> - Tracing</li>
                      </ul>
                    </div>

                    <div className="p-4 bg-slate-50 dark:bg-slate-900 rounded-lg border dark:border-slate-700 space-y-2">
                      <h4 className="font-semibold text-sm text-slate-900 dark:text-white">Dependencies</h4>
                      <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                        <li>• <code>PyJWT</code> - Token validation</li>
                        <li>• <code>passlib</code> - Password hashing</li>
                        <li>• <code>MySQL</code> - aiomysql connector</li>
                        <li>• <code>Redis</code> - Celery broker</li>
                      </ul>
                    </div>
                  </div>
                </div>

                {/* JWT Flow */}
                <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg border dark:border-slate-700">
                  <h4 className="font-semibold text-slate-900 dark:text-white mb-3 flex items-center">
                    <Key className="h-4 w-4 mr-2 text-blue-500" />
                    JWT Authentication Flow
                  </h4>
                  <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
                    <div className="p-3 bg-white dark:bg-slate-800 rounded border dark:border-slate-600">
                      <div className="font-semibold text-slate-900 dark:text-white mb-1">1. Login</div>
                      <code className="text-[10px] text-blue-600">POST /api/auth/login</code>
                      <p className="text-slate-500 dark:text-slate-400 mt-1">email + password</p>
                    </div>
                    <div className="p-3 bg-white dark:bg-slate-800 rounded border dark:border-slate-600">
                      <div className="font-semibold text-slate-900 dark:text-white mb-1">2. Generate JWT</div>
                      <code className="text-[10px] text-green-600">jwt.encode()</code>
                      <p className="text-slate-500 dark:text-slate-400 mt-1">payload: {'{user_id, exp}'}</p>
                    </div>
                    <div className="p-3 bg-white dark:bg-slate-800 rounded border dark:border-slate-600">
                      <div className="font-semibold text-slate-900 dark:text-white mb-1">3. Store Client</div>
                      <code className="text-[10px] text-purple-600">localStorage.setItem()</code>
                      <p className="text-slate-500 dark:text-slate-400 mt-1">key: 'token'</p>
                    </div>
                    <div className="p-3 bg-white dark:bg-slate-800 rounded border dark:border-slate-600">
                      <div className="font-semibold text-slate-900 dark:text-white mb-1">4. Every Request</div>
                      <code className="text-[10px] text-orange-600">Header: Bearer</code>
                      <p className="text-slate-500 dark:text-slate-400 mt-1">Auto-injected</p>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* API Endpoints */}
          <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-green-500">
            <CardHeader>
              <CardTitle className="flex items-center text-slate-900 dark:text-white">
                <Terminal className="h-5 w-5 mr-2 text-green-500" />
                REST API Endpoints
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b dark:border-slate-700">
                        <th className="text-left py-2 px-3 text-slate-900 dark:text-white">Method</th>
                        <th className="text-left py-2 px-3 text-slate-900 dark:text-white">Endpoint</th>
                        <th className="text-left py-2 px-3 text-slate-900 dark:text-white">Auth</th>
                        <th className="text-left py-2 px-3 text-slate-900 dark:text-white">Description</th>
                      </tr>
                    </thead>
                    <tbody className="text-slate-600 dark:text-slate-400">
                      {/* Auth */}
                      <tr className="border-b dark:border-slate-700 bg-blue-50 dark:bg-blue-900/10">
                        <td colSpan={4} className="py-2 px-3 font-semibold text-slate-900 dark:text-white">
                          <Users className="h-4 w-4 inline mr-2" />
                          Authentication
                        </td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-blue-500">POST</Badge></td>
                        <td className="py-2 px-3"><code>/api/auth/register</code></td>
                        <td className="py-2 px-3">-</td>
                        <td className="py-2 px-3">Create new user account</td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-blue-500">POST</Badge></td>
                        <td className="py-2 px-3"><code>/api/auth/login</code></td>
                        <td className="py-2 px-3">-</td>
                        <td className="py-2 px-3">Login → returns JWT</td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-green-500">GET</Badge></td>
                        <td className="py-2 px-3"><code>/api/auth/me</code></td>
                        <td className="py-2 px-3"><Key className="h-3 w-3 inline" /></td>
                        <td className="py-2 px-3">Get current user info</td>
                      </tr>

                      {/* Scans */}
                      <tr className="border-b dark:border-slate-700 bg-purple-50 dark:bg-purple-900/10">
                        <td colSpan={4} className="py-2 px-3 font-semibold text-slate-900 dark:text-white">
                          <Shield className="h-4 w-4 inline mr-2" />
                          Scans Management
                        </td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-green-500">GET</Badge></td>
                        <td className="py-2 px-3"><code>/api/scans</code></td>
                        <td className="py-2 px-3"><Key className="h-3 w-3 inline" /></td>
                        <td className="py-2 px-3">List user scans (paginated)</td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-blue-500">POST</Badge></td>
                        <td className="py-2 px-3"><code>/api/scans</code></td>
                        <td className="py-2 px-3"><Key className="h-3 w-3 inline" /></td>
                        <td className="py-2 px-3">Start new scan (enqueue Celery task)</td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-green-500">GET</Badge></td>
                        <td className="py-2 px-3"><code>/api/scans/:id</code></td>
                        <td className="py-2 px-3"><Key className="h-3 w-3 inline" /></td>
                        <td className="py-2 px-3">Get scan details + vulnerabilities</td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-orange-500">DELETE</Badge></td>
                        <td className="py-2 px-3"><code>/api/scans/:id</code></td>
                        <td className="py-2 px-3"><Key className="h-3 w-3 inline" /></td>
                        <td className="py-2 px-3">Delete scan + files</td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-green-500">GET</Badge></td>
                        <td className="py-2 px-3"><code>/api/scans/:id/progress</code></td>
                        <td className="py-2 px-3"><Key className="h-3 w-3 inline" /></td>
                        <td className="py-2 px-3">Real-time progress (0-100%)</td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-green-500">GET</Badge></td>
                        <td className="py-2 px-3"><code>/api/scans/:id/report</code></td>
                        <td className="py-2 px-3"><Key className="h-3 w-3 inline" /></td>
                        <td className="py-2 px-3">Download PDF report</td>
                      </tr>

                      {/* Endpoints */}
                      <tr className="border-b dark:border-slate-700 bg-green-50 dark:bg-green-900/10">
                        <td colSpan={4} className="py-2 px-3 font-semibold text-slate-900 dark:text-white">
                          <Globe className="h-4 w-4 inline mr-2" />
                          Endpoint Management
                        </td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-green-500">GET</Badge></td>
                        <td className="py-2 px-3"><code>/api/endpoints</code></td>
                        <td className="py-2 px-3"><Key className="h-3 w-3 inline" /></td>
                        <td className="py-2 px-3">List saved endpoints</td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-blue-500">POST</Badge></td>
                        <td className="py-2 px-3"><code>/api/endpoints</code></td>
                        <td className="py-2 px-3"><Key className="h-3 w-3 inline" /></td>
                        <td className="py-2 px-3">Create scheduled endpoint</td>
                      </tr>

                      {/* Settings */}
                      <tr className="border-b dark:border-slate-700 bg-orange-50 dark:bg-orange-900/10">
                        <td colSpan={4} className="py-2 px-3 font-semibold text-slate-900 dark:text-white">
                          <Code className="h-4 w-4 inline mr-2" />
                          AI & Settings
                        </td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-green-500">GET</Badge></td>
                        <td className="py-2 px-3"><code>/api/user/ai-config</code></td>
                        <td className="py-2 px-3"><Key className="h-3 w-3 inline" /></td>
                        <td className="py-2 px-3">Get AI provider config</td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-yellow-500">PUT</Badge></td>
                        <td className="py-2 px-3"><code>/api/user/ai-config</code></td>
                        <td className="py-2 px-3"><Key className="h-3 w-3 inline" /></td>
                        <td className="py-2 px-3">Update AI settings (encrypted)</td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-green-500">GET</Badge></td>
                        <td className="py-2 px-3"><code>/ai/usage-stats</code></td>
                        <td className="py-2 px-3">-</td>
                        <td className="py-2 px-3">AI token/cost usage by period</td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-green-500">GET</Badge></td>
                        <td className="py-2 px-3"><code>/ai/versions</code></td>
                        <td className="py-2 px-3">-</td>
                        <td className="py-2 px-3">Get configured AI models</td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-green-500">GET</Badge></td>
                        <td className="py-2 px-3"><code>/ai/check-updates</code></td>
                        <td className="py-2 px-3">-</td>
                        <td className="py-2 px-3">Detect new AI models from providers</td>
                      </tr>
                      <tr className="border-b dark:border-slate-700">
                        <td className="py-2 px-3"><Badge className="bg-blue-500">POST</Badge></td>
                        <td className="py-2 px-3"><code>/ai/models</code></td>
                        <td className="py-2 px-3"><Key className="h-3 w-3 inline" /></td>
                        <td className="py-2 px-3">Add new AI model to database</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Backend Architecture */}
          <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-purple-500">
            <CardHeader>
              <CardTitle className="flex items-center text-slate-900 dark:text-white">
                <Layers className="h-5 w-5 mr-2 text-purple-500" />
                Backend Internal Architecture
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
                  <h4 className="font-semibold text-slate-900 dark:text-white mb-2 flex items-center">
                    <Server className="h-4 w-4 mr-2 text-blue-500" />
                    API Layer
                  </h4>
                  <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                    <li>• <code>api_server.py</code></li>
                    <li>• FastAPI routes</li>
                    <li>• Request validation</li>
                    <li>• JWT middleware</li>
                    <li>• CORS config</li>
                  </ul>
                </div>

                <div className="p-4 bg-red-50 dark:bg-red-900/20 rounded-lg">
                  <h4 className="font-semibold text-slate-900 dark:text-white mb-2 flex items-center">
                    <Zap className="h-4 w-4 mr-2 text-red-500" />
                    Task Queue
                  </h4>
                  <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                    <li>• <code>celery_app.py</code></li>
                    <li>• Redis broker</li>
                    <li>• Async workers</li>
                    <li>• Redbeat scheduler</li>
                    <li>• Task retries</li>
                  </ul>
                </div>

                <div className="p-4 bg-green-50 dark:bg-green-900/20 rounded-lg">
                  <h4 className="font-semibold text-slate-900 dark:text-white mb-2 flex items-center">
                    <Shield className="h-4 w-4 mr-2 text-green-500" />
                    Security Engine
                  </h4>
                  <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                    <li>• <code>owasp_auditor.py</code></li>
                    <li>• 11 scan phases</li>
                    <li>• Scanners orchestration</li>
                    <li>• Tool execution</li>
                    <li>• Result parsing</li>
                  </ul>
                </div>

                <div className="p-4 bg-purple-50 dark:bg-purple-900/20 rounded-lg">
                  <h4 className="font-semibold text-slate-900 dark:text-white mb-2 flex items-center">
                    <Brain className="h-4 w-4 mr-2 text-purple-500" />
                    AI Layer
                  </h4>
                  <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                    <li>• <code>enhanced_ai_analyzer.py</code></li>
                    <li>• Self-Refine (Generate→Critique→Refine)</li>
                    <li>• 21+ models (GPT-5, Claude 4, Gemini)</li>
                    <li>• Token/cost tracking per scan</li>
                    <li>• Auto-detection new models</li>
                    <li>• Exploit generation & risk scoring</li>
                  </ul>
                </div>
              </div>

              <div className="mt-4 p-4 bg-slate-100 dark:bg-slate-900 rounded-lg">
                <h4 className="font-semibold text-slate-900 dark:text-white mb-3">Data Persistence</h4>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                  <div>
                    <div className="font-semibold text-blue-600 mb-1">MySQL</div>
                    <ul className="text-slate-600 dark:text-slate-400 space-y-1">
                      <li>• Users & auth</li>
                      <li>• Scan metadata</li>
                      <li>• Endpoints</li>
                      <li>• API keys (encrypted)</li>
                    </ul>
                  </div>
                  <div>
                    <div className="font-semibold text-red-600 mb-1">Redis</div>
                    <ul className="text-slate-600 dark:text-slate-400 space-y-1">
                      <li>• Task queue</li>
                      <li>• Progress cache</li>
                      <li>• Rate limits</li>
                      <li>• Beat schedule</li>
                    </ul>
                  </div>
                  <div>
                    <div className="font-semibold text-green-600 mb-1">File System</div>
                    <ul className="text-slate-600 dark:text-slate-400 space-y-1">
                      <li>• Scan results (JSON)</li>
                      <li>• PDF reports</li>
                      <li>• Tool outputs</li>
                      <li>• Logs</li>
                    </ul>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Security & Encryption */}
          <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-red-500">
            <CardHeader>
              <CardTitle className="flex items-center text-slate-900 dark:text-white">
                <Lock className="h-5 w-5 mr-2 text-red-500" />
                Security & Encryption
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <h4 className="font-semibold text-slate-900 dark:text-white mb-3">Authentication</h4>
                  <div className="space-y-2 text-sm">
                    <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
                      <div className="font-semibold text-blue-600 mb-1">JWT (JSON Web Tokens)</div>
                      <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                        <li>• Algorithm: <code>HS256</code></li>
                        <li>• Expiry: 30 days</li>
                        <li>• Payload: {'{user_id, email, role, exp}'}</li>
                        <li>• Secret: <code>NEXTAUTH_SECRET</code> env var</li>
                      </ul>
                    </div>
                    <div className="p-3 bg-cyan-50 dark:bg-cyan-900/20 rounded-lg">
                      <div className="font-semibold text-cyan-600 mb-1">Two-Factor Authentication (2FA)</div>
                      <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                        <li>• Protocol: <code>TOTP (RFC 6238)</code></li>
                        <li>• Time window: 30 seconds</li>
                        <li>• Compatible: Google/Microsoft Authenticator</li>
                        <li>• Secrets encrypted with Fernet</li>
                        <li>• Temporary tokens: 2-minute TTL in Redis</li>
                        <li>• Username or email login supported</li>
                      </ul>
                    </div>
                    <div className="p-3 bg-green-50 dark:bg-green-900/20 rounded-lg">
                      <div className="font-semibold text-green-600 mb-1">Password Hashing</div>
                      <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                        <li>• Library: <code>bcrypt</code></li>
                        <li>• Cost factor: 12</li>
                        <li>• Never stored in plain text</li>
                      </ul>
                    </div>
                  </div>
                </div>
                <div>
                  <h4 className="font-semibold text-slate-900 dark:text-white mb-3">Data Encryption</h4>
                  <div className="space-y-2 text-sm">
                    <div className="p-3 bg-purple-50 dark:bg-purple-900/20 rounded-lg">
                      <div className="font-semibold text-purple-600 mb-1">API Key Encryption</div>
                      <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                        <li>• Library: <code>cryptography.Fernet</code></li>
                        <li>• Symmetric encryption (AES-128)</li>
                        <li>• Key: <code>ENCRYPTION_KEY</code> env var</li>
                        <li>• Used for: OpenAI, Gemini, Claude keys</li>
                        <li>• Also encrypts: 2FA secrets</li>
                      </ul>
                    </div>
                    <div className="p-3 bg-orange-50 dark:bg-orange-900/20 rounded-lg">
                      <div className="font-semibold text-orange-600 mb-1">HTTPS/TLS</div>
                      <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                        <li>• Production: TLS 1.3 required</li>
                        <li>• Development: HTTP (localhost)</li>
                        <li>• Certificates: Let's Encrypt</li>
                      </ul>
                    </div>
                    <div className="p-3 bg-red-50 dark:bg-red-900/20 rounded-lg">
                      <div className="font-semibold text-red-600 mb-1">2FA Security Flow</div>
                      <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                        <li>1. Login with password → Check 2FA status</li>
                        <li>2. If enabled → Request TOTP code</li>
                        <li>3. Backend validates code → Generate temp token</li>
                        <li>4. Frontend uses token → Create NextAuth session</li>
                        <li>5. Token destroyed (one-time use)</li>
                      </ul>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

        </TabsContent>

        {/* Scan Workflow Tab */}
        <TabsContent value="workflow" className="space-y-6 mt-6">
          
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
                  { phase: '01', name: 'Reconnaissance', tools: 'nmap, httpx', color: 'bg-blue-600' },
                  { phase: '02', name: 'Vuln Scanning', tools: 'nikto, smart_crawler', color: 'bg-yellow-500' },
                  { phase: '03', name: 'Injection Testing', tools: 'sqlmap, ssti_scanner', color: 'bg-red-500' },
                  { phase: '04', name: 'Auth Testing', tools: 'brute_force, session', color: 'bg-red-600' },
                  { phase: '05', name: 'Directory Enum', tools: 'gobuster, ffuf', color: 'bg-orange-500' },
                  { phase: '06', name: 'CMS Detection', tools: 'wordpress_scanner', color: 'bg-purple-500' },
                  { phase: '07', name: 'API Testing', tools: 'graphql_scanner', color: 'bg-purple-600' },
                  { phase: '08', name: 'Advanced Tools', tools: 'xxe, nosql_scanner', color: 'bg-pink-500' },
                  { phase: '09', name: 'Nuclei Scan', tools: '9000+ templates', color: 'bg-green-500' },
                  { phase: '10', name: 'Active Testing', tools: 'form_analyzer, AI', color: 'bg-cyan-500' },
                  { phase: '11', name: 'AI Analysis', tools: '3-phase validation', color: 'bg-indigo-500' },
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
                <p className="font-bold text-slate-900 dark:text-white">AI 3-Phase Analysis</p>
                <p className="text-xs text-slate-600 dark:text-slate-400">Individual→Batch→Executive</p>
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

          {/* AI 3-Phase Analysis */}
          <Card className="dark:bg-slate-800 dark:border-slate-700 border-l-4 border-l-indigo-500">
            <CardHeader>
              <CardTitle className="flex items-center text-slate-900 dark:text-white">
                <Brain className="h-5 w-5 mr-2 text-indigo-500" />
                AI 3-Phase Analysis System
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-6">
                <div className="flex items-center justify-around flex-wrap gap-4">
                  <div className="text-center p-4">
                    <div className="w-16 h-16 mx-auto bg-blue-100 dark:bg-blue-900/30 rounded-full flex items-center justify-center mb-2">
                      <Search className="h-8 w-8 text-blue-600 dark:text-blue-400" />
                    </div>
                    <Badge className="mb-2 bg-blue-500">Phase 1</Badge>
                    <p className="font-bold text-slate-900 dark:text-white">Individual Validation</p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 max-w-[140px] mt-1">
                      Validate each vulnerability, generate exploits, infer missing types
                    </p>
                  </div>
                  <ArrowRight className="h-6 w-6 text-slate-400 hidden md:block" />
                  <div className="text-center p-4">
                    <div className="w-16 h-16 mx-auto bg-yellow-100 dark:bg-yellow-900/30 rounded-full flex items-center justify-center mb-2">
                      <Filter className="h-8 w-8 text-yellow-600 dark:text-yellow-400" />
                    </div>
                    <Badge className="mb-2 bg-yellow-500">Phase 2</Badge>
                    <p className="font-bold text-slate-900 dark:text-white">Batch Analysis</p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 max-w-[140px] mt-1">
                      Process remaining vulnerabilities, remove generic PoCs
                    </p>
                  </div>
                  <ArrowRight className="h-6 w-6 text-slate-400 hidden md:block" />
                  <div className="text-center p-4">
                    <div className="w-16 h-16 mx-auto bg-green-100 dark:bg-green-900/30 rounded-full flex items-center justify-center mb-2">
                      <Brain className="h-8 w-8 text-green-600 dark:text-green-400" />
                    </div>
                    <Badge className="mb-2 bg-green-500">Phase 3</Badge>
                    <p className="font-bold text-slate-900 dark:text-white">Executive Summary</p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 max-w-[140px] mt-1">
                      Risk score, CVSS, cross-validation, business impact
                    </p>
                  </div>
                </div>

                {/* Phase Details */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg border dark:border-blue-500">
                    <h4 className="font-semibold text-blue-600 mb-2">Phase 1 Features</h4>
                    <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                      <li>• Skip informational types (9 types)</li>
                      <li>• Type inference for unknowns</li>
                      <li>• Actionable exploit generation</li>
                      <li>• Filter generic curl -I commands</li>
                    </ul>
                  </div>
                  <div className="p-4 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg border dark:border-yellow-500">
                    <h4 className="font-semibold text-yellow-600 mb-2">Phase 2 Features</h4>
                    <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                      <li>• Batch processing (max 30)</li>
                      <li>• Token budget management</li>
                      <li>• Exploit quality validation</li>
                      <li>• Evidence merging</li>
                    </ul>
                  </div>
                  <div className="p-4 bg-green-50 dark:bg-green-900/20 rounded-lg border dark:border-green-500">
                    <h4 className="font-semibold text-green-600 mb-2">Phase 3 Intelligence</h4>
                    <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                      <li>• Risk score 0-100</li>
                      <li>• CVSS v3.1 scoring</li>
                      <li>• Contradiction detection</li>
                      <li>• Remediation priority</li>
                    </ul>
                  </div>
                </div>

                {/* Type Inference Examples */}
                <div className="p-4 bg-slate-100 dark:bg-slate-900 rounded-lg">
                  <h4 className="font-semibold text-slate-900 dark:text-white mb-3">Type Inference Patterns</h4>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                    <div className="flex items-center gap-2">
                      <code className="text-orange-600">"XSS and injection"</code>
                      <ArrowRight className="h-3 w-3 text-slate-400" />
                      <span className="text-slate-600 dark:text-slate-400">Missing CSP Header</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <code className="text-orange-600">"Forces HTTPS"</code>
                      <ArrowRight className="h-3 w-3 text-slate-400" />
                      <span className="text-slate-600 dark:text-slate-400">Missing HSTS Header</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <code className="text-orange-600">"MIME sniffing"</code>
                      <ArrowRight className="h-3 w-3 text-slate-400" />
                      <span className="text-slate-600 dark:text-slate-400">Missing X-Content-Type-Options</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <code className="text-orange-600">"Clickjacking"</code>
                      <ArrowRight className="h-3 w-3 text-slate-400" />
                      <span className="text-slate-600 dark:text-slate-400">Missing X-Frame-Options</span>
                    </div>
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
                      <td className="py-2 px-3"><code>nmap, httpx</code></td>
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

        </TabsContent>
      </Tabs>
    </div>
  )
}
