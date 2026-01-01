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
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState('USER')
  const [organization, setOrganization] = useState('')
  const [canUseAI, setCanUseAI] = useState(true)
  const [aiAnalysisEnabled, setAiAnalysisEnabled] = useState(true)
  const [maxScansPerDay, setMaxScansPerDay] = useState(10)

  const resetForm = () => {
    setName('')
    setEmail('')
    setPassword('')
    setRole('USER')
    setOrganization('')
    setCanUseAI(true)
    setAiAnalysisEnabled(true)
    setMaxScansPerDay(10)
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
          email,
          password,
          role,
          organization: organization || null,
          aiAnalysisEnabled,
          canUseAI,
          maxScansPerDay: parseInt(maxScansPerDay.toString()) || 10,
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
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>Create New User</DialogTitle>
          <DialogDescription>
            Add a new user to the system. An email will be sent with login credentials.
          </DialogDescription>
        </DialogHeader>

        {/* Success Message */}
        {success && (
          <div className="flex items-center gap-3 p-3 bg-green-50 border border-green-200 rounded-lg text-green-700">
            <CheckCircle className="h-5 w-5" />
            <p className="text-sm font-medium">User created successfully!</p>
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="flex items-center gap-3 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700">
            <AlertCircle className="h-5 w-5" />
            <p className="text-sm">{error}</p>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="email">Email *</Label>
            <Input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="user@example.com"
              required
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="name">Full Name</Label>
            <Input
              id="name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="John Doe"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="password">Password *</Label>
            <Input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 8 characters"
              required
              minLength={8}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="role">Role</Label>
            <Select value={role} onValueChange={setRole}>
              <SelectTrigger id="role">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="SUPER_ADMIN">
                  {getRoleDisplayName('SUPER_ADMIN')}
                </SelectItem>
                <SelectItem value="ADMIN">
                  {getRoleDisplayName('ADMIN')}
                </SelectItem>
                <SelectItem value="USER">
                  {getRoleDisplayName('USER')}
                </SelectItem>
                <SelectItem value="VIEWER">
                  {getRoleDisplayName('VIEWER')}
                </SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="organization">Organization</Label>
            <Input
              id="organization"
              type="text"
              value={organization}
              onChange={(e) => setOrganization(e.target.value)}
              placeholder="Company or team name"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="maxScans">Max Scans Per Day</Label>
            <Input
              id="maxScans"
              type="number"
              value={maxScansPerDay}
              onChange={(e) => setMaxScansPerDay(parseInt(e.target.value) || 0)}
              min="-1"
              max="1000"
            />
            <p className="text-xs text-slate-500">Set to -1 for unlimited</p>
          </div>

          <div className="flex items-center justify-between pt-2">
            <div className="space-y-0.5">
              <Label htmlFor="canUseAI">AI Access</Label>
              <p className="text-sm text-slate-500">
                Allow AI-powered analysis
              </p>
            </div>
            <Switch
              id="canUseAI"
              checked={canUseAI}
              onCheckedChange={setCanUseAI}
            />
          </div>

          <div className="flex items-center justify-between pt-2">
            <div className="space-y-0.5">
              <Label htmlFor="aiAnalysisEnabled">AI Analysis Enabled</Label>
              <p className="text-sm text-slate-500">
                Enable AI analysis for this user
              </p>
            </div>
            <Switch
              id="aiAnalysisEnabled"
              checked={aiAnalysisEnabled}
              onCheckedChange={setAiAnalysisEnabled}
            />
          </div>

          <DialogFooter className="pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => setOpen(false)}
              disabled={loading}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={loading || success}
              className="bg-purple-600 hover:bg-purple-700"
            >
              {loading ? 'Creating...' : 'Create User'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
