'use client'

import { useState, useEffect } from 'react'
import { useSession } from 'next-auth/react'
import { useRouter, useParams } from 'next/navigation'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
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
import { Switch } from '@/components/ui/switch'
import { ArrowLeft, Save, Shield, AlertCircle } from 'lucide-react'
import Link from 'next/link'
import { UserRole, getRoleDisplayName } from '@/lib/roles'

interface User {
  id: string
  name: string | null
  username: string | null
  email: string
  role: string
  organization: string | null
  isActive: boolean
  canUseAI: boolean
  aiKeySource?: string
  maxScansPerDay: number
  createdAt: string
  _count?: {
    scans: number
  }
}

export default function EditUserPage() {
  const { data: session, status } = useSession()
  const router = useRouter()
  const params = useParams()
  const userId = params?.id as string

  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)

  // Form fields
  const [name, setName] = useState('')
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [role, setRole] = useState('USER')
  const [organization, setOrganization] = useState('')
  const [isActive, setIsActive] = useState(true)
  const [canUseAI, setCanUseAI] = useState(true)
  const [aiKeySource, setAiKeySource] = useState('organization')
  const [maxScansPerDay, setMaxScansPerDay] = useState(0)

  // Check authorization
  useEffect(() => {
    if (status === 'unauthenticated') {
      router.push('/auth/login')
    } else if (status === 'authenticated') {
      // Only SUPER_ADMIN can edit users
      if (session?.user?.role !== 'SUPER_ADMIN') {
        router.push('/dashboard')
      }
    }
  }, [status, session, router])

  // Load user
  useEffect(() => {
    if (status === 'authenticated' && userId) {
      loadUser()
    }
  }, [status, userId])

  const loadUser = async () => {
    try {
      const response = await fetch(`/api/admin/users/${userId}`)
      if (response.ok) {
        const data = await response.json()
        setUser(data)

        // Populate form
        setName(data.name || '')
        setUsername(data.username || '')
        setEmail(data.email)
        setRole(data.role)
        setOrganization(data.organization || '')
        setIsActive(data.isActive)
        setCanUseAI(data.canUseAI)
        setAiKeySource(data.aiKeySource || 'organization')
        setMaxScansPerDay(data.maxScansPerDay ?? 0)
      } else {
        setError('Failed to load user')
      }
    } catch (error) {
      console.error('Failed to load user:', error)
      setError('Failed to load user')
    } finally {
      setLoading(false)
    }
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setSuccess(false)
    setSaving(true)

    try {
      const response = await fetch(`/api/admin/users/${userId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: name || null,
          username: username || null,
          role,
          organization: organization || null,
          isActive,
          canUseAI,
          aiKeySource,
          maxScansPerDay: parseInt(maxScansPerDay.toString()) || 0,
        })
      })

      if (response.ok) {
        setSuccess(true)
        setTimeout(() => {
          router.push('/dashboard/users')
        }, 1500)
      } else {
        const data = await response.json()
        setError(data.error || 'Failed to update user')
      }
    } catch (error) {
      console.error('Failed to update user:', error)
      setError('Failed to update user')
    } finally {
      setSaving(false)
    }
  }

  if (status === 'loading' || loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <Shield className="h-12 w-12 animate-pulse mx-auto text-purple-600" />
          <p className="mt-4 text-slate-600">Loading user...</p>
        </div>
      </div>
    )
  }

  if (error && !user) {
    return (
      <div className="max-w-4xl mx-auto p-6">
        <Card className="border-red-200">
          <CardContent className="pt-6">
            <div className="flex items-center gap-3 text-red-700">
              <AlertCircle className="h-5 w-5" />
              <p>{error}</p>
            </div>
            <Button
              className="mt-4"
              onClick={() => router.push('/dashboard/users')}
            >
              Back to Users
            </Button>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto p-6">
      {/* Header */}
      <div className="mb-6">
        <Link
          href="/dashboard/users"
          className="inline-flex items-center text-sm text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white mb-4"
        >
          <ArrowLeft className="h-4 w-4 mr-1" />
          Back to Users
        </Link>
        <div>
          <h1 className="text-3xl font-bold text-slate-900 dark:text-white">Edit User</h1>
          <p className="text-slate-600 dark:text-slate-400 mt-1">
            Update user information, role, and permissions
          </p>
        </div>
      </div>

      {/* Success Message */}
      {success && (
        <Card className="mb-6 border-green-200 bg-green-50">
          <CardContent className="pt-6">
            <div className="flex items-center gap-3 text-green-700">
              <Shield className="h-5 w-5" />
              <p className="font-medium">User updated successfully! Redirecting...</p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Error Message */}
      {error && (
        <Card className="mb-6 border-red-200 bg-red-50">
          <CardContent className="pt-6">
            <div className="flex items-center gap-3 text-red-700">
              <AlertCircle className="h-5 w-5" />
              <p>{error}</p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* User Info Card */}
      {user && (
        <Card className="mb-6 bg-slate-50 dark:bg-slate-900/50">
          <CardContent className="pt-6">
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <p className="text-slate-600 dark:text-slate-400">User ID</p>
                <p className="font-mono text-xs text-slate-900 dark:text-slate-200">{user.id}</p>
              </div>
              <div>
                <p className="text-slate-600 dark:text-slate-400">Created</p>
                <p className="text-slate-900 dark:text-slate-200">{new Date(user.createdAt).toLocaleDateString()}</p>
              </div>
              <div>
                <p className="text-slate-600 dark:text-slate-400">Total Scans</p>
                <p className="text-slate-900 dark:text-slate-200">{user._count?.scans || 0}</p>
              </div>
              <div>
                <p className="text-slate-600 dark:text-slate-400">Current Status</p>
                <p className={user.isActive ? 'text-green-700 dark:text-green-500' : 'text-red-700 dark:text-red-500'}>
                  {user.isActive ? 'Active' : 'Inactive'}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Edit Form */}
      <Card>
        <CardHeader>
          <CardTitle>User Information</CardTitle>
          <CardDescription>
            Update the user's details and permissions
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSave} className="space-y-6">
            {/* Email (Read-only) */}
            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                value={email}
                disabled
                className="bg-slate-100 dark:bg-slate-800 dark:text-slate-400"
              />
              <p className="text-xs text-slate-500 dark:text-slate-400">Email cannot be changed</p>
            </div>

            {/* Name */}
            <div className="space-y-2">
              <Label htmlFor="name">Full Name</Label>
              <Input
                id="name"
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Enter full name"
              />
            </div>

            {/* Username */}
            <div className="space-y-2">
              <Label htmlFor="username">Username</Label>
              <Input
                id="username"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Enter username (optional)"
                className="dark:bg-slate-800 dark:text-white"
              />
              <p className="text-xs text-slate-500 dark:text-slate-400">Can be used to login instead of email</p>
            </div>

            {/* Role (SUPER_ADMIN only) */}
            <div className="space-y-2">
              <Label htmlFor="role">Role</Label>
              <Select
                value={role}
                onValueChange={setRole}
                disabled={session?.user?.role !== 'SUPER_ADMIN'}
              >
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
              {session?.user?.role !== 'SUPER_ADMIN' && (
                <p className="text-xs text-slate-500 dark:text-slate-400">Only Super Admins can change roles</p>
              )}
            </div>

            {/* Organization */}
            <div className="space-y-2">
              <Label htmlFor="organization">Organization</Label>
              <Input
                id="organization"
                type="text"
                value={organization}
                onChange={(e) => setOrganization(e.target.value)}
                placeholder="Enter organization name"
              />
            </div>

            {/* Max Scans Per Month */}
            <div className="space-y-2">
              <Label htmlFor="maxScans">Max Scans Per Month</Label>
              <Input
                id="maxScans"
                type="number"
                value={maxScansPerDay}
                onChange={(e) => setMaxScansPerDay(parseInt(e.target.value) || 0)}
                min="-1"
                max="1000"
              />
              <p className="text-xs text-slate-500 dark:text-slate-400">Set to -1 for unlimited scans</p>
            </div>

            {/* Switches */}
            <div className="space-y-4 pt-4 border-t dark:border-slate-700">
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label htmlFor="isActive">Account Status</Label>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Inactive users cannot login
                  </p>
                </div>
                <Switch
                  id="isActive"
                  checked={isActive}
                  onCheckedChange={setIsActive}
                />
              </div>

              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label htmlFor="canUseAI">AI Access</Label>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Allow user to use AI-powered analysis
                  </p>
                </div>
                <Switch
                  id="canUseAI"
                  checked={canUseAI}
                  onCheckedChange={setCanUseAI}
                />
              </div>

              {canUseAI && (
                <div className="space-y-2 pl-4 border-l-2 border-purple-500 ml-2">
                  <Label htmlFor="aiKeySource">AI API Key Source</Label>
                  <Select value={aiKeySource} onValueChange={setAiKeySource}>
                    <SelectTrigger id="aiKeySource">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="organization">
                        Organization (Global Keys)
                      </SelectItem>
                      <SelectItem value="own">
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
            </div>

            {/* Actions */}
            <div className="flex gap-3 pt-6 border-t dark:border-slate-700">
              <Button
                type="submit"
                disabled={saving}
                className="bg-purple-600 hover:bg-purple-700 dark:bg-purple-600 dark:hover:bg-purple-700"
              >
                <Save className="h-4 w-4 mr-2" />
                {saving ? 'Saving...' : 'Save Changes'}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => router.push('/dashboard/users')}
                disabled={saving}
              >
                Cancel
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
