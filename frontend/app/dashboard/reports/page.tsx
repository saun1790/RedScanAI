'use client'

import { useEffect, useState } from 'react'
import { useSession } from 'next-auth/react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { ArrowLeft, FileText, Download, TrendingUp, AlertTriangle, BarChart3, PieChart as PieChartIcon, Calendar, Eye, FileDown, ArrowRight } from 'lucide-react'
import Link from 'next/link'
import { ModernPieChart } from '@/components/charts/ModernPieChart'
import { SeverityBarChart } from '@/components/charts/SeverityBarChart'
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
  const { data: session } = useSession()
  const [scans, setScans] = useState<Scan[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [timeRange, setTimeRange] = useState<'7d' | '30d' | '90d' | 'all'>('30d')
  const [includeArchived, setIncludeArchived] = useState(false)
  const [currentPage, setCurrentPage] = useState(1)
  const scansPerPage = 10

  useEffect(() => {
    fetchScans()
  }, [includeArchived])

  // Recalculate stats when timeRange changes (filteredScans updates automatically)

  const fetchScans = async () => {
    try {
      setIsLoading(true)
      const url = includeArchived ? '/api/scans?include_archived=true' : '/api/scans'
      const response = await fetch(url)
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
          requested_by: session?.user?.email || 'Unknown',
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
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <FileText className="h-8 w-8 text-purple-600 dark:text-green-500" />
            Security Reports
          </h1>
          <p className="text-slate-600 dark:text-slate-400 mt-1">
            Comprehensive vulnerability analysis and trends
          </p>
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

      {/* Time Range Filter */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <Calendar className="h-5 w-5 text-slate-600 dark:text-slate-400" />
              <span className="text-sm font-medium text-slate-700 dark:text-slate-300">Time Range:</span>
              <div className="flex gap-2">
                {[
                  { value: '7d', label: 'Last 7 days' },
                  { value: '30d', label: 'Last 30 days' },
                  { value: '90d', label: 'Last 90 days' },
                  { value: 'all', label: 'All time' },
                ].map((option) => (
                  <button
                    key={option.value}
                    onClick={() => { setTimeRange(option.value as any); setCurrentPage(1); }}
                    className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                      timeRange === option.value
                        ? 'bg-purple-600 dark:bg-green-600 text-white'
                        : 'bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-600'
                    }`}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
            </div>
            
            {/* Show Archived Toggle */}
            <button
              onClick={() => setIncludeArchived(!includeArchived)}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                includeArchived
                  ? 'bg-amber-500 dark:bg-amber-600 text-white'
                  : 'bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-600'
              }`}
            >
              <Eye className="h-4 w-4" />
              {includeArchived ? 'Hiding Archived' : 'Show Archived'}
            </button>
          </div>
        </CardContent>
      </Card>

      {/* Summary Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-600 dark:text-slate-400 mb-1">Total Scans</p>
                <div className="text-2xl font-bold text-slate-900 dark:text-white">{totalScans}</div>
              </div>
              <div className="w-12 h-12 rounded-full bg-purple-100 dark:bg-green-900 flex items-center justify-center">
                <BarChart3 className="h-6 w-6 text-purple-600 dark:text-green-400" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-600 dark:text-slate-400 mb-1">Total Issues</p>
                <div className="text-2xl font-bold text-slate-900 dark:text-white">{totalVulnerabilities}</div>
              </div>
              <div className="w-12 h-12 rounded-full bg-blue-100 dark:bg-blue-900 flex items-center justify-center">
                <AlertTriangle className="h-6 w-6 text-blue-600 dark:text-blue-400" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-600 dark:text-slate-400 mb-1">Critical</p>
                <div className="text-2xl font-bold text-red-600 dark:text-red-500">{criticalTotal}</div>
              </div>
              <div className="w-12 h-12 rounded-full bg-red-100 dark:bg-red-900 flex items-center justify-center">
                <AlertTriangle className="h-6 w-6 text-red-600 dark:text-red-400" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-600 dark:text-slate-400 mb-1">Avg per Scan</p>
                <div className="text-2xl font-bold text-slate-900 dark:text-white">
                  {totalScans > 0 ? Math.round(totalVulnerabilities / totalScans) : 0}
                </div>
              </div>
              <div className="w-12 h-12 rounded-full bg-amber-100 dark:bg-amber-900 flex items-center justify-center">
                <TrendingUp className="h-6 w-6 text-amber-600 dark:text-amber-400" />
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
            <div className="space-y-3">
              {topTargets.map(([domain, stats], index) => (
                <div
                  key={domain}
                  className="flex items-center justify-between p-4 border border-slate-200 dark:border-slate-700 rounded-lg hover:border-purple-300 dark:hover:border-green-500 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
                >
                  <div className="flex items-center gap-4">
                    <div className="flex items-center justify-center w-8 h-8 rounded-full bg-purple-100 dark:bg-green-900 text-purple-600 dark:text-green-400 font-bold text-sm">
                      {index + 1}
                    </div>
                    <div>
                      <p className="font-semibold text-slate-900 dark:text-white">{domain}</p>
                      <p className="text-sm text-slate-600 dark:text-slate-400">
                        {stats.count} scan{stats.count !== 1 ? 's' : ''}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className="text-right">
                      <p className="text-xl font-bold text-slate-900 dark:text-white">{stats.vulnerabilities}</p>
                      <p className="text-xs text-slate-600 dark:text-slate-400">Total Issues</p>
                    </div>
                    <div className="flex gap-2 min-w-[280px]">
                      <div className="px-2 py-1 bg-red-100 dark:bg-red-900 border border-red-300 dark:border-red-700 rounded-md">
                        <p className="text-xs font-medium text-red-700 dark:text-red-300">C: {stats.critical}</p>
                      </div>
                      <div className="px-2 py-1 bg-orange-100 dark:bg-orange-900 border border-orange-300 dark:border-orange-700 rounded-md">
                        <p className="text-xs font-medium text-orange-700 dark:text-orange-300">H: {stats.high}</p>
                      </div>
                      <div className="px-2 py-1 bg-amber-100 dark:bg-amber-900 border border-amber-300 dark:border-amber-700 rounded-md">
                        <p className="text-xs font-medium text-amber-700 dark:text-amber-300">M: {stats.medium}</p>
                      </div>
                      <div className="px-2 py-1 bg-lime-100 dark:bg-lime-900 border border-lime-300 dark:border-lime-700 rounded-md">
                        <p className="text-xs font-medium text-lime-700 dark:text-lime-300">L: {stats.low}</p>
                      </div>
                      <div className="px-2 py-1 bg-blue-100 dark:bg-blue-900 border border-blue-300 dark:border-blue-700 rounded-md">
                        <p className="text-xs font-medium text-blue-700 dark:text-blue-300">I: {stats.info}</p>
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
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>Individual Scan Reports</CardTitle>
                <CardDescription>
                  View and export detailed reports for each security scan
                </CardDescription>
              </div>
              <div className="text-sm text-slate-500 dark:text-slate-400">
                {filteredScans.length} report{filteredScans.length !== 1 ? 's' : ''} found
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {(() => {
                const sortedScans = filteredScans.sort((a, b) => 
                  new Date(b.completedAt || b.createdAt).getTime() - new Date(a.completedAt || a.createdAt).getTime()
                )
                const totalPages = Math.ceil(sortedScans.length / scansPerPage)
                const startIndex = (currentPage - 1) * scansPerPage
                const paginatedScans = sortedScans.slice(startIndex, startIndex + scansPerPage)
                
                return (
                  <>
                    {paginatedScans.map((scan) => {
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
                        <Link
                          key={scan.id}
                          href={`/dashboard/scans/${scan.id}`}
                          className="block"
                        >
                          <div className="flex items-center justify-between p-4 border border-slate-200 dark:border-slate-700 rounded-lg hover:border-purple-300 dark:hover:border-green-500 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors">
                            <div className="flex items-center gap-4 flex-1">
                              <div className={`flex items-center justify-center w-12 h-12 rounded-lg ${risk.bg} dark:${risk.bg.replace('bg-', 'bg-').replace('100', '900')}`}>
                                <FileText className={`h-6 w-6 ${risk.color} dark:${risk.color.replace('600', '300')}`} />
                              </div>
                              <div className="flex-1">
                                <div className="flex items-center gap-3 mb-1">
                                  <p className="font-semibold text-slate-900 dark:text-white">{scan.target}</p>
                                  <span className={`px-2 py-1 rounded-md text-xs font-medium ${risk.bg} dark:${risk.bg.replace('bg-', 'bg-').replace('100', '900')} ${risk.color} dark:${risk.color.replace('600', '300')}`}>
                                    {risk.label} Risk
                                  </span>
                                </div>
                                <div className="flex items-center gap-4 text-sm text-slate-600 dark:text-slate-400">
                                  <span>{scanDate.toLocaleDateString()} {scanDate.toLocaleTimeString()}</span>
                                  <span>•</span>
                                  <span>{scan.totalVulnerabilities || 0} vulnerabilities</span>
                                  {(scan.criticalCount || 0) > 0 && (
                                    <>
                                      <span>•</span>
                                      <span className="text-red-600 dark:text-red-400 font-medium">
                                        {scan.criticalCount} critical
                                      </span>
                                    </>
                                  )}
                                </div>
                              </div>
                            </div>
                            <div className="flex items-center gap-2">
                              <Button
                                variant="outline"
                                size="sm"
                                className="gap-2"
                                onClick={(e) => {
                                  e.preventDefault()
                                  handleExportPDF(scan.id)
                                }}
                              >
                                <FileDown className="h-4 w-4" />
                                Export PDF
                              </Button>
                              <ArrowRight className="h-5 w-5 text-slate-400 dark:text-slate-500" />
                            </div>
                          </div>
                        </Link>
                      )
                    })}
                    
                    {/* Pagination */}
                    {totalPages > 1 && (
                      <div className="flex items-center justify-between pt-4 border-t border-slate-200 dark:border-slate-700">
                        <div className="text-sm text-slate-500 dark:text-slate-400">
                          Showing {startIndex + 1}-{Math.min(startIndex + scansPerPage, sortedScans.length)} of {sortedScans.length}
                        </div>
                        <div className="flex items-center gap-2">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                            disabled={currentPage === 1}
                          >
                            Previous
                          </Button>
                          <div className="flex items-center gap-1">
                            {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                              let pageNum: number
                              if (totalPages <= 5) {
                                pageNum = i + 1
                              } else if (currentPage <= 3) {
                                pageNum = i + 1
                              } else if (currentPage >= totalPages - 2) {
                                pageNum = totalPages - 4 + i
                              } else {
                                pageNum = currentPage - 2 + i
                              }
                              return (
                                <Button
                                  key={pageNum}
                                  variant={currentPage === pageNum ? "default" : "outline"}
                                  size="sm"
                                  className={`w-8 h-8 p-0 ${currentPage === pageNum ? 'bg-purple-600 dark:bg-green-600' : ''}`}
                                  onClick={() => setCurrentPage(pageNum)}
                                >
                                  {pageNum}
                                </Button>
                              )
                            })}
                          </div>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                            disabled={currentPage === totalPages}
                          >
                            Next
                          </Button>
                        </div>
                      </div>
                    )}
                  </>
                )
              })()}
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
