import type { ReactNode } from 'react'
import { useState, useRef, useEffect } from 'react'
import type { AnalysisResponse, AnalysisResult } from './types'
import AnalysisDashboard from './components/dashboard/AnalysisDashboard'
import {
  ArrowRight,
  ArrowUp,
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

type AnalysisStage =
  | 'website_extraction'
  | 'external_research'
  | 'competitor_evidence'
  | 'ai_analysis'
  | 'validation'

type ProgressStatus =
  | 'started'
  | 'completed'
  | 'failed'
  | 'fallback'

interface ProgressEvent {
  stage: AnalysisStage
  status: ProgressStatus
  message: string
}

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
        const parsed = JSON.parse(savedResult) as AnalysisResult
        return parsed.website ?? ''
      }

      return ''
    } catch {
      return ''
    }
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [progress, setProgress] = useState<ProgressEvent[]>([])

  type AnalysisOutcome = 'success' | 'partial' | 'failed'

  const [analysisOutcome, setAnalysisOutcome] =
    useState<AnalysisOutcome | null>(null)

  const totalStages = 5

  const isFallbackPipeline = progress.some(
    (item) =>
      item.stage === 'website_extraction' &&
      item.status === 'fallback'
  )

  const skippedStages = isFallbackPipeline ? 1 : 0

  const resolvedStages = progress.filter(
    (item) =>
      item.status === 'completed' ||
      item.status === 'fallback'
  ).length + skippedStages

  const progressPercentage = Math.round(
    (resolvedStages / totalStages) * 100
  )

  const displayProgressPercentage =
    analysisOutcome === 'success' || analysisOutcome === 'partial'
      ? 100
      : progressPercentage

  const [result, setResult] = useState<AnalysisResult | null>(() => {
    try {
      const savedResult = sessionStorage.getItem(STORAGE_KEY)
      return savedResult ? JSON.parse(savedResult) as AnalysisResult : null
    } catch {
      sessionStorage.removeItem(STORAGE_KEY)
      return null
    }
  })

  const [darkMode, setDarkMode] = useState(() => {
    return sessionStorage.getItem('theme') === 'dark'
  })

  const [showBackToTop, setShowBackToTop] = useState(false)

  const resultsRef = useRef<HTMLDivElement>(null)
  const progressRef = useRef<HTMLDivElement>(null)

  // Scroll to results whenever an analysis becomes available.
  useEffect(() => {
    if (result) {
      resultsRef.current?.scrollIntoView({
        behavior: 'smooth',
        block: 'start',
      })
    }
  }, [result])

  // Scroll to progress when analysis starts.
  useEffect(() => {
    if (loading) {
      progressRef.current?.scrollIntoView({
        behavior: 'smooth',
        block: 'start',
      })
    }
  }, [loading])

  // Show the back-to-top button after scrolling down.
  useEffect(() => {
    const handleScroll = () => {
      setShowBackToTop(window.scrollY > 300)
    }

    window.addEventListener('scroll', handleScroll, { passive: true })

    handleScroll()

    return () => {
      window.removeEventListener('scroll', handleScroll)
    }
  }, [])

  // Save the latest successful analysis.
  const saveResult = (data: AnalysisResult) => {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(data))
    setResult(data)
  }

  // Remove the current analysis and its saved copy.
  const handleClearResults = () => {
    setResult(null)
    sessionStorage.removeItem(STORAGE_KEY)
    setError('')
    setUrl('')
    setProgress([])
    setAnalysisOutcome(null)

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
    setProgress([])
    sessionStorage.removeItem(STORAGE_KEY)
    setLoading(true)
    setAnalysisOutcome(null)

    try {
      if (import.meta.env.VITE_USE_MOCK_DATA === 'true') {
        saveResult(mockResponse as AnalysisResult)
        return
      }

      const response = await fetch(API_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'text/event-stream',
        },
        body: JSON.stringify({
          url: validatedUrl,
        }),
      })

      // Handle ordinary HTTP errors before streaming begins.
      if (!response.ok) {
        let errorMessage = `Request failed (${response.status})`

        try {
          const errorData = await response.json()

          if (typeof errorData.detail === 'string') {
            errorMessage = errorData.detail
          } else if (typeof errorData.message === 'string') {
            errorMessage = errorData.message
          }
        } catch {
          // Keep the default HTTP error message.
        }

        throw new Error(errorMessage)
      }

      if (!response.body) {
        throw new Error(
          'The server did not provide a readable response stream.'
        )
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()

      let buffer = ''
      let receivedResult = false

      const processEvent = (eventBlock: string) => {
        let eventName = 'message'
        const dataLines: string[] = []

        for (const line of eventBlock.split(/\r?\n/)) {
          if (line.startsWith('event:')) {
            eventName = line.slice(6).trim()
          } else if (line.startsWith('data:')) {
            dataLines.push(line.slice(5).trimStart())
          }
        }

        if (dataLines.length === 0) return

        const eventData = JSON.parse(dataLines.join('\n'))

        if (eventName === 'progress') {
          const progressEvent = eventData as ProgressEvent

          setProgress((current) => [
            ...current.filter(
              (item) => item.stage !== progressEvent.stage
            ),
            progressEvent,
          ])
        }

        if (eventName === 'result') {
          const analysisResult = eventData as AnalysisResult

          saveResult(analysisResult)

          setAnalysisOutcome(
            'status' in analysisResult &&
              analysisResult.status === 'research_only'
              ? 'partial'
              : 'success'
          )

          receivedResult = true
        }

        if (eventName === 'error') {
          throw new Error(
            typeof eventData.message === 'string'
              ? eventData.message
              : 'Website analysis failed. Please try again.'
          )
        }
      }

      while (true) {
        const { value, done } = await reader.read()

        if (done) break

        buffer += decoder.decode(value, { stream: true })

        const eventBlocks = buffer.split(/\r?\n\r?\n/)

        buffer = eventBlocks.pop() ?? ''

        for (const eventBlock of eventBlocks) {
          if (eventBlock.trim()) {
            processEvent(eventBlock)
          }
        }
      }

      // Flush any remaining decoded data.
      buffer += decoder.decode()

      if (buffer.trim()) {
        processEvent(buffer)
      }

      if (!receivedResult) {
        throw new Error(
          'The server connection ended before returning an analysis result.'
        )
      }

    } catch (err) {
      setAnalysisOutcome('failed')

      const message =
        err instanceof Error ? err.message : ''

      const isNetworkError =
        message === 'Failed to fetch' ||
        message.includes('NetworkError')

      setError(
        isNetworkError
          ? "Unable to connect to the analysis service. Please try again in a moment. If the issue persists, the service may be temporarily unavailable."
          : message || 'Something went wrong. Please try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  // Add the type guard here
  const isFullAnalysis = (
    data: AnalysisResult
  ): data is AnalysisResponse => {
    return 'brand' in data && 'analysis' in data
  }

  return (
    <main
      className={`flex min-h-dvh flex-col overflow-x-clip transition-colors duration-300 ${darkMode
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
      <section className={`mx-auto flex w-full max-w-7xl flex-col items-center px-6 pb-4 pt-1 text-center ${result || loading
          ? 'min-h-[calc(100dvh-64px)]'
          : 'flex-1'
        }`}>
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
          <div className="flex min-w-0 flex-1 items-center gap-3 px-2 sm:px-4">
            <Globe size={20} className="shrink-0 text-slate-400" />

            <input
              id="website-url"
              name="websiteUrl"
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
              placeholder="Enter a website URL (e.g. google.com)"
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

        {(loading || analysisOutcome !== null) && (
          <div
            ref={progressRef}
            className={`mt-6 w-full max-w-2xl rounded-2xl border p-5 text-left ${darkMode
              ? 'border-slate-700 bg-slate-800'
              : 'border-slate-200 bg-white'
              }`}
          >
            <div className="mb-6">
              <div className="grid grid-cols-[minmax(0,1fr)_auto] items-start gap-x-2 gap-y-1">
                <h3 className={`font-semibold ${darkMode ? 'text-slate-100' : 'text-slate-900'
                  }`}>
                  {analysisOutcome === 'success'
                    ? 'Analysis completed'
                    : analysisOutcome === 'partial'
                      ? 'Analysis partially completed'
                      : analysisOutcome === 'failed'
                        ? 'Analysis failed'
                        : 'Analysing your website'}
                </h3>

                <span className={`shrink-0 whitespace-nowrap text-right text-xs font-medium ${darkMode ? 'text-indigo-400' : 'text-indigo-600'}`}>
                  {analysisOutcome === 'success'
                    ? 'All results generated'
                    : analysisOutcome === 'partial'
                      ? 'Research results available'
                      : analysisOutcome === 'failed'
                        ? 'Analysis stopped'
                        : `${resolvedStages} of ${totalStages} stages resolved`}
                </span>
              </div>

              <p className={`mt-1 text-sm ${darkMode ? 'text-slate-400' : 'text-slate-500'
                }`}>
                {analysisOutcome === 'success'
                  ? 'Website intelligence has been successfully generated.'
                  : analysisOutcome === 'partial'
                    ? 'External research was retrieved, but website analysis could not be completed.'
                    : analysisOutcome === 'failed'
                      ? 'The analysis could not be completed. See the error message above.'
                      : 'Gathering information and generating website intelligence.'}
              </p>

              <div
                className={`mt-4 h-1.5 w-full overflow-hidden rounded-full ${darkMode ? 'bg-slate-700' : 'bg-slate-100'
                  }`}
                role="progressbar"
                aria-label="Analysis progress"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={displayProgressPercentage}
              >
                <div
                  className="h-full rounded-full bg-indigo-600 transition-all duration-500 ease-out"
                  style={{ width: `${displayProgressPercentage}%` }}
                />
              </div>
            </div>

            <div className="space-y-4">
              {([
                {
                  id: 'website_extraction',
                  title: 'Website extraction',
                  description: 'Retrieving website content.',
                },
                {
                  id: 'external_research',
                  title: 'Competitor research',
                  description: 'Gathering external business information.',
                },
                {
                  id: 'competitor_evidence',
                  title: 'Focused competitor evidence',
                  description: 'Examining supporting competitor evidence.',
                },
                {
                  id: 'ai_analysis',
                  title: 'AI intelligence generation',
                  description: 'Generating SEO, services and audience insights.',
                },
                {
                  id: 'validation',
                  title: 'Validation and enrichment',
                  description: 'Validating findings and enriching competitor data.',
                },
              ] as const).map((stage, index) => {
                const stageProgress = progress.find(
                  (item) => item.stage === stage.id
                )

                const isSkipped =
                  stage.id === 'competitor_evidence' &&
                  progress.some(
                    (item) =>
                      item.stage === 'website_extraction' &&
                      item.status === 'fallback'
                  )

                const isInterrupted =
                  analysisOutcome === 'failed' &&
                  stageProgress?.status === 'started'

                const status = isSkipped
                  ? 'skipped'
                  : isInterrupted
                    ? 'interrupted'
                    : stageProgress?.status ?? 'pending'

                const isCompleted = status === 'completed'
                const isActive = status === 'started'
                const isFailed = status === 'failed'
                const isFallback = status === 'fallback'

                return (
                  <div
                    key={stage.id}
                    className="relative flex items-start gap-3 pb-5 last:pb-0"
                  >
                    {index < totalStages - 1 && (
                      <div
                        className={`absolute left-3.75 top-8 bottom-0 w-px ${isCompleted || isSkipped || isFallback
                          ? 'bg-emerald-500'
                          : darkMode
                            ? 'bg-slate-700'
                            : 'bg-slate-200'
                          }`}
                      />
                    )}
                    <div
                      className={`relative z-10 flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm font-semibold ${isCompleted
                        ? 'bg-emerald-100 text-emerald-700'
                        : isActive
                          ? 'bg-indigo-100 text-indigo-700'
                          : isFailed
                            ? 'bg-red-100 text-red-700'
                            : isFallback
                              ? 'bg-amber-100 text-amber-700'
                              : isSkipped
                                ? 'bg-slate-200 text-slate-500'
                                : darkMode
                                  ? 'bg-slate-700 text-slate-400'
                                  : 'bg-slate-100 text-slate-400'
                        }`}
                    >
                      {isCompleted ? (
                        <span>✓</span>
                      ) : isActive ? (
                        <LoaderCircle size={16} className="animate-spin" />
                      ) : isFailed ? (
                        <AlertCircle size={16} />
                      ) : (
                        <span>{index + 1}</span>
                      )}
                    </div>

                    <div
                      className={`-my-2 min-w-0 flex-1 rounded-xl px-3 py-2 transition-colors duration-300 ${isActive
                        ? darkMode
                          ? 'bg-indigo-950/50 ring-1 ring-indigo-900'
                          : 'bg-indigo-50 ring-1 ring-indigo-100'
                        : ''
                        }`}
                    >
                      <div className="grid grid-cols-[minmax(0,1fr)_auto] items-start gap-x-2 gap-y-1">
                        <p className={`text-sm font-medium ${darkMode ? 'text-slate-200' : 'text-slate-800'
                          }`}>
                          {stage.title}
                        </p>

                        <span className={`shrink-0 whitespace-nowrap text-right text-xs font-bold ${isCompleted
                          ? 'text-emerald-500'
                          : isActive
                            ? 'text-indigo-600'
                            : isFailed
                              ? 'text-red-600'
                              : isFallback
                                ? 'text-amber-600'
                                : isSkipped
                                  ? darkMode
                                    ? 'text-slate-300'
                                    : 'text-slate-600'
                                  : darkMode
                                    ? 'text-slate-400'
                                    : 'text-slate-500'
                          }`}>
                          {isCompleted
                            ? 'Completed'
                            : isInterrupted
                              ? 'Interrupted'
                              : isActive
                                ? 'In progress'
                                : isFailed
                                  ? 'Failed'
                                  : isFallback
                                    ? 'Fallback'
                                    : isSkipped
                                      ? 'Skipped'
                                      : 'Waiting'}
                        </span>
                      </div>

                      {isInterrupted ? (
                        <p className={`mt-1 text-sm leading-5 ${darkMode ? 'text-red-300' : 'text-red-600'
                          }`}>
                          The connection to the analysis server was interrupted before this
                          stage could finish.
                        </p>
                      ) : isSkipped ? (
                        <div className={`mt-3 rounded-lg border p-3 ${darkMode
                          ? 'border-slate-700 bg-slate-900/50'
                          : 'border-slate-200 bg-slate-50'
                          }`}>
                          <p className={`text-sm font-semibold ${darkMode ? 'text-slate-200' : 'text-slate-800'
                            }`}>
                            Why was this skipped?
                          </p>

                          <p className={`mt-1 text-sm leading-6 ${darkMode ? 'text-slate-300' : 'text-slate-700'
                            }`}>
                            This stage requires content extracted directly from the website.
                            Since website extraction failed, focused competitor evidence
                            verification was skipped. Competitor findings are based on
                            external research instead.
                          </p>
                        </div>
                      ) : isFallback ? (
                        <div className={`mt-3 rounded-lg border p-3 ${darkMode
                          ? 'border-amber-900/70 bg-amber-950/30'
                          : 'border-amber-200 bg-amber-50'
                          }`}>
                          <div className="flex items-start gap-2">
                            <AlertCircle
                              size={15}
                              className="mt-0.5 shrink-0 text-amber-600"
                            />

                            <div className="min-w-0">
                              <p className={`text-sm font-semibold ${darkMode ? 'text-amber-300' : 'text-amber-800'
                                }`}>
                                Using external research instead
                              </p>

                              <p className={`mt-1 text-sm leading-6 ${darkMode ? 'text-amber-200/80' : 'text-amber-700'
                                }`}>
                                We couldn't retrieve content directly from this website.
                                This may be due to access restrictions or temporary
                                network issues. We've continued with external research,
                                so some findings may be less comprehensive.
                              </p>
                            </div>
                          </div>
                        </div>
                      ) : (
                        <p className={`mt-1 text-sm ${darkMode ? 'text-slate-300' : 'text-slate-700'
                          }`}>
                          {stageProgress?.message ?? stage.description}
                        </p>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {/* Feature cards only appear before analysis */}
        {!result && (
          <>
            <div className="mt-6 grid w-full max-w-4xl grid-cols-1 gap-4 text-left sm:grid-cols-3">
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
            {isFullAnalysis(result) ? (
              <AnalysisDashboard
                result={result}
                darkMode={darkMode}
                onClearResults={handleClearResults}
              />
            ) : (
              <div className={`rounded-2xl border p-6 ${darkMode
                ? 'border-amber-900 bg-slate-800'
                : 'border-amber-200 bg-white'
                }`}>
                <h2 className="text-lg font-semibold">
                  Research completed — analysis unavailable
                </h2>

                <p className="mt-2 text-sm">
                  Website extraction failed, but external research
                  returned some results.
                </p>

                <p className="mt-2 text-sm">
                  Website: {result.website}
                </p>

                <p className="mt-4 text-sm font-medium">
                  Research results: {result.research_results.length}
                </p>

                {result.warnings.length > 0 && (
                  <ul className="mt-3 list-disc space-y-1 pl-5 text-sm">
                    {result.warnings.map((warning, index) => (
                      <li key={index}>{warning}</li>
                    ))}
                  </ul>
                )}

                <button
                  onClick={handleClearResults}
                  className="mt-5 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
                >
                  Clear results
                </button>
              </div>
            )}
          </div>
        )}
      </section>
      {showBackToTop && (
        <button
          onClick={() =>
            window.scrollTo({
              top: 0,
              behavior: 'smooth',
            })
          }
          aria-label="Back to top"
          title="Back to top"
          className={`fixed bottom-6 right-6 z-50 flex h-11 w-11 items-center justify-center rounded-full border shadow-lg transition-all duration-300 hover:-translate-y-1 ${darkMode
            ? 'border-slate-700 bg-slate-800 text-slate-200 hover:bg-slate-700'
            : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-100'
            }`}
        >
          <ArrowUp size={20} />
        </button>
      )}
      <footer
        className={`mt-auto border-t py-6 ${darkMode
          ? 'border-slate-800 text-slate-400'
          : 'border-slate-200 text-slate-500'
          }`}
      >
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-6 sm:flex-row">

          <p className="text-sm">
            © {new Date().getFullYear()} SiteIntel. All rights reserved.
          </p>

          <div className="flex items-center gap-5">
            <a
              href="https://github.com/suraj-sh/"
              target="_blank"
              rel="noopener noreferrer"
              aria-label="GitHub profile"
              className="transition-colors hover:text-indigo-500"
            >
              <svg
                role="img"
                viewBox="0 0 24 24"
                className="h-4.75 w-4.75 fill-current"
                aria-label="GitHub"
              >
                <path d="M12 .5a12 12 0 0 0-3.79 23.39c.6.11.82-.26.82-.58v-2.23c-3.34.73-4.04-1.42-4.04-1.42-.55-1.39-1.33-1.76-1.33-1.76-1.09-.75.08-.74.08-.74 1.2.08 1.83 1.23 1.83 1.23 1.07 1.83 2.81 1.3 3.5.99.11-.78.42-1.3.76-1.6-2.67-.3-5.47-1.34-5.47-5.95 0-1.32.47-2.39 1.23-3.23-.12-.3-.53-1.53.12-3.18 0 0 1-.32 3.3 1.23a11.5 11.5 0 0 1 6 0c2.29-1.55 3.29-1.23 3.29-1.23.66 1.65.25 2.88.12 3.18.77.84 1.23 1.91 1.23 3.23 0 4.62-2.8 5.64-5.48 5.94.43.37.81 1.1.81 2.22v3.29c0 .32.22.69.83.57A12 12 0 0 0 12 .5Z" />
              </svg>
            </a>

            <a
              href="https://www.linkedin.com/in/surajmhsharma/"
              target="_blank"
              rel="noopener noreferrer"
              aria-label="LinkedIn profile"
              className="transition-colors hover:text-indigo-500"
            >
              <svg
                role="img"
                viewBox="0 0 24 24"
                className="h-4.75 w-4.75 fill-current"
                aria-label="LinkedIn"
              >
                <path d="M20.45 2H3.55C2.69 2 2 2.68 2 3.52v16.96c0 .84.69 1.52 1.55 1.52h16.9c.86 0 1.55-.68 1.55-1.52V3.52c0-.84-.69-1.52-1.55-1.52ZM8.01 18.46H5.04V9h2.97v9.46ZM6.52 7.71a1.72 1.72 0 1 1 0-3.44 1.72 1.72 0 0 1 0 3.44Zm12.44 10.75h-2.96v-4.6c0-1.1-.02-2.52-1.54-2.52-1.54 0-1.78 1.2-1.78 2.44v4.68H9.72V9h2.84v1.29h.04c.4-.75 1.36-1.54 2.8-1.54 3 0 3.56 1.97 3.56 4.53v5.18Z" />
              </svg>
            </a>
          </div>

        </div>
      </footer>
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