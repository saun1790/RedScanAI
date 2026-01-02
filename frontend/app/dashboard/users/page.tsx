'use client'

import { useState, useEffect } from 'react'
import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { toast } from 'sonner'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Shield, Edit, Trash2, CheckCircle, XCircle, ArrowLeft, ShieldCheck, ShieldOff, AlertTriangle } from 'lucide-react'
import Link from 'next/link'
import { UserRole, getRoleDisplayName, getRoleBadgeColor } from '@/lib/roles'
import { CreateUserDialog } from '@/components/admin/CreateUserDialog'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'

interface User {
  id: string
  name: string | null
  username: string | null
  email: string
  role: string
  organization: string | null
  isActive: boolean
  canUseAI: boolean
  maxScansPerDay: number
  twoFactorEnabled?: boolean
  createdAt: string
  _count?: {
    scans: number
  }
}

export default function UsersAdminPage() {
  const { data: session, status } = useSession()
  const router = useRouter()
  const [users, setUsers] = useState<User[]>([])
  const [reset2FADialog, setReset2FADialog] = useState<{ open: boolean; userId: string; userEmail: string }>({ open: false, userId: '', userEmail: '' })
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('')
  const [roleFilter, setRoleFilter] = useState('all')

  // Check authorization
  useEffect(() => {
    if (status === 'unauthenticated') {
      router.push('/auth/login')
    } else if (status === 'authenticated') {
      // Only SUPER_ADMIN can access user management
      if (session?.user?.role !== 'SUPER_ADMIN') {
        router.push('/dashboard')
      }
    }
  }, [status, session, router])

  // Load users
  useEffect(() => {
    if (status === 'authenticated') {
      loadUsers()
    }
  }, [status])

  const loadUsers = async () => {
    try {
      const response = await fetch('/api/admin/users')
      if (response.ok) {
        const data = await response.json()
        setUsers(data)
      }
    } catch (error) {
      console.error('Failed to load users:', error)
    } finally {
      setLoading(false)
    }
  }

  const toggleUserStatus = async (userId: string, currentStatus: boolean) => {
    try {
      const response = await fetch(`/api/admin/users/${userId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ isActive: !currentStatus })
      })

      if (response.ok) {
        loadUsers()
      }
    } catch (error) {
      console.error('Failed to toggle user status:', error)
    }
  }

  const open2FAResetDialog = (userId: string, userEmail: string) => {
    setReset2FADialog({ open: true, userId, userEmail })
  }

  const confirmReset2FA = async () => {
    try {
      const response = await fetch(`/api/admin/users/${reset2FADialog.userId}/reset-2fa`, {
        method: 'POST',
      })

      if (response.ok) {
        toast.success('2FA reset successfully')
        loadUsers()
        setReset2FADialog({ open: false, userId: '', userEmail: '' })
      } else {
        const error = await response.json()
        toast.error(error.message || 'Failed to reset 2FA')
      }
    } catch (error) {
      console.error('Failed to reset 2FA:', error)
      toast.error('Failed to reset 2FA')
    }
  }

  const deleteUser = async (userId: string) => {
    const user = users.find(u => u.id === userId)

    toast(
      `Delete user ${user?.name || user?.email}?`,
      {
        description: 'This action cannot be undone.',
        action: {
          label: 'Delete',
          onClick: () => {
            toast.promise(
              async () => {
                const response = await fetch(`/api/admin/users/${userId}`, {
                  method: 'DELETE'
                })
                if (!response.ok) {
                  throw new Error('Failed to delete user')
                }
                await loadUsers()
                return true
              },
              {
                loading: 'Deleting user...',
                success: 'User deleted successfully',
                error: 'Failed to delete user',
              }
            )
          },
        },
        cancel: {
          label: 'Cancel',
          onClick: () => {}
        }
      }
    )
  }

  const filteredUsers = users.filter(user => {
    const matchesSearch = user.name?.toLowerCase().includes(filter.toLowerCase()) ||
                         user.email.toLowerCase().includes(filter.toLowerCase()) ||
                         user.username?.toLowerCase().includes(filter.toLowerCase())
    const matchesRole = roleFilter === 'all' || user.role === roleFilter
    return matchesSearch && matchesRole
  })

  if (status === 'loading' || loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <Shield className="h-12 w-12 animate-pulse mx-auto text-purple-600" />
          <p className="mt-4 text-slate-600">Loading...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto">
      {/* Header */}
      <div className="mb-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-slate-900 dark:text-white">User Management</h1>
            <p className="text-slate-600 dark:text-slate-400 mt-1">
              Manage users, roles, and permissions
            </p>
          </div>
          <CreateUserDialog onUserCreated={loadUsers} />
        </div>
      </div>

      {/* Filters */}
      <Card className="mb-6">
        <CardContent className="pt-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <Label htmlFor="search">Search</Label>
              <Input
                id="search"
                placeholder="Search by name, username or email..."
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor="roleFilter">Filter by Role</Label>
              <Select value={roleFilter} onValueChange={setRoleFilter}>
                <SelectTrigger id="roleFilter">
                  <SelectValue placeholder="All roles" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Roles</SelectItem>
                  <SelectItem value="SUPER_ADMIN">Super Admin</SelectItem>
                  <SelectItem value="ADMIN">Admin</SelectItem>
                  <SelectItem value="USER">User</SelectItem>
                  <SelectItem value="VIEWER">Viewer</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Users Table */}
      <Card>
        <CardHeader>
          <CardTitle>Users ({filteredUsers.length})</CardTitle>
          <CardDescription>
            {session?.user?.role === 'SUPER_ADMIN'
              ? 'All users in the system'
              : 'Users in your organization'}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>User</TableHead>
                <TableHead>Role</TableHead>
                <TableHead>Organization</TableHead>
                <TableHead>Scans</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>AI Access</TableHead>
                <TableHead>2FA</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredUsers.map((user) => (
                <TableRow key={user.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50 border-b border-slate-200 dark:border-slate-700 dark:hover:border-green-500/50 transition-colors">
                  <TableCell>
                    <div>
                      <div className="font-medium dark:text-white">{user.name || 'N/A'}</div>
                      {user.username && (
                        <div className="text-xs text-purple-600 dark:text-purple-400 font-mono">@{user.username}</div>
                      )}
                      <div className="text-sm text-slate-500 dark:text-slate-400">{user.email}</div>
                    </div>
                  </TableCell>
                  <TableCell>
                    <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium border ${getRoleBadgeColor(user.role as any)}`}>
                      {getRoleDisplayName(user.role as any)}
                    </span>
                  </TableCell>
                  <TableCell>
                    <span className="text-sm text-slate-600 dark:text-slate-400">
                      {user.organization || '-'}
                    </span>
                  </TableCell>
                  <TableCell>
                    <span className="text-sm dark:text-slate-300">
                      {user._count?.scans || 0}
                    </span>
                  </TableCell>
                  <TableCell>
                    {user.isActive ? (
                      <span className="inline-flex items-center text-green-700 dark:text-green-400 text-sm">
                        <CheckCircle className="h-4 w-4 mr-1" />
                        Active
                      </span>
                    ) : (
                      <span className="inline-flex items-center text-red-700 dark:text-red-400 text-sm">
                        <XCircle className="h-4 w-4 mr-1" />
                        Inactive
                      </span>
                    )}
                  </TableCell>
                  <TableCell>
                    <span className="text-sm">
                      {user.canUseAI ? (
                        <span className="text-green-700 dark:text-green-400">Yes</span>
                      ) : (
                        <span className="text-slate-500 dark:text-slate-400">No</span>
                      )}
                    </span>
                  </TableCell>
                  <TableCell>
                    {user.twoFactorEnabled ? (
                      <div className="flex items-center gap-2">
                        <ShieldCheck className="h-4 w-4 text-green-600" />
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => open2FAResetDialog(user.id, user.email)}
                          className="text-xs text-red-600 hover:text-red-700 hover:bg-red-50 dark:hover:bg-red-950"
                        >
                          Reset
                        </Button>
                      </div>
                    ) : (
                      <ShieldOff className="h-4 w-4 text-slate-400" />
                    )}
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-2">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => router.push(`/dashboard/users/${user.id}`)}
                      >
                        <Edit className="h-3 w-3" />
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => toggleUserStatus(user.id, user.isActive)}
                      >
                        {user.isActive ? (
                          <XCircle className="h-3 w-3 text-orange-600" />
                        ) : (
                          <CheckCircle className="h-3 w-3 text-green-600" />
                        )}
                      </Button>
                      {session?.user?.role === 'SUPER_ADMIN' && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => deleteUser(user.id)}
                          className="text-red-600 hover:text-red-700"
                        >
                          <Trash2 className="h-3 w-3" />
                        </Button>
                      )}
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>

          {filteredUsers.length === 0 && (
            <div className="text-center py-12">
              <p className="text-slate-500">No users found</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Reset 2FA Confirmation Dialog */}
      <Dialog open={reset2FADialog.open} onOpenChange={(open) => setReset2FADialog({ ...reset2FADialog, open })}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <div className="flex items-center gap-2 mb-2">
              <div className="w-10 h-10 rounded-full bg-red-100 dark:bg-red-900/30 flex items-center justify-center">
                <AlertTriangle className="h-5 w-5 text-red-600 dark:text-red-400" />
              </div>
              <DialogTitle className="dark:text-white">Reset Two-Factor Authentication</DialogTitle>
            </div>
            <DialogDescription className="dark:text-slate-400">
              Are you sure you want to reset 2FA for <span className="font-semibold text-slate-900 dark:text-white">{reset2FADialog.userEmail}</span>?
              <br />
              <br />
              This will disable their 2FA and they will need to set it up again.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="flex gap-2 sm:gap-2">
            <Button
              type="button"
              variant="outline"
              onClick={() => setReset2FADialog({ open: false, userId: '', userEmail: '' })}
              className="dark:border-slate-700 dark:hover:bg-slate-800"
            >
              Cancel
            </Button>
            <Button
              type="button"
              variant="destructive"
              onClick={confirmReset2FA}
              className="bg-red-600 hover:bg-red-700 dark:bg-red-600 dark:hover:bg-red-700"
            >
              Reset 2FA
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
