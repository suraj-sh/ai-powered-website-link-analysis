import type { ReactNode } from 'react'
import { useState, useRef, useEffect } from 'react'
import type { AnalysisResponse } from './types'
import AnalysisDashboard from './components/dashboard/AnalysisDashboard'
import {
  ArrowRight,
  Globe,
  Search,
  Sparkles,
  ChartNoAxesCombined,
  ShieldCheck,
  Zap,
  LoaderCircle,
  AlertCircle,
  Moon,
  Sun
} from 'lucide-react'
import mockResponse from './mocks/unacademy-response.json'

const API_URL = import.meta.env.VITE_API_URL
const STORAGE_KEY = 'siteintel_analysis'

function validateWebsiteUrl(input: string): {
  url: string | null
  error: string
} {
  const value = input.trim()

  if (/\s/.test(value)) {
    return {
      url: null,
      error: 'A website URL cannot contain spaces.',
    }
  }

  // Add HTTPS when no protocol is provided.
  const normalizedUrl = /^https?:\/\//i.test(value)
    ? value
    : `https://${value}`

  let parsedUrl: URL

  try {
    parsedUrl = new URL(normalizedUrl)
  } catch {
    return {
      url: null,
      error: 'Please enter a valid website URL.',
    }
  }

  if (!['http:', 'https:'].includes(parsedUrl.protocol)) {
    return {
      url: null,
      error: 'Only HTTP and HTTPS websites are supported.',
    }
  }

  if (!parsedUrl.hostname || parsedUrl.hostname === 'localhost') {
    return {
      url: null,
      error: 'Please enter a valid public website domain.',
    }
  }

  if (parsedUrl.username || parsedUrl.password) {
    return {
      url: null,
      error: 'Website URLs containing login credentials are not supported.',
    }
  }

  const hostname = parsedUrl.hostname

  if (
    !hostname.includes('.') ||
    hostname.startsWith('.') ||
    hostname.endsWith('.') ||
    hostname.split('.').some(
      (label) =>
        !label ||
        label.length > 63 ||
        !/^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$/i.test(label)
    )
  ) {
    return {
      url: null,
      error: 'Enter a valid domain, such as example.com.',
    }
  }

  return {
    url: parsedUrl.toString(),
    error: '',
  }
}

function App() {
  const [url, setUrl] = useState(() => {
    try {
      const savedResult = sessionStorage.getItem(STORAGE_KEY)

      if (savedResult) {
        const parsed = JSON.parse(savedResult) as AnalysisResponse
        return parsed.website ?? ''
      }

      return ''
    } catch {
      return ''
    }
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [result, setResult] = useState<AnalysisResponse | null>(() => {
    try {
      const savedResult = sessionStorage.getItem(STORAGE_KEY)
      return savedResult ? JSON.parse(savedResult) as AnalysisResponse : null
    } catch {
      sessionStorage.removeItem(STORAGE_KEY)
      return null
    }
  })

  const [darkMode, setDarkMode] = useState(() => {
    return sessionStorage.getItem('theme') === 'dark'
  })

  const resultsRef = useRef<HTMLDivElement>(null)

  // Scroll to results whenever an analysis becomes available.
  useEffect(() => {
    if (result) {
      resultsRef.current?.scrollIntoView({
        behavior: 'smooth',
        block: 'start',
      })
    }
  }, [result])

  // Save the latest successful analysis.
  const saveResult = (data: AnalysisResponse) => {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(data))
    setResult(data)
  }

  // Remove the current analysis and its saved copy.
  const handleClearResults = () => {
    setResult(null)
    sessionStorage.removeItem(STORAGE_KEY)
    setError('')
    setUrl('')

    window.scrollTo({
      top: 0,
      behavior: 'smooth',
    })
  }

  const handleAnalyze = async () => {
    const validation = validateWebsiteUrl(url)

    if (!validation.url) {
      setError(validation.error)
      return
    }

    const validatedUrl = validation.url

    setError('')
    setResult(null)
    sessionStorage.removeItem(STORAGE_KEY)
    setLoading(true)

    try {
      if (import.meta.env.VITE_USE_MOCK_DATA === 'true') {
        saveResult(mockResponse as AnalysisResponse)
        return
      }

      const response = await fetch(API_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          url: validatedUrl,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          data.detail || data.message || `Request failed (${response.status})`
        )
      }

      saveResult(data as AnalysisResponse)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Something went wrong. Please try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <main
      className={`min-h-screen overflow-x-hidden transition-colors duration-300 ${darkMode
        ? 'bg-slate-950 text-slate-100'
        : 'bg-slate-50 text-slate-900'
        }`}
    >
      {/* Navigation */}
      <nav className="mx-auto flex w-full max-w-7xl items-center justify-between px-6 py-3">
        <div className="flex shrink-0 items-center gap-1">
          <div className="flex h-10 w-10 items-center justify-center overflow-hidden rounded-xl">
            <img
              src="/favicon.svg"
              alt="SiteIntel logo"
              className="h-full w-full object-contain"
            />
          </div>

          <span
            className={`text-xl font-bold tracking-tight ${darkMode ? 'text-slate-100' : 'text-slate-900'
              }`}
          >
            Site<span className="text-indigo-600">Intel</span>
          </span>
        </div>

        <div className="flex items-center gap-3">
          <span
            className={`hidden rounded-full border px-4 py-2 text-xs font-medium sm:inline-flex ${darkMode
              ? 'border-slate-700 bg-slate-800 text-slate-300'
              : 'border-slate-200 bg-white text-slate-600'
              }`}
          >
            AI-Powered Website Intelligence
          </span>

          <button
            onClick={() => {
              setDarkMode((prev) => {
                const next = !prev
                sessionStorage.setItem('theme', next ? 'dark' : 'light')
                return next
              })
            }}
            aria-label={
              darkMode ? 'Switch to light theme' : 'Switch to dark theme'
            }
            title={darkMode ? 'Switch to light theme' : 'Switch to dark theme'}
            className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border transition ${darkMode
              ? 'border-slate-700 bg-slate-800 text-slate-200 hover:bg-slate-700'
              : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-100'
              }`}
          >
            {darkMode ? <Sun size={19} /> : <Moon size={19} />}
          </button>
        </div>
      </nav>

      {/* Landing page / Search */}
      <section className="mx-auto flex min-h-[calc(100svh-64px)] max-w-7xl flex-col items-center px-6 pb-4 pt-1 text-center">
        <div
          className={`mb-3 inline-flex items-center gap-2 rounded-full border px-4 py-1.5 text-sm font-medium ${darkMode
            ? 'border-indigo-900 bg-indigo-950 text-indigo-300'
            : 'border-indigo-100 bg-indigo-50 text-indigo-700'
            }`}
        >
          <Sparkles size={15} />
          Understand your digital competition
        </div>

        <h1
          className={`max-w-4xl text-4xl font-bold leading-tight tracking-tight sm:text-5xl lg:text-5xl ${darkMode ? 'text-slate-100' : 'text-slate-900'
            }`}
        >
          Turn any website into
          <span className="block text-indigo-600">
            actionable intelligence.
          </span>
        </h1>

        <p
          className={`mt-3 max-w-2xl text-base leading-6 sm:text-lg ${darkMode ? 'text-slate-400' : 'text-slate-500'
            }`}
        >
          Discover competitors, uncover SEO opportunities, explore
          target audiences and understand the market around any website
          — powered by AI.
        </p>

        {/* URL input */}
        <div
          className={`mt-7 w-full max-w-2xl rounded-2xl border p-2 shadow-lg sm:flex sm:items-center ${darkMode
            ? 'border-slate-700 bg-slate-800 shadow-black/20'
            : 'border-slate-200 bg-white shadow-slate-200/60'
            }`}
        >
          <div className="flex flex-1 items-center gap-3 px-4">
            <Globe size={20} className="shrink-0 text-slate-400" />

            <input
              type="text"
              value={url}
              aria-invalid={!!error}
              aria-describedby={error ? 'url-error' : undefined}
              onChange={(event) => {
                setUrl(event.target.value)

                if (error) {
                  setError('')
                }
              }}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && !loading) handleAnalyze()
              }}
              placeholder="Enter a website URL (e.g. https://example.com)"
              disabled={loading}
              className={`h-12 w-full min-w-0 bg-transparent text-sm outline-none placeholder:text-slate-400 disabled:opacity-60 ${darkMode
                ? 'text-slate-100 placeholder:text-slate-500'
                : 'text-slate-900 placeholder:text-slate-400'
                }`}
            />
          </div>

          <button
            onClick={handleAnalyze}
            disabled={!url.trim() || loading}
            className="mt-2 flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-6 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50 sm:mt-0 sm:w-auto"
          >
            {loading ? (
              <>
                <LoaderCircle size={17} className="animate-spin" />
                Analysing...
              </>
            ) : (
              <>
                Analyse website
                <ArrowRight size={17} />
              </>
            )}
          </button>
        </div>

        <p
          className={`mt-3 text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'
            }`}
        >
          {import.meta.env.VITE_USE_MOCK_DATA === 'true'
            ? 'Demo mode: Displays the included Unacademy sample analysis. No live analysis is performed.'
            : 'No account required. Enter a publicly accessible website.'}
        </p>

        {error && (
          <div
            className={`mt-5 flex w-full max-w-2xl items-start gap-3 rounded-xl border p-4 text-left text-sm ${darkMode
              ? 'border-red-900 bg-red-950 text-red-300'
              : 'border-red-200 bg-red-50 text-red-700'
              }`}
          >
            <AlertCircle size={18} className="mt-0.5 shrink-0" />
            <p>{error}</p>
          </div>
        )}

        {loading && (
          <p
            className={`mt-5 text-sm ${darkMode ? 'text-slate-400' : 'text-slate-500'
              }`}
          >
            Fetching website content and generating intelligence. This may
            take a little while.
          </p>
        )}

        {/* Feature cards only appear before analysis */}
        {!result && (
          <>
            <div className="mt-9 grid w-full max-w-4xl grid-cols-1 gap-4 text-left sm:grid-cols-3">
              <FeatureCard
                icon={<Search size={20} />}
                title="Competitor Research"
                description="Discover relevant competitors and understand their market positioning."
                darkMode={darkMode}
              />

              <FeatureCard
                icon={<ChartNoAxesCombined size={20} />}
                title="SEO Intelligence"
                description="Identify keyword opportunities and practical SEO improvements."
                darkMode={darkMode}
              />

              <FeatureCard
                icon={<ShieldCheck size={20} />}
                title="Audience Insights"
                description="Understand target audiences, industries and customer needs."
                darkMode={darkMode}
              />
            </div>

            <div
              className={`mt-6 flex items-center gap-2 text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'
                }`}
            >
              <Zap size={14} />
              Powered by AI and web research
            </div>
          </>
        )}

        {/* Analysis results */}
        {result && (
          <div
            ref={resultsRef}
            className="mt-10 w-full max-w-7xl scroll-mt-6 text-left"
          >

            <AnalysisDashboard result={result} darkMode={darkMode} onClearResults={handleClearResults} />
          </div>
        )}
      </section>
    </main>
  )
}

function FeatureCard({
  icon,
  title,
  description,
  darkMode,
}: {
  icon: ReactNode
  title: string
  description: string
  darkMode: boolean
}) {
  return (
    <div
      className={`rounded-2xl border p-4 transition hover:-translate-y-1 hover:shadow-lg ${darkMode
        ? 'border-slate-700 bg-slate-800 hover:shadow-black/20'
        : 'border-slate-200 bg-white hover:shadow-slate-200/50'
        }`}
    >
      <div
        className={`mb-3 flex h-10 w-10 items-center justify-center rounded-xl ${darkMode
          ? 'bg-indigo-950 text-indigo-300'
          : 'bg-indigo-50 text-indigo-600'
          }`}
      >
        {icon}
      </div>

      <h3
        className={`font-semibold ${darkMode ? 'text-slate-100' : 'text-slate-900'
          }`}
      >
        {title}
      </h3>

      <p
        className={`mt-2 text-sm leading-6 ${darkMode ? 'text-slate-400' : 'text-slate-500'
          }`}
      >
        {description}
      </p>
    </div>
  )
}

export default App