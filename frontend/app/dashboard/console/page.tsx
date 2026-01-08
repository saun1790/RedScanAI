'use client'

import { useState, useEffect, useRef } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Terminal, Send, Trash2, Info, Clock, CheckCircle, XCircle } from 'lucide-react'
import { toast } from 'sonner'

interface CommandResult {
  success: boolean
  output: string | any
  error: string | any
  execution_time: number
  command_executed: string
  timestamp: string
}

interface AvailableCommand {
  name: string
  description: string
  timeout: number
  max_args: number
}

export default function ConsolePage() {
  const [command, setCommand] = useState('')
  const [history, setHistory] = useState<CommandResult[]>([])
  const [isExecuting, setIsExecuting] = useState(false)
  const [availableCommands, setAvailableCommands] = useState<AvailableCommand[]>([])
  const [showCommands, setShowCommands] = useState(false)
  const terminalRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    loadAvailableCommands()
  }, [])

  const loadAvailableCommands = async () => {
    try {
      const response = await fetch('/api/console/commands')
      if (response.ok) {
        const data = await response.json()
        setAvailableCommands(data.commands || [])
      }
    } catch (error) {
      console.error('Error loading commands:', error)
    }
  }

  const executeCommand = async () => {
    if (!command.trim() || isExecuting) return

    const parts = command.trim().split(/\s+/)
    const cmd = parts[0]
    const args = parts.slice(1)

    // Handle 'help' command locally
    if (cmd.toLowerCase() === 'help') {
      const helpText = availableCommands
        .map(c => `  ${c.name.padEnd(15)} - ${c.description}`)
        .join('\n')
      
      setHistory(prev => [
        ...prev,
        {
          success: true,
          output: `Available commands:\n\n${helpText}\n\nBuilt-in commands:\n  help            - Show this help message\n  clear           - Clear terminal history\n\nUsage: <command> [arguments]\nExample: ping google.com`,
          error: '',
          execution_time: 0,
          command_executed: 'help',
          timestamp: new Date().toLocaleTimeString(),
        },
      ])
      setCommand('')
      setIsExecuting(false)
      
      // Scroll to bottom
      setTimeout(() => {
        if (terminalRef.current) {
          terminalRef.current.scrollTop = terminalRef.current.scrollHeight
        }
      }, 100)
      return
    }

    // Handle 'clear' command locally
    if (cmd.toLowerCase() === 'clear') {
      setHistory([])
      setCommand('')
      setIsExecuting(false)
      return
    }

    setIsExecuting(true)

    try {
      const response = await fetch('/api/console/execute', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          command: cmd,
          args: args,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Command execution failed')
      }

      setHistory(prev => [
        ...prev,
        {
          ...data,
          timestamp: new Date().toLocaleTimeString(),
        },
      ])

      setCommand('')
      
      // Scroll to bottom after adding new command
      setTimeout(() => {
        if (terminalRef.current) {
          terminalRef.current.scrollTop = terminalRef.current.scrollHeight
        }
      }, 100)
    } catch (error: any) {
      toast.error(error.message || 'Failed to execute command')
      setHistory(prev => [
        ...prev,
        {
          success: false,
          output: '',
          error: error.message || 'Command execution failed',
          execution_time: 0,
          command_executed: command,
          timestamp: new Date().toLocaleTimeString(),
        },
      ])
      
      // Scroll to bottom after adding error
      setTimeout(() => {
        if (terminalRef.current) {
          terminalRef.current.scrollTop = terminalRef.current.scrollHeight
        }
      }, 100)
    } finally {
      setIsExecuting(false)
      inputRef.current?.focus()
    }
  }

  const clearHistory = () => {
    setHistory([])
    toast.success('Console cleared')
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      executeCommand()
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Terminal className="h-8 w-8 text-purple-600 dark:text-green-500" />
            Console
          </h1>
          <p className="text-slate-600 dark:text-slate-400 mt-1">
            Execute security reconnaissance commands
          </p>
        </div>
        <Button
          variant="outline"
          onClick={() => setShowCommands(!showCommands)}
          className="gap-2"
        >
          <Info className="h-4 w-4" />
          {showCommands ? 'Hide' : 'Show'} Commands
        </Button>
      </div>

      {/* Available Commands - Colapsable */}
      {showCommands && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Info className="h-5 w-5" />
              Available Commands
            </CardTitle>
            <CardDescription>
              Click on a command to use it. All commands are whitelisted and rate-limited for security.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-2">
              {availableCommands.map((cmd) => (
                <Button
                  key={cmd.name}
                  variant="outline"
                  size="sm"
                  className="justify-start font-mono text-xs"
                  onClick={() => {
                    setCommand(cmd.name + ' ')
                    setShowCommands(false)
                  }}
                >
                  <Terminal className="h-3 w-3 mr-2" />
                  {cmd.name}
                </Button>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Terminal */}
      <Card className="bg-slate-950 border-slate-800">
        <CardContent className="p-0">
          {/* Output Area */}
          <div
            ref={terminalRef}
            className="h-[calc(100vh-320px)] min-h-[400px] overflow-y-auto p-4 font-mono text-sm space-y-4"
          >
            {history.length === 0 ? (
              <div className="text-slate-500 flex flex-col items-center justify-center h-full">
                <Terminal className="h-16 w-16 mb-4 opacity-50" />
                <p>No commands executed yet</p>
                <p className="text-xs mt-2">Type a command below to get started</p>
              </div>
            ) : (
              history.map((result, index) => (
                <div key={index} className="space-y-2">
                  {/* Command Header */}
                  <div className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <span className="text-blue-400">$</span>
                      <span className="text-green-400 font-semibold">
                        {result.command_executed}
                      </span>
                    </div>
                    <div className="flex items-center gap-3 text-slate-500">
                      <span className="flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        {result.execution_time}s
                      </span>
                      <span>{result.timestamp}</span>
                      {result.success ? (
                        <CheckCircle className="h-4 w-4 text-green-500" />
                      ) : (
                        <XCircle className="h-4 w-4 text-red-500" />
                      )}
                    </div>
                  </div>

                  {/* Output */}
                  {result.output && (
                    <pre className="text-slate-300 whitespace-pre-wrap break-words">
                      {typeof result.output === 'string' 
                        ? result.output 
                        : JSON.stringify(result.output, null, 2)}
                    </pre>
                  )}

                  {/* Error */}
                  {result.error && (
                    <pre className="text-red-400 whitespace-pre-wrap break-words">
                      {typeof result.error === 'string' 
                        ? result.error 
                        : JSON.stringify(result.error, null, 2)}
                    </pre>
                  )}

                  {/* Separator */}
                  {index < history.length - 1 && (
                    <div className="border-t border-slate-800 my-4" />
                  )}
                </div>
              ))
            )}
          </div>

          {/* Input Area */}
          <div className="border-t border-slate-800 p-4">
            <div className="flex gap-2">
              <div className="flex-1 flex items-center gap-2 bg-slate-900 rounded-lg px-3 py-2 border border-slate-700 focus-within:border-blue-500 transition-colors">
                <span className="text-blue-400 font-mono text-sm">$</span>
                <Input
                  ref={inputRef}
                  type="text"
                  value={command}
                  onChange={(e) => setCommand(e.target.value)}
                  onKeyPress={handleKeyPress}
                  placeholder="ping google.com -c 4"
                  disabled={isExecuting}
                  autoFocus
                  className="flex-1 bg-transparent border-0 focus-visible:ring-0 focus-visible:ring-offset-0 font-mono text-sm text-green-400 placeholder:text-slate-600"
                />
              </div>
              <Button
                onClick={executeCommand}
                disabled={!command.trim() || isExecuting}
                className="bg-blue-600 hover:bg-blue-700"
              >
                {isExecuting ? (
                  <>
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2" />
                    Executing...
                  </>
                ) : (
                  <>
                    <Send className="h-4 w-4 mr-2" />
                    Execute
                  </>
                )}
              </Button>
              <Button
                onClick={clearHistory}
                variant="outline"
                disabled={history.length === 0}
                className="border-slate-700"
              >
                <Trash2 className="h-4 w-4" />
              </Button>
            </div>
            <p className="text-xs text-slate-500 mt-2">
              Press Enter to execute • Press Shift+Enter for new line
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Help Section */}
      <Card>
        <CardHeader>
          <CardTitle>Quick Examples</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Column 1 */}
            <div className="space-y-2 font-mono text-sm">
              <div className="flex items-start gap-2">
                <span className="text-blue-600 dark:text-blue-400">$</span>
                <div>
                  <span className="text-green-600 dark:text-green-400">ping google.com</span>
                  <span className="text-slate-600 dark:text-slate-400 ml-2">- Test connectivity</span>
                </div>
              </div>
              <div className="flex items-start gap-2">
                <span className="text-blue-600 dark:text-blue-400">$</span>
                <div>
                  <span className="text-green-600 dark:text-green-400">nslookup example.com</span>
                  <span className="text-slate-600 dark:text-slate-400 ml-2">- DNS lookup</span>
                </div>
              </div>
              <div className="flex items-start gap-2">
                <span className="text-blue-600 dark:text-blue-400">$</span>
                <div>
                  <span className="text-green-600 dark:text-green-400">dig example.com +short</span>
                  <span className="text-slate-600 dark:text-slate-400 ml-2">- Quick DNS query</span>
                </div>
              </div>
              <div className="flex items-start gap-2">
                <span className="text-blue-600 dark:text-blue-400">$</span>
                <div>
                  <span className="text-green-600 dark:text-green-400">whois example.com</span>
                  <span className="text-slate-600 dark:text-slate-400 ml-2">- Domain info</span>
                </div>
              </div>
            </div>
            
            {/* Column 2 */}
            <div className="space-y-2 font-mono text-sm">
              <div className="flex items-start gap-2">
                <span className="text-blue-600 dark:text-blue-400">$</span>
                <div>
                  <span className="text-green-600 dark:text-green-400">curl -I https://example.com</span>
                  <span className="text-slate-600 dark:text-slate-400 ml-2">- Get HTTP headers</span>
                </div>
              </div>
              <div className="flex items-start gap-2">
                <span className="text-blue-600 dark:text-blue-400">$</span>
                <div>
                  <span className="text-green-600 dark:text-green-400">traceroute google.com</span>
                  <span className="text-slate-600 dark:text-slate-400 ml-2">- Trace route</span>
                </div>
              </div>
              <div className="flex items-start gap-2">
                <span className="text-blue-600 dark:text-blue-400">$</span>
                <div>
                  <span className="text-green-600 dark:text-green-400">host example.com</span>
                  <span className="text-slate-600 dark:text-slate-400 ml-2">- Simple DNS lookup</span>
                </div>
              </div>
              <div className="flex items-start gap-2">
                <span className="text-blue-600 dark:text-blue-400">$</span>
                <div>
                  <span className="text-green-600 dark:text-green-400">telnet example.com 80</span>
                  <span className="text-slate-600 dark:text-slate-400 ml-2">- Test port</span>
                </div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
