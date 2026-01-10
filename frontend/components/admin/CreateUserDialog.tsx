'use client'

import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Switch } from '@/components/ui/switch'
import { UserPlus, AlertCircle, CheckCircle } from 'lucide-react'
import { getRoleDisplayName } from '@/lib/roles'

interface CreateUserDialogProps {
  onUserCreated?: () => void
}

export function CreateUserDialog({ onUserCreated }: CreateUserDialogProps) {
  const [open, setOpen] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)

  // Form fields
  const [name, setName] = useState('')
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState('USER')
  const [organization, setOrganization] = useState('')
  const [canUseAI, setCanUseAI] = useState(true)
  const [maxScansPerDay, setMaxScansPerDay] = useState(10)
  const [aiKeySource, setAiKeySource] = useState('organization')

  const resetForm = () => {
    setName('')
    setUsername('')
    setEmail('')
    setPassword('')
    setRole('USER')
    setOrganization('')
    setCanUseAI(true)
    setMaxScansPerDay(10)
    setAiKeySource('organization')
    setError('')
    setSuccess(false)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setSuccess(false)
    setLoading(true)

    try {
      const response = await fetch('/api/admin/users', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: name || null,
          username: username || null,
          email,
          password,
          role,
          organization: organization || null,
          canUseAI,
          maxScansPerDay: parseInt(maxScansPerDay.toString()) || 10,
          aiKeySource,
        })
      })

      const data = await response.json()

      if (response.ok) {
        setSuccess(true)
        setTimeout(() => {
          setOpen(false)
          resetForm()
          onUserCreated?.()
        }, 1500)
      } else {
        setError(data.error || 'Failed to create user')
      }
    } catch (error) {
      console.error('Failed to create user:', error)
      setError('Failed to create user')
    } finally {
      setLoading(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={(isOpen) => {
      setOpen(isOpen)
      if (!isOpen) {
        resetForm()
      }
    }}>
      <DialogTrigger asChild>
        <Button className="bg-purple-600 hover:bg-purple-700">
          <UserPlus className="h-4 w-4 mr-2" />
          Add User
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-[500px] max-h-[90vh] overflow-y-auto dark:bg-slate-900">
        <DialogHeader>
          <DialogTitle className="dark:text-white">Create New User</DialogTitle>
          <DialogDescription className="dark:text-slate-400">
            Add a new user to the system. An email will be sent with login credentials.
          </DialogDescription>
        </DialogHeader>

        {/* Success Message */}
        {success && (
          <div className="flex items-center gap-3 p-3 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg text-green-700 dark:text-green-400">
            <CheckCircle className="h-5 w-5" />
            <p className="text-sm font-medium">User created successfully!</p>
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="flex items-center gap-3 p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg text-red-700 dark:text-red-400">
            <AlertCircle className="h-5 w-5" />
            <p className="text-sm">{error}</p>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="email" className="dark:text-slate-200">Email *</Label>
            <Input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="user@example.com"
              required
              className="dark:bg-slate-800 dark:border-slate-700 dark:text-white"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="name" className="dark:text-slate-200">Full Name</Label>
            <Input
              id="name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="John Doe"
              className="dark:bg-slate-800 dark:border-slate-700 dark:text-white"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="username" className="dark:text-slate-200">Username</Label>
            <Input
              id="username"
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="johndoe"
              className="dark:bg-slate-800 dark:border-slate-700 dark:text-white"
            />
            <p className="text-xs text-slate-500 dark:text-slate-400">Optional. Can be used to login instead of email.</p>
          </div>

          <div className="space-y-2">
            <Label htmlFor="password" className="dark:text-slate-200">Password *</Label>
            <Input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 8 characters"
              required
              minLength={8}
              className="dark:bg-slate-800 dark:border-slate-700 dark:text-white"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="role" className="dark:text-slate-200">Role</Label>
            <Select value={role} onValueChange={setRole}>
              <SelectTrigger id="role" className="dark:bg-slate-800 dark:border-slate-700 dark:text-white">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="dark:bg-slate-800 dark:border-slate-700">
                <SelectItem value="SUPER_ADMIN" className="dark:text-white dark:focus:bg-slate-700">
                  {getRoleDisplayName('SUPER_ADMIN')}
                </SelectItem>
                <SelectItem value="ADMIN" className="dark:text-white dark:focus:bg-slate-700">
                  {getRoleDisplayName('ADMIN')}
                </SelectItem>
                <SelectItem value="USER" className="dark:text-white dark:focus:bg-slate-700">
                  {getRoleDisplayName('USER')}
                </SelectItem>
                <SelectItem value="VIEWER" className="dark:text-white dark:focus:bg-slate-700">
                  {getRoleDisplayName('VIEWER')}
                </SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="organization" className="dark:text-slate-200">Organization</Label>
            <Input
              id="organization"
              type="text"
              value={organization}
              onChange={(e) => setOrganization(e.target.value)}
              placeholder="Company or team name"
              className="dark:bg-slate-800 dark:border-slate-700 dark:text-white"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="maxScans" className="dark:text-slate-200">Max Scans Per Day</Label>
            <Input
              id="maxScans"
              type="number"
              value={maxScansPerDay}
              onChange={(e) => setMaxScansPerDay(parseInt(e.target.value) || 0)}
              min="-1"
              max="1000"
              className="dark:bg-slate-800 dark:border-slate-700 dark:text-white"
            />
            <p className="text-xs text-slate-500 dark:text-slate-400">Set to -1 for unlimited</p>
          </div>

          <div className="flex items-center justify-between pt-2 pb-2 border-t dark:border-slate-700">
            <div className="space-y-0.5">
              <Label htmlFor="canUseAI" className="dark:text-slate-200">AI Access</Label>
              <p className="text-sm text-slate-500 dark:text-slate-400">
                Allow AI-powered vulnerability analysis
              </p>
            </div>
            <Switch
              id="canUseAI"
              checked={canUseAI}
              onCheckedChange={setCanUseAI}
            />
          </div>

          {canUseAI && (
            <div className="space-y-2 pl-2 border-l-2 border-purple-500 ml-2">
              <Label htmlFor="aiKeySource" className="dark:text-slate-200">AI API Key Source</Label>
              <Select value={aiKeySource} onValueChange={setAiKeySource}>
                <SelectTrigger id="aiKeySource" className="dark:bg-slate-800 dark:border-slate-700 dark:text-white">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="dark:bg-slate-800 dark:border-slate-700">
                  <SelectItem value="organization" className="dark:text-white dark:focus:bg-slate-700">
                    Organization (Global Keys)
                  </SelectItem>
                  <SelectItem value="own" className="dark:text-white dark:focus:bg-slate-700">
                    User&apos;s Own Keys
                  </SelectItem>
                </SelectContent>
              </Select>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {aiKeySource === 'organization' 
                  ? 'Uses global API keys configured in server environment'
                  : 'User must configure their own API keys in Settings'}
              </p>
            </div>
          )}

          <DialogFooter className="pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => setOpen(false)}
              disabled={loading}
              className="dark:border-slate-700 dark:hover:bg-slate-800"
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={loading || success}
              className="bg-purple-600 hover:bg-purple-700 dark:bg-purple-600 dark:hover:bg-purple-700"
            >
              {loading ? 'Creating...' : 'Create User'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
