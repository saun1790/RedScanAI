'use client'

import { useEffect, useState } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { ArrowLeft, FileText, Download, TrendingUp, AlertTriangle, BarChart3, PieChart as PieChartIcon, Calendar, Eye, FileDown } from 'lucide-react'
import Link from 'next/link'
import { ModernPieChart } from '@/components/charts/ModernPieChart'
import { SeverityBarChart } from '@/components/charts/SeverityBarChart'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'
import { toast } from 'sonner'

interface Scan {
  id: string
  target: string
  status: string
  totalVulnerabilities?: number
  criticalCount?: number
  highCount?: number
  mediumCount?: number
  lowCount?: number
  infoCount?: number
  completedAt?: string
  createdAt: string
}

const SEVERITY_COLORS = {
  critical: '#dc2626',
  high: '#ea580c',
  medium: '#f59e0b',
  low: '#84cc16',
  info: '#3b82f6',
}

export default function ReportsPage() {
  const [scans, setScans] = useState<Scan[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [timeRange, setTimeRange] = useState<'7d' | '30d' | '90d' | 'all'>('30d')

  useEffect(() => {
    fetchScans()
  }, [])

  // Recalculate stats when timeRange changes (filteredScans updates automatically)

  const fetchScans = async () => {
    try {
      const response = await fetch('/api/scans')
      if (response.ok) {
        const data = await response.json()
        setScans(data.filter((s: Scan) => s.status.toLowerCase() === 'completed'))
      }
    } catch (error) {
      console.error('Failed to fetch scans:', error)
    } finally {
      setIsLoading(false)
    }
  }

  // Filter scans by time range
  const filteredScans = scans.filter(scan => {
    if (timeRange === 'all') return true
    const scanDate = new Date(scan.completedAt || scan.createdAt)
    const now = new Date()
    const daysAgo = timeRange === '7d' ? 7 : timeRange === '30d' ? 30 : 90
    const cutoffDate = new Date(now.getTime() - daysAgo * 24 * 60 * 60 * 1000)
    return scanDate >= cutoffDate
  })

  // Calculate totals
  const totalScans = filteredScans.length
  const totalVulnerabilities = filteredScans.reduce((sum, scan) => sum + (scan.totalVulnerabilities || 0), 0)
  const criticalTotal = filteredScans.reduce((sum, scan) => sum + (scan.criticalCount || 0), 0)
  const highTotal = filteredScans.reduce((sum, scan) => sum + (scan.highCount || 0), 0)
  const mediumTotal = filteredScans.reduce((sum, scan) => sum + (scan.mediumCount || 0), 0)
  const lowTotal = filteredScans.reduce((sum, scan) => sum + (scan.lowCount || 0), 0)
  const infoTotal = filteredScans.reduce((sum, scan) => sum + (scan.infoCount || 0), 0)

  // Overall pie chart data
  const overallPieData = [
    { name: 'Critical', value: criticalTotal, color: SEVERITY_COLORS.critical },
    { name: 'High', value: highTotal, color: SEVERITY_COLORS.high },
    { name: 'Medium', value: mediumTotal, color: SEVERITY_COLORS.medium },
    { name: 'Low', value: lowTotal, color: SEVERITY_COLORS.low },
    { name: 'Info', value: infoTotal, color: SEVERITY_COLORS.info },
  ].filter(item => item.value > 0)

  // Overall bar chart data
  const overallBarData = [
    { name: 'Critical', value: criticalTotal, color: SEVERITY_COLORS.critical },
    { name: 'High', value: highTotal, color: SEVERITY_COLORS.high },
    { name: 'Medium', value: mediumTotal, color: SEVERITY_COLORS.medium },
    { name: 'Low', value: lowTotal, color: SEVERITY_COLORS.low },
    { name: 'Info', value: infoTotal, color: SEVERITY_COLORS.info },
  ]

  // Trend data (last 10 scans or less)
  const trendData = filteredScans
    .sort((a, b) => new Date(a.completedAt || a.createdAt).getTime() - new Date(b.completedAt || b.createdAt).getTime())
    .slice(-10)
    .map((scan, idx) => ({
      name: `Scan ${idx + 1}`,
      critical: scan.criticalCount || 0,
      high: scan.highCount || 0,
      medium: scan.mediumCount || 0,
      low: scan.lowCount || 0,
      total: scan.totalVulnerabilities || 0,
    }))

  // Target analysis
  const targetStats = filteredScans.reduce((acc, scan) => {
    try {
      const url = new URL(scan.target)
      const domain = url.hostname
      if (!acc[domain]) {
        acc[domain] = {
          count: 0,
          vulnerabilities: 0,
          critical: 0,
          high: 0,
          medium: 0,
          low: 0,
          info: 0
        }
      }
      acc[domain].count++
      acc[domain].vulnerabilities += scan.totalVulnerabilities || 0
      acc[domain].critical += scan.criticalCount || 0
      acc[domain].high += scan.highCount || 0
      acc[domain].medium += scan.mediumCount || 0
      acc[domain].low += scan.lowCount || 0
      acc[domain].info += scan.infoCount || 0
      return acc
    } catch {
      return acc
    }
  }, {} as Record<string, { count: number; vulnerabilities: number; critical: number; high: number; medium: number; low: number; info: number }>)

  const topTargets = Object.entries(targetStats)
    .sort((a, b) => b[1].vulnerabilities - a[1].vulnerabilities)
    .slice(0, 5)

  const handleExportPDF = async (scanId: string) => {
    toast.promise(
      async () => {
        const response = await fetch(`/api/scans/${scanId}/export-pdf`, {
          method: 'POST',
        })
        if (!response.ok) {
          throw new Error('Failed to generate PDF report')
        }
        const blob = await response.blob()
        const url = window.URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = `security-report-${scanId}.pdf`
        document.body.appendChild(a)
        a.click()
        window.URL.revokeObjectURL(url)
        document.body.removeChild(a)
        return true
      },
      {
        loading: 'Generating PDF report...',
        success: 'PDF downloaded successfully',
        error: (err) => err.message || 'Failed to export PDF',
      }
    )
  }

  const exportAllScans = async () => {
    if (filteredScans.length === 0) {
      toast.error('No completed scans to export')
      return
    }

    toast.promise(
      async () => {
        // Prepare report data
        const reportData = {
          time_range: timeRange,
          total_scans: totalScans,
          total_vulnerabilities: totalVulnerabilities,
          critical_count: criticalTotal,
          high_count: highTotal,
          medium_count: mediumTotal,
          low_count: lowTotal,
          info_count: infoTotal,
          trend_data: trendData,
          top_targets: topTargets.map(([domain, stats]) => ({
            domain,
            count: stats.count,
            vulnerabilities: stats.vulnerabilities,
            critical: stats.critical,
            high: stats.high,
            medium: stats.medium,
            low: stats.low,
            info: stats.info
          }))
        }

        const response = await fetch('/api/reports/export-consolidated-pdf', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(reportData),
        })

        if (!response.ok) {
          throw new Error('Failed to generate consolidated PDF')
        }

        const blob = await response.blob()
        const url = window.URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = `consolidated-security-report-${timeRange}.pdf`
        document.body.appendChild(a)
        a.click()
        window.URL.revokeObjectURL(url)
        document.body.removeChild(a)
        return true
      },
      {
        loading: 'Generating consolidated PDF report...',
        success: 'Consolidated PDF downloaded successfully',
        error: (err) => err.message || 'Failed to export consolidated PDF',
      }
    )
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center">
          <BarChart3 className="h-12 w-12 text-purple-600 animate-pulse mx-auto mb-4" />
          <p className="text-slate-600">Loading reports...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <Link
          href="/dashboard"
          className="inline-flex items-center text-sm text-slate-600 hover:text-slate-900 mb-4"
        >
          <ArrowLeft className="h-4 w-4 mr-1" />
          Back to Dashboard
        </Link>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="flex items-center justify-center w-14 h-14 rounded-xl bg-purple-100">
              <FileText className="h-8 w-8 text-purple-600" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-900">Security Reports</h1>
              <p className="text-slate-600 mt-1">
                Comprehensive vulnerability analysis and trends
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              className="gap-2"
              onClick={exportAllScans}
            >
              <Download className="h-4 w-4" />
              Export PDF
            </Button>
          </div>
        </div>
      </div>

      {/* Time Range Filter */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex items-center gap-3">
            <Calendar className="h-5 w-5 text-slate-600" />
            <span className="text-sm font-medium text-slate-700">Time Range:</span>
            <div className="flex gap-2">
              {[
                { value: '7d', label: 'Last 7 days' },
                { value: '30d', label: 'Last 30 days' },
                { value: '90d', label: 'Last 90 days' },
                { value: 'all', label: 'All time' },
              ].map((option) => (
                <button
                  key={option.value}
                  onClick={() => setTimeRange(option.value as any)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                    timeRange === option.value
                      ? 'bg-purple-600 text-white'
                      : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                  }`}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Summary Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-600 mb-1">Total Scans</p>
                <div className="text-3xl font-bold text-slate-900">{totalScans}</div>
              </div>
              <div className="w-12 h-12 rounded-full bg-purple-100 flex items-center justify-center">
                <BarChart3 className="h-6 w-6 text-purple-600" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-600 mb-1">Total Issues</p>
                <div className="text-3xl font-bold text-slate-900">{totalVulnerabilities}</div>
              </div>
              <div className="w-12 h-12 rounded-full bg-blue-100 flex items-center justify-center">
                <AlertTriangle className="h-6 w-6 text-blue-600" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-600 mb-1">Critical</p>
                <div className="text-3xl font-bold text-red-600">{criticalTotal}</div>
              </div>
              <div className="w-12 h-12 rounded-full bg-red-100 flex items-center justify-center">
                <AlertTriangle className="h-6 w-6 text-red-600" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-600 mb-1">Avg per Scan</p>
                <div className="text-3xl font-bold text-slate-900">
                  {totalScans > 0 ? Math.round(totalVulnerabilities / totalScans) : 0}
                </div>
              </div>
              <div className="w-12 h-12 rounded-full bg-amber-100 flex items-center justify-center">
                <TrendingUp className="h-6 w-6 text-amber-600" />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts */}
      {totalVulnerabilities > 0 && (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <PieChartIcon className="h-5 w-5 text-purple-600" />
                  Overall Distribution
                </CardTitle>
                <CardDescription>
                  Total vulnerabilities across all scans
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ModernPieChart data={overallPieData} />
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <BarChart3 className="h-5 w-5 text-purple-600" />
                  Severity Breakdown
                </CardTitle>
                <CardDescription>
                  Comparative analysis by severity
                </CardDescription>
              </CardHeader>
              <CardContent>
                <SeverityBarChart data={overallBarData} />
              </CardContent>
            </Card>
          </div>

          {/* Trend Chart */}
          {trendData.length > 1 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5 text-purple-600" />
                  Vulnerability Trends
                </CardTitle>
                <CardDescription>
                  Historical vulnerability detection over time
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={trendData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis
                      dataKey="name"
                      stroke="#64748b"
                      style={{ fontSize: '12px' }}
                    />
                    <YAxis
                      stroke="#64748b"
                      style={{ fontSize: '12px' }}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'white',
                        border: '1px solid #e2e8f0',
                        borderRadius: '8px',
                      }}
                    />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="critical"
                      stroke={SEVERITY_COLORS.critical}
                      strokeWidth={2}
                      name="Critical"
                    />
                    <Line
                      type="monotone"
                      dataKey="high"
                      stroke={SEVERITY_COLORS.high}
                      strokeWidth={2}
                      name="High"
                    />
                    <Line
                      type="monotone"
                      dataKey="medium"
                      stroke={SEVERITY_COLORS.medium}
                      strokeWidth={2}
                      name="Medium"
                    />
                    <Line
                      type="monotone"
                      dataKey="total"
                      stroke="#8b5cf6"
                      strokeWidth={3}
                      strokeDasharray="5 5"
                      name="Total"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          )}
        </>
      )}

      {/* Top Targets */}
      {topTargets.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Top Scanned Targets</CardTitle>
            <CardDescription>
              Most frequently scanned domains and their vulnerability counts
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {topTargets.map(([domain, stats], index) => (
                <div
                  key={domain}
                  className="flex items-center justify-between p-4 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors"
                >
                  <div className="flex items-center gap-4">
                    <div className="flex items-center justify-center w-8 h-8 rounded-full bg-purple-100 text-purple-600 font-bold text-sm">
                      {index + 1}
                    </div>
                    <div>
                      <p className="font-semibold text-slate-900">{domain}</p>
                      <p className="text-sm text-slate-600">
                        {stats.count} scan{stats.count !== 1 ? 's' : ''}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className="text-right">
                      <p className="text-2xl font-bold text-slate-900">{stats.vulnerabilities}</p>
                      <p className="text-xs text-slate-600">Total Issues</p>
                    </div>
                    <div className="flex gap-2">
                      <div className="px-2 py-1 bg-red-100 border border-red-300 rounded-md">
                        <p className="text-xs font-medium text-red-700">C: {stats.critical}</p>
                      </div>
                      <div className="px-2 py-1 bg-orange-100 border border-orange-300 rounded-md">
                        <p className="text-xs font-medium text-orange-700">H: {stats.high}</p>
                      </div>
                      <div className="px-2 py-1 bg-amber-100 border border-amber-300 rounded-md">
                        <p className="text-xs font-medium text-amber-700">M: {stats.medium}</p>
                      </div>
                      <div className="px-2 py-1 bg-lime-100 border border-lime-300 rounded-md">
                        <p className="text-xs font-medium text-lime-700">L: {stats.low}</p>
                      </div>
                      <div className="px-2 py-1 bg-blue-100 border border-blue-300 rounded-md">
                        <p className="text-xs font-medium text-blue-700">I: {stats.info}</p>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Individual Reports */}
      {filteredScans.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Individual Scan Reports</CardTitle>
            <CardDescription>
              View and export detailed reports for each security scan
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {filteredScans
                .sort((a, b) => new Date(b.completedAt || b.createdAt).getTime() - new Date(a.completedAt || a.createdAt).getTime())
                .map((scan) => {
                  const scanDate = new Date(scan.completedAt || scan.createdAt)
                  const riskScore = scan.totalVulnerabilities
                    ? Math.min(100, ((scan.criticalCount || 0) * 10 + (scan.highCount || 0) * 7 + (scan.mediumCount || 0) * 4 + (scan.lowCount || 0) * 1))
                    : 0

                  const getRiskLevel = (score: number) => {
                    if (score >= 70) return { label: 'Critical', color: 'text-red-600', bg: 'bg-red-100' }
                    if (score >= 40) return { label: 'High', color: 'text-orange-600', bg: 'bg-orange-100' }
                    if (score >= 20) return { label: 'Medium', color: 'text-amber-600', bg: 'bg-amber-100' }
                    if (score > 0) return { label: 'Low', color: 'text-lime-600', bg: 'bg-lime-100' }
                    return { label: 'Safe', color: 'text-green-600', bg: 'bg-green-100' }
                  }

                  const risk = getRiskLevel(riskScore)

                  return (
                    <div
                      key={scan.id}
                      className="flex items-center justify-between p-4 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors border border-slate-200"
                    >
                      <div className="flex items-center gap-4 flex-1">
                        <div className={`flex items-center justify-center w-12 h-12 rounded-lg ${risk.bg}`}>
                          <FileText className={`h-6 w-6 ${risk.color}`} />
                        </div>
                        <div className="flex-1">
                          <div className="flex items-center gap-3 mb-1">
                            <p className="font-semibold text-slate-900">{scan.target}</p>
                            <span className={`px-2 py-1 rounded-md text-xs font-medium ${risk.bg} ${risk.color}`}>
                              {risk.label} Risk
                            </span>
                          </div>
                          <div className="flex items-center gap-4 text-sm text-slate-600">
                            <span>{scanDate.toLocaleDateString()} {scanDate.toLocaleTimeString()}</span>
                            <span>•</span>
                            <span>{scan.totalVulnerabilities || 0} vulnerabilities</span>
                            {(scan.criticalCount || 0) > 0 && (
                              <>
                                <span>•</span>
                                <span className="text-red-600 font-medium">
                                  {scan.criticalCount} critical
                                </span>
                              </>
                            )}
                          </div>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Link href={`/dashboard/scans/${scan.id}`}>
                          <Button variant="outline" size="sm" className="gap-2">
                            <Eye className="h-4 w-4" />
                            View Report
                          </Button>
                        </Link>
                        <Button
                          variant="outline"
                          size="sm"
                          className="gap-2"
                          onClick={() => handleExportPDF(scan.id)}
                        >
                          <FileDown className="h-4 w-4" />
                          Export PDF
                        </Button>
                      </div>
                    </div>
                  )
                })}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Empty State */}
      {totalScans === 0 && (
        <Card>
          <CardContent className="py-16 text-center">
            <FileText className="h-16 w-16 text-slate-300 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-slate-900 mb-2">
              No Reports Available
            </h3>
            <p className="text-slate-600 mb-6">
              Complete some scans to see detailed security reports and trends
            </p>
            <Link href="/dashboard/new-scan">
              <Button className="bg-purple-600 hover:bg-purple-700">
                Launch Your First Scan
              </Button>
            </Link>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
