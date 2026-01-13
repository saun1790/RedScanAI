'use client'

import { useState, useEffect } from 'react'
import { useSession } from 'next-auth/react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { User, Mail, Shield, Calendar, Lock, Eye, EyeOff, Loader2, ShieldCheck, Smartphone, BarChart3 } from 'lucide-react'
import { toast } from 'sonner'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"

export default function ProfilePage() {
  const { data: session, update: updateSession } = useSession()
  
  // Profile edit state
  const [username, setUsername] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [originalUsername, setOriginalUsername] = useState('')
  const [originalDisplayName, setOriginalDisplayName] = useState('')
  const [savingProfile, setSavingProfile] = useState(false)
  const [loadingProfile, setLoadingProfile] = useState(true)
  const [usernameError, setUsernameError] = useState('')
  
  // 2FA State
  const [twoFactorEnabled, setTwoFactorEnabled] = useState(false)
  const [loading2FA, setLoading2FA] = useState(false)
  const [show2FAModal, setShow2FAModal] = useState(false)
  const [qrCode, setQrCode] = useState('')
  const [secret, setSecret] = useState('')
  const [verificationCode, setVerificationCode] = useState('')
  const [showDisable2FAModal, setShowDisable2FAModal] = useState(false)
  const [disableCode, setDisableCode] = useState('')
  
  // Password change
  const [passwordData, setPasswordData] = useState({
    currentPassword: '',
    newPassword: '',
    confirmPassword: '',
  })
  const [changingPassword, setChangingPassword] = useState(false)
  const [showPasswords, setShowPasswords] = useState({
    current: false,
    new: false,
    confirm: false,
  })

  // Scan usage state
  const [scanUsage, setScanUsage] = useState<{
    scans_this_month: number
    max_monthly: number | null
    is_unlimited: boolean
    remaining: number | null
    active_scans: number
    max_active_scans: number
    current_month: string
  } | null>(null)
  const [loadingScanUsage, setLoadingScanUsage] = useState(true)

  // Load profile data
  useEffect(() => {
    const loadProfile = async () => {
      try {
        const response = await fetch('/api/users/me/profile')
        if (response.ok) {
          const data = await response.json()
          setUsername(data.username || '')
          setDisplayName(data.name || '')
          setOriginalUsername(data.username || '')
          setOriginalDisplayName(data.name || '')
        }
      } catch (error) {
        console.error('Failed to load profile:', error)
      } finally {
        setLoadingProfile(false)
      }
    }
    loadProfile()
  }, [])

  // Load 2FA status and scan usage
  useEffect(() => {
    const load2FAStatus = async () => {
      try {
        const response = await fetch('/api/auth/2fa/status')
        if (response.ok) {
          const data = await response.json()
          setTwoFactorEnabled(data.enabled)
        }
      } catch (error) {
        console.error('Failed to load 2FA status:', error)
      }
    }
    
    const loadScanUsage = async () => {
      try {
        const response = await fetch('/api/users/me/scan-usage')
        if (response.ok) {
          const data = await response.json()
          setScanUsage(data)
        }
      } catch (error) {
        console.error('Failed to load scan usage:', error)
      } finally {
        setLoadingScanUsage(false)
      }
    }
    
    load2FAStatus()
    loadScanUsage()
  }, [])

  const handleEnable2FA = async () => {
    setLoading2FA(true)
    try {
      const response = await fetch('/api/auth/2fa/generate', {
        method: 'POST',
      })
      
      if (!response.ok) {
        throw new Error('Failed to generate 2FA secret')
      }
      
      const data = await response.json()
      setQrCode(data.qrCode)
      setSecret(data.secret)
      setShow2FAModal(true)
    } catch (error: any) {
      toast.error(error.message || 'Failed to generate 2FA secret')
    } finally {
      setLoading2FA(false)
    }
  }

  const handleVerifyAndEnable = async () => {
    if (verificationCode.length !== 6) {
      toast.error('Code must be 6 digits')
      return
    }
    
    setLoading2FA(true)
    try {
      const response = await fetch('/api/auth/2fa/enable', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          secret,
          code: verificationCode,
        }),
      })
      
      if (!response.ok) {
        const error = await response.json()
        throw new Error(error.message || 'Invalid verification code')
      }
      
      setTwoFactorEnabled(true)
      setShow2FAModal(false)
      setVerificationCode('')
      toast.success('Two-factor authentication enabled successfully!')
      
      // Update session
      await updateSession()
    } catch (error: any) {
      toast.error(error.message || 'Failed to enable 2FA')
    } finally {
      setLoading2FA(false)
    }
  }

  const handleDisable2FA = async () => {
    if (disableCode.length !== 6) {
      toast.error('Code must be 6 digits')
      return
    }
    
    setLoading2FA(true)
    try {
      const response = await fetch('/api/auth/2fa/disable', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          code: disableCode,
        }),
      })
      
      if (!response.ok) {
        const error = await response.json()
        throw new Error(error.message || 'Invalid verification code')
      }
      
      setTwoFactorEnabled(false)
      setShowDisable2FAModal(false)
      setDisableCode('')
      toast.success('Two-factor authentication disabled successfully!')
      
      // Update session
      await updateSession()
    } catch (error: any) {
      toast.error(error.message || 'Failed to disable 2FA')
    } finally {
      setLoading2FA(false)
    }
  }

  const handleSaveProfile = async () => {
    // Validate username format
    if (username && !/^[a-zA-Z0-9_-]{3,20}$/.test(username)) {
      setUsernameError('Username must be 3-20 characters, letters, numbers, _ or -')
      return
    }
    setUsernameError('')
    
    setSavingProfile(true)
    try {
      const response = await fetch('/api/users/me/profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          username: username || null,
          name: displayName || null,
        }),
      })
      
      if (!response.ok) {
        const error = await response.json()
        if (error.error?.includes('already taken')) {
          setUsernameError('Username is already taken')
          throw new Error('Username is already taken')
        }
        throw new Error(error.error || 'Failed to update profile')
      }
      
      const data = await response.json()
      setOriginalUsername(data.username || '')
      setOriginalDisplayName(data.name || '')
      toast.success('Profile updated successfully!')
      
      // Update session
      await updateSession()
    } catch (error: any) {
      toast.error(error.message || 'Failed to update profile')
    } finally {
      setSavingProfile(false)
    }
  }

  const hasProfileChanges = username !== originalUsername || displayName !== originalDisplayName

  const handleChangePassword = async () => {
    if (passwordData.newPassword !== passwordData.confirmPassword) {
      toast.error('New passwords do not match')
      return
    }
    
    if (passwordData.newPassword.length < 8) {
      toast.error('Password must be at least 8 characters')
      return
    }
    
    setChangingPassword(true)
    try {
      const response = await fetch('/api/auth/change-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          currentPassword: passwordData.currentPassword,
          newPassword: passwordData.newPassword,
        }),
      })
      
      if (!response.ok) {
        const error = await response.json()
        throw new Error(error.message || 'Failed to change password')
      }
      
      toast.success('Password changed successfully!')
      setPasswordData({ currentPassword: '', newPassword: '', confirmPassword: '' })
    } catch (error: any) {
      toast.error(error.message || 'Failed to change password')
    } finally {
      setChangingPassword(false)
    }
  }

  const getRoleBadgeColor = (role: string) => {
    switch (role) {
      case 'SUPER_ADMIN':
        return 'bg-red-100 text-red-800'
      case 'ADMIN':
        return 'bg-purple-100 text-purple-800'
      default:
        return 'bg-blue-100 text-blue-800'
    }
  }

  const formatRole = (role: string) => {
    switch (role) {
      case 'SUPER_ADMIN':
        return 'Super Administrator'
      case 'ADMIN':
        return 'Administrator'
      default:
        return 'User'
    }
  }

  return (
    <div className="space-y-6 max-w-2xl">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold text-slate-900 dark:text-white">My Profile</h1>
        <p className="text-slate-600 dark:text-slate-400 mt-1">
          View your account information and manage your password
        </p>
      </div>

      {/* Profile Information */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center">
            <User className="h-5 w-5 mr-2 text-purple-600" />
            Account Information
          </CardTitle>
          <CardDescription>
            Your personal account details
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Avatar and Name */}
          <div className="flex items-center gap-4">
            <div className="w-20 h-20 rounded-full bg-purple-600 flex items-center justify-center text-white text-2xl font-bold">
              {(displayName?.[0] || session?.user?.email?.[0] || 'U').toUpperCase()}
            </div>
            <div>
              <h2 className="text-xl font-semibold text-slate-900 dark:text-white">
                {displayName || session?.user?.name || 'User'}
              </h2>
              {username && (
                <p className="text-sm text-purple-600 dark:text-purple-400 font-mono">@{username}</p>
              )}
              <span className={`inline-block px-2.5 py-0.5 rounded-full text-xs font-medium mt-1 ${getRoleBadgeColor(session?.user?.role || 'USER')}`}>
                {formatRole(session?.user?.role || 'USER')}
              </span>
            </div>
          </div>

          {/* Editable Profile Fields */}
          {loadingProfile ? (
            <div className="flex items-center justify-center py-6">
              <Loader2 className="h-6 w-6 animate-spin text-purple-600" />
            </div>
          ) : (
            <div className="grid gap-4 pt-4 border-t">
              {/* Username */}
              <div className="space-y-2">
                <Label htmlFor="username">Username</Label>
                <Input
                  id="username"
                  value={username}
                  onChange={(e) => {
                    setUsername(e.target.value)
                    setUsernameError('')
                  }}
                  placeholder="Enter username (e.g., johndoe)"
                  className={usernameError ? 'border-red-500' : ''}
                />
                {usernameError && (
                  <p className="text-sm text-red-500">{usernameError}</p>
                )}
                <p className="text-xs text-slate-500">3-20 characters, letters, numbers, _ or -</p>
              </div>

              {/* Display Name */}
              <div className="space-y-2">
                <Label htmlFor="displayName">Display Name</Label>
                <Input
                  id="displayName"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="Enter your full name"
                />
              </div>

              {/* Save Button */}
              {hasProfileChanges && (
                <Button 
                  onClick={handleSaveProfile} 
                  disabled={savingProfile}
                  className="w-full"
                >
                  {savingProfile ? (
                    <>
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                      Saving...
                    </>
                  ) : (
                    'Save Changes'
                  )}
                </Button>
              )}

              {/* Email - Read Only */}
              <div className="flex items-center gap-3 pt-4 border-t">
                <Mail className="h-5 w-5 text-slate-400" />
                <div>
                  <p className="text-sm text-slate-500">Email</p>
                  <p className="font-medium">{session?.user?.email}</p>
                </div>
              </div>

              {/* Role */}
              <div className="flex items-center gap-3">
                <Shield className="h-5 w-5 text-slate-400" />
                <div>
                  <p className="text-sm text-slate-500">Role</p>
                  <p className="font-medium">{formatRole(session?.user?.role || 'USER')}</p>
                </div>
              </div>

              {/* Member Since - placeholder */}
              <div className="flex items-center gap-3">
                <Calendar className="h-5 w-5 text-slate-400" />
                <div>
                  <p className="text-sm text-slate-500">Member Since</p>
                  <p className="font-medium">December 2025</p>
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Scan Usage */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center">
            <BarChart3 className="h-5 w-5 mr-2 text-purple-600" />
            Scan Usage
          </CardTitle>
          <CardDescription>
            Your monthly scan quota and usage
          </CardDescription>
        </CardHeader>
        <CardContent>
          {loadingScanUsage ? (
            <div className="flex items-center justify-center py-6">
              <Loader2 className="h-6 w-6 animate-spin text-purple-600" />
            </div>
          ) : scanUsage ? (
            <div className="space-y-4">
              {/* Monthly Usage */}
              <div className="p-4 bg-slate-50 dark:bg-slate-800 rounded-lg">
                <div className="flex justify-between items-center mb-2">
                  <span className="text-sm text-slate-600 dark:text-slate-400">
                    {scanUsage.current_month}
                  </span>
                  {scanUsage.is_unlimited ? (
                    <span className="text-sm font-medium text-green-600 dark:text-green-400">
                      Unlimited
                    </span>
                  ) : (
                    <span className="text-sm font-medium text-slate-900 dark:text-white">
                      {scanUsage.scans_this_month} / {scanUsage.max_monthly} scans
                    </span>
                  )}
                </div>
                {!scanUsage.is_unlimited && scanUsage.max_monthly && (
                  <div className="w-full bg-slate-200 dark:bg-slate-700 rounded-full h-2">
                    <div
                      className={`h-2 rounded-full transition-all ${
                        scanUsage.remaining === 0 
                          ? 'bg-red-500' 
                          : scanUsage.remaining && scanUsage.remaining <= 2 
                            ? 'bg-amber-500' 
                            : 'bg-purple-600'
                      }`}
                      style={{ width: `${Math.min(100, (scanUsage.scans_this_month / scanUsage.max_monthly) * 100)}%` }}
                    />
                  </div>
                )}
              </div>

              {/* Stats Grid */}
              <div className="grid grid-cols-2 gap-4">
                <div className="p-3 bg-slate-50 dark:bg-slate-800 rounded-lg text-center">
                  <p className="text-2xl font-bold text-slate-900 dark:text-white">
                    {scanUsage.is_unlimited ? '∞' : scanUsage.remaining ?? 0}
                  </p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Scans Remaining
                  </p>
                </div>
                <div className="p-3 bg-slate-50 dark:bg-slate-800 rounded-lg text-center">
                  <p className="text-2xl font-bold text-slate-900 dark:text-white">
                    {scanUsage.active_scans}
                  </p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Active Scans
                  </p>
                </div>
              </div>

              {/* Warning if low */}
              {!scanUsage.is_unlimited && scanUsage.remaining === 0 && (
                <div className="flex items-center gap-2 p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
                  <Shield className="h-5 w-5 text-red-600 dark:text-red-400" />
                  <p className="text-sm text-red-700 dark:text-red-400">
                    You have reached your monthly limit. Contact your administrator for more scans.
                  </p>
                </div>
              )}
            </div>
          ) : (
            <p className="text-sm text-slate-500 text-center py-4">
              No se pudo cargar la información de uso
            </p>
          )}
        </CardContent>
      </Card>

      {/* Change Password */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center">
            <Lock className="h-5 w-5 mr-2 text-purple-600" />
            Change Password
          </CardTitle>
          <CardDescription>
            Update your account password for security
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="current-password">Current Password</Label>
            <div className="flex items-center gap-2">
              <Input
                id="current-password"
                type={showPasswords.current ? 'text' : 'password'}
                placeholder="Enter current password"
                value={passwordData.currentPassword}
                onChange={(e) => setPasswordData({ ...passwordData, currentPassword: e.target.value })}
              />
              <Button
                type="button"
                size="icon"
                variant="ghost"
                onClick={() => setShowPasswords(prev => ({ ...prev, current: !prev.current }))}
              >
                {showPasswords.current ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </Button>
            </div>
          </div>
          
          <div className="space-y-2">
            <Label htmlFor="new-password">New Password</Label>
            <div className="flex items-center gap-2">
              <Input
                id="new-password"
                type={showPasswords.new ? 'text' : 'password'}
                placeholder="Enter new password (min 8 characters)"
                value={passwordData.newPassword}
                onChange={(e) => setPasswordData({ ...passwordData, newPassword: e.target.value })}
              />
              <Button
                type="button"
                size="icon"
                variant="ghost"
                onClick={() => setShowPasswords(prev => ({ ...prev, new: !prev.new }))}
              >
                {showPasswords.new ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </Button>
            </div>
            {passwordData.newPassword && passwordData.newPassword.length < 8 && (
              <p className="text-sm text-amber-600">Password must be at least 8 characters</p>
            )}
          </div>
          
          <div className="space-y-2">
            <Label htmlFor="confirm-password">Confirm New Password</Label>
            <div className="flex items-center gap-2">
              <Input
                id="confirm-password"
                type={showPasswords.confirm ? 'text' : 'password'}
                placeholder="Confirm new password"
                value={passwordData.confirmPassword}
                onChange={(e) => setPasswordData({ ...passwordData, confirmPassword: e.target.value })}
              />
              <Button
                type="button"
                size="icon"
                variant="ghost"
                onClick={() => setShowPasswords(prev => ({ ...prev, confirm: !prev.confirm }))}
              >
                {showPasswords.confirm ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </Button>
            </div>
            {passwordData.confirmPassword && passwordData.newPassword !== passwordData.confirmPassword && (
              <p className="text-sm text-red-500">Passwords do not match</p>
            )}
          </div>
          
          <div className="pt-4">
            <Button
              onClick={handleChangePassword}
              disabled={changingPassword || !passwordData.currentPassword || !passwordData.newPassword || !passwordData.confirmPassword || passwordData.newPassword.length < 8 || passwordData.newPassword !== passwordData.confirmPassword}
              className="bg-purple-600 hover:bg-purple-700"
            >
              {changingPassword ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Changing...
                </>
              ) : (
                <>
                  <Lock className="h-4 w-4 mr-2" />
                  Change Password
                </>
              )}
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Two-Factor Authentication */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center">
            <ShieldCheck className="h-5 w-5 mr-2 text-purple-600" />
            Two-Factor Authentication (2FA)
          </CardTitle>
          <CardDescription>
            Add an extra layer of security to your account
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between p-4 border dark:border-slate-700 rounded-lg gap-4">
            <div className="flex items-start gap-3 flex-1">
              <Smartphone className="h-5 w-5 text-slate-400 dark:text-slate-500 mt-0.5" />
              <div>
                <h3 className="font-medium dark:text-white">Authenticator App</h3>
                <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
                  Use Google Authenticator or Microsoft Authenticator to generate verification codes
                </p>
                <div className="flex items-center gap-2 mt-2">
                  {twoFactorEnabled ? (
                    <>
                      <div className="flex items-center gap-1.5 text-green-600 dark:text-green-500">
                        <ShieldCheck className="h-4 w-4" />
                        <span className="text-sm font-medium">Enabled</span>
                      </div>
                    </>
                  ) : (
                    <span className="text-sm text-slate-500 dark:text-slate-400">Not configured</span>
                  )}
                </div>
              </div>
            </div>
            <div className="flex sm:flex-shrink-0">
              {twoFactorEnabled ? (
                <Button
                  variant="outline"
                  onClick={() => setShowDisable2FAModal(true)}
                  disabled={loading2FA}
                  className="text-red-600 hover:text-red-700 hover:bg-red-50 dark:text-red-400 dark:hover:text-red-300 dark:hover:bg-red-950/30 w-full sm:w-auto"
                >
                  Disable
                </Button>
              ) : (
                <Button
                  onClick={handleEnable2FA}
                  disabled={loading2FA}
                  className="bg-purple-600 hover:bg-purple-700 dark:bg-purple-600 dark:hover:bg-purple-700 w-full sm:w-auto"
                >
                  {loading2FA ? (
                    <>
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                      Loading...
                    </>
                  ) : (
                    <>
                      <ShieldCheck className="h-4 w-4 mr-2" />
                      Enable 2FA
                    </>
                  )}
                </Button>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Enable 2FA Modal */}
      <Dialog open={show2FAModal} onOpenChange={setShow2FAModal}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Set Up Two-Factor Authentication</DialogTitle>
            <DialogDescription>
              Scan the QR code with your authenticator app
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="flex justify-center p-4 bg-white rounded-lg">
              {qrCode && <img src={qrCode} alt="QR Code" className="w-64 h-64" />}
            </div>
            <div className="space-y-2">
              <Label>Enter verification code from your app</Label>
              <Input
                type="text"
                placeholder="000000"
                value={verificationCode}
                onChange={(e) => setVerificationCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                maxLength={6}
                className="text-center text-2xl tracking-widest"
              />
            </div>
            <div className="flex gap-2">
              <Button
                variant="outline"
                onClick={() => {
                  setShow2FAModal(false)
                  setVerificationCode('')
                }}
                className="flex-1"
                disabled={loading2FA}
              >
                Cancel
              </Button>
              <Button
                onClick={handleVerifyAndEnable}
                disabled={loading2FA || verificationCode.length !== 6}
                className="flex-1 bg-purple-600 hover:bg-purple-700"
              >
                {loading2FA ? (
                  <>
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    Verifying...
                  </>
                ) : (
                  'Verify & Enable'
                )}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Disable 2FA Modal */}
      <Dialog open={showDisable2FAModal} onOpenChange={setShowDisable2FAModal}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Disable Two-Factor Authentication</DialogTitle>
            <DialogDescription>
              Enter your current verification code to disable 2FA
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Verification Code</Label>
              <Input
                type="text"
                placeholder="000000"
                value={disableCode}
                onChange={(e) => setDisableCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                maxLength={6}
                className="text-center text-2xl tracking-widest"
              />
            </div>
            <div className="flex gap-2">
              <Button
                variant="outline"
                onClick={() => {
                  setShowDisable2FAModal(false)
                  setDisableCode('')
                }}
                className="flex-1"
                disabled={loading2FA}
              >
                Cancel
              </Button>
              <Button
                onClick={handleDisable2FA}
                disabled={loading2FA || disableCode.length !== 6}
                className="flex-1 bg-red-600 hover:bg-red-700"
              >
                {loading2FA ? (
                  <>
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    Disabling...
                  </>
                ) : (
                  'Disable 2FA'
                )}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  )
}
