'use client'

import { PieChart, Pie, Cell, ResponsiveContainer, Legend, Tooltip } from 'recharts'
import { useTheme } from '@/contexts/ThemeContext'

interface DataItem {
  name: string
  value: number
  color: string
}

interface ModernPieChartProps {
  data: DataItem[]
  title?: string
}

const RADIAN = Math.PI / 180

const renderCustomizedLabel = ({
  cx,
  cy,
  midAngle,
  innerRadius,
  outerRadius,
  percent,
}: any) => {
  // Position at the exact middle of the donut segment
  const radius = innerRadius + (outerRadius - innerRadius) * 0.5
  const x = cx + radius * Math.cos(-midAngle * RADIAN)
  const y = cy + radius * Math.sin(-midAngle * RADIAN)

  if (percent < 0.05) return null // Don't show label if slice is too small

  return (
    <text
      x={x}
      y={y}
      fill="white"
      textAnchor="middle"
      dominantBaseline="central"
      className="font-bold text-sm"
      style={{ 
        textShadow: '0 2px 8px rgba(0,0,0,0.9), 0 0 4px rgba(0,0,0,1)',
        filter: 'drop-shadow(0 1px 3px rgba(0,0,0,0.9))'
      }}
    >
      {`${(percent * 100).toFixed(0)}%`}
    </text>
  )
}

const CustomTooltip = ({ active, payload, theme }: any) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-white dark:bg-slate-800 px-4 py-3 rounded-lg shadow-xl border border-slate-200 dark:border-slate-600">
        <p className="font-semibold text-slate-900 dark:text-white">{payload[0].name}</p>
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Count: <span className="font-medium text-slate-900 dark:text-white">{payload[0].value}</span>
        </p>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          {((payload[0].percent || 0) * 100).toFixed(1)}% of total
        </p>
      </div>
    )
  }
  return null
}

const CustomLegend = ({ payload, theme }: any) => {
  return (
    <div className="flex flex-wrap justify-center gap-3 mt-8">
      {payload.map((entry: any, index: number) => (
        <div
          key={`legend-${index}`}
          className="flex items-center gap-3 px-5 py-2.5 rounded-lg border-2 shadow-md hover:shadow-lg transition-all hover:scale-105 cursor-pointer"
          style={{ 
            backgroundColor: theme === 'dark' ? 'rgba(30, 41, 59, 0.8)' : 'rgba(255, 255, 255, 0.95)',
            borderColor: entry.color,
            backdropFilter: 'blur(10px)'
          }}
        >
          <div
            className="w-4 h-4 rounded-full ring-2 ring-offset-2"
            style={{ 
              backgroundColor: entry.color,
              ringColor: entry.color,
              boxShadow: `0 0 12px ${entry.color}40`
            }}
          />
          <span className="text-sm font-semibold text-slate-700 dark:text-slate-200">{entry.value}</span>
          <span className="text-base font-bold bg-gradient-to-r from-slate-900 to-slate-700 dark:from-white dark:to-slate-200 bg-clip-text text-transparent">
            {entry.payload.value}
          </span>
        </div>
      ))}
    </div>
  )
}

export function ModernPieChart({ data, title }: ModernPieChartProps) {
  const { theme } = useTheme()
  
  if (data.length === 0 || data.every(item => item.value === 0)) {
    return (
      <div className="flex items-center justify-center h-[400px] text-slate-500 dark:text-slate-400">
        <p>No data to display</p>
      </div>
    )
  }

  return (
    <div className="w-full">
      {title && (
        <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-4 text-center">{title}</h3>
      )}
      <ResponsiveContainer width="100%" height={450}>
        <PieChart>
          <defs>
            {data.map((entry, index) => (
              <filter key={`glow-${index}`} id={`glow-${index}`} x="-50%" y="-50%" width="200%" height="200%">
                <feGaussianBlur stdDeviation="3" result="coloredBlur"/>
                <feMerge>
                  <feMergeNode in="coloredBlur"/>
                  <feMergeNode in="SourceGraphic"/>
                </feMerge>
              </filter>
            ))}
          </defs>
          <Pie
            data={data}
            cx="50%"
            cy="45%"
            labelLine={false}
            label={renderCustomizedLabel}
            outerRadius={140}
            innerRadius={95}
            fill="#8884d8"
            dataKey="value"
            animationBegin={0}
            animationDuration={1000}
            strokeWidth={3}
            stroke={theme === 'dark' ? '#1e293b' : '#ffffff'}
          >
            {data.map((entry, index) => (
              <Cell
                key={`cell-${index}`}
                fill={entry.color}
                className="hover:opacity-90 transition-opacity cursor-pointer"
                style={{ filter: `url(#glow-${index})` }}
              />
            ))}
          </Pie>
          <Tooltip content={<CustomTooltip theme={theme} />} />
          <Legend content={<CustomLegend theme={theme} />} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}
