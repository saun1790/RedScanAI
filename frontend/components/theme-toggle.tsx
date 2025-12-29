'use client'

import { Moon, Sun } from 'lucide-react'
import { useTheme } from '@/contexts/ThemeContext'

export function ThemeToggle() {
  const { theme, toggleTheme } = useTheme()

  return (
    <button
      onClick={toggleTheme}
      className="w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm font-medium text-slate-300 dark:text-slate-400 hover:bg-slate-800 dark:hover:bg-slate-800/70 hover:text-white transition-colors"
    >
      <span className="flex items-center">
        {theme === 'dark' ? (
          <>
            <Moon className="h-4 w-4 mr-2 text-green-500" />
            Dark Mode
          </>
        ) : (
          <>
            <Sun className="h-4 w-4 mr-2 text-yellow-500" />
            Light Mode
          </>
        )}
      </span>
      <div className={`w-9 h-5 rounded-full transition-colors ${theme === 'dark' ? 'bg-green-600' : 'bg-slate-600'}`}>
        <div className={`w-4 h-4 rounded-full bg-white mt-0.5 transition-transform ${theme === 'dark' ? 'ml-4' : 'ml-0.5'}`} />
      </div>
    </button>
  )
}
