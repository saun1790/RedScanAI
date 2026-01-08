'use client'

import { useState, useEffect, useRef } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Terminal, Send, Trash2, Info, Clock, CheckCircle, XCircle } from 'lucide-react'
import { toast } from 'sonner'

interface CommandResult {
  success: boolean
  output: string
  error: string
  execution_time: float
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
  const terminalRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    loadAvailableCommands()
    // Focus input on load
    inputRef.current?.focus()
  }, [])

  useEffect(() => {
    // Auto-scroll to bottom when new output
    if (terminalRef.current) {
      terminalRef.current.scrollTop = terminalRef.current.scrollHeight
    }
  }, [history])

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
    <div className="container mx-auto p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-2">
            <Terminal className="h-8 w-8" />
            Security Console
          </h1>
          <p className="text-muted-foreground mt-1">
            Execute security reconnaissance commands
          </p>
        </div>
      </div>

      {/* Available Commands */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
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
                className="justify-start font-mono text-sm"
                onClick={() => setCommand(cmd.name + ' ')}
              >
                <Terminal className="h-3 w-3 mr-2" />
                {cmd.name}
              </Button>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Terminal */}
      <Card className="bg-slate-950 border-slate-800">
        <CardContent className="p-0">
          {/* Output Area */}
          <div
            ref={terminalRef}
            className="h-[500px] overflow-y-auto p-4 font-mono text-sm space-y-4"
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
                      {result.output}
                    </pre>
                  )}

                  {/* Error */}
                  {result.error && (
                    <pre className="text-red-400 whitespace-pre-wrap break-words">
                      {result.error}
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
          <div className="space-y-2 font-mono text-sm">
            <div className="flex items-start gap-2">
              <span className="text-blue-400">$</span>
              <div>
                <span className="text-green-400">ping google.com -c 4</span>
                <span className="text-slate-500 ml-2">- Test connectivity</span>
              </div>
            </div>
            <div className="flex items-start gap-2">
              <span className="text-blue-400">$</span>
              <div>
                <span className="text-green-400">nslookup example.com</span>
                <span className="text-slate-500 ml-2">- DNS lookup</span>
              </div>
            </div>
            <div className="flex items-start gap-2">
              <span className="text-blue-400">$</span>
              <div>
                <span className="text-green-400">dig example.com +short</span>
                <span className="text-slate-500 ml-2">- Quick DNS query</span>
              </div>
            </div>
            <div className="flex items-start gap-2">
              <span className="text-blue-400">$</span>
              <div>
                <span className="text-green-400">whois example.com</span>
                <span className="text-slate-500 ml-2">- Domain registration info</span>
              </div>
            </div>
            <div className="flex items-start gap-2">
              <span className="text-blue-400">$</span>
              <div>
                <span className="text-green-400">curl -I https://example.com</span>
                <span className="text-slate-500 ml-2">- Get HTTP headers</span>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
