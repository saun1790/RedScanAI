'use client'

import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { useTheme } from '@/contexts/ThemeContext'

interface DataItem {
  name: string
  value: number
  color: string
}

interface SeverityBarChartProps {
  data: DataItem[]
  title?: string
}

const CustomTooltip = ({ active, payload, theme }: any) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-white dark:bg-slate-800 px-4 py-3 rounded-lg shadow-xl border border-slate-200 dark:border-slate-600">
        <p className="font-semibold text-slate-900 dark:text-white">{payload[0].payload.name}</p>
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Vulnerabilities: <span className="font-medium text-slate-900 dark:text-white">{payload[0].value}</span>
        </p>
      </div>
    )
  }
  return null
}

export function SeverityBarChart({ data, title }: SeverityBarChartProps) {
  const { theme } = useTheme()
  
  if (data.length === 0 || data.every(item => item.value === 0)) {
    return (
      <div className="flex items-center justify-center h-[300px] text-slate-500 dark:text-slate-400">
        <p>No data to display</p>
      </div>
    )
  }

  const isDark = theme === 'dark'

  return (
    <div className="w-full">
      {title && (
        <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-4">{title}</h3>
      )}
      <ResponsiveContainer width="100%" height={320}>
        <BarChart
          data={data}
          margin={{ top: 20, right: 30, left: 20, bottom: 20 }}
        >
          <defs>
            {data.map((entry, index) => (
              <linearGradient key={`gradient-${index}`} id={`colorGradient-${index}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={entry.color} stopOpacity={0.9}/>
                <stop offset="100%" stopColor={entry.color} stopOpacity={0.6}/>
              </linearGradient>
            ))}
          </defs>
          <CartesianGrid 
            strokeDasharray="3 3" 
            stroke={isDark ? '#334155' : '#e2e8f0'}
            strokeOpacity={0.3}
            vertical={false}
          />
          <XAxis
            dataKey="name"
            stroke={isDark ? '#94a3b8' : '#64748b'}
            style={{ fontSize: '13px', fontWeight: 600 }}
            tick={{ fill: isDark ? '#cbd5e1' : '#475569' }}
            axisLine={{ strokeWidth: 2, stroke: isDark ? '#475569' : '#cbd5e1' }}
          />
          <YAxis
            stroke={isDark ? '#94a3b8' : '#64748b'}
            style={{ fontSize: '12px', fontWeight: 500 }}
            tick={{ fill: isDark ? '#cbd5e1' : '#475569' }}
            axisLine={{ strokeWidth: 2, stroke: isDark ? '#475569' : '#cbd5e1' }}
          />
          <Tooltip 
            content={<CustomTooltip theme={theme} />} 
            cursor={{ fill: isDark ? 'rgba(71, 85, 105, 0.15)' : 'rgba(148, 163, 184, 0.08)' }} 
          />
          <Bar
            dataKey="value"
            radius={[10, 10, 0, 0]}
            animationBegin={0}
            animationDuration={1000}
            maxBarSize={80}
          >
            {data.map((entry, index) => (
              <Cell
                key={`cell-${index}`}
                fill={`url(#colorGradient-${index})`}
                className="hover:opacity-90 transition-opacity cursor-pointer"
                style={{ 
                  filter: `drop-shadow(0 4px 6px ${entry.color}30)`,
                  strokeWidth: 2,
                  stroke: entry.color
                }}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
