import { useState } from 'react'
import {
    Globe,
    Users,
    Search,
    BriefcaseBusiness,
    Sparkles,
    ExternalLink,
    LayoutDashboard,
    Braces,
    Trash2,
} from 'lucide-react'

import type { AnalysisResponse, Competitor } from '../../types'
import SEOSection from './SEOSection'
import SearchQuerySection from './SearchQuerySection'
import ServicesSection from './ServicesSection'
import AudienceSection from './AudienceSection'
import JsonViewer from './JsonViewer'

interface Props {
    result: AnalysisResponse
    darkMode: boolean
    onClearResults: () => void
}

function StatCard({
    icon,
    label,
    value,
    darkMode,
}: {
    icon: React.ReactNode
    label: string
    value: number
    darkMode: boolean
}) {
    return (
        <div className={`rounded-2xl border p-5 ${darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-200 bg-white'
            }`}>
            <div className={`mb-4 flex h-10 w-10 items-center justify-center rounded-xl ${darkMode
                ? 'bg-indigo-950 text-indigo-300'
                : 'bg-indigo-50 text-indigo-600'
                }`}>
                {icon}
            </div>
            <p className={`text-2xl font-bold ${darkMode ? 'text-slate-100' : 'text-slate-900'
                }`}>{value}</p>
            <p className={`mt-1 text-sm ${darkMode ? 'text-slate-400' : 'text-slate-500'
                }`}>{label}</p>
        </div>
    )
}

function CompetitorCard({
    competitor,
    darkMode,
}: {
    competitor: Competitor
    darkMode: boolean
}) {
    const researched = competitor.evidence_type === 'researched'

    return (
        <article className={`rounded-2xl border p-5 transition hover:border-indigo-300 hover:shadow-md ${darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-200 bg-white'
            }`}>
            <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                    <h3 className={`text-lg font-semibold ${darkMode ? 'text-slate-100' : 'text-slate-900'
                        }`}>
                        {competitor.name}
                    </h3>
                    {competitor.website ? (
                        <a
                            href={competitor.website}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="mt-1 inline-flex items-center gap-1 text-xs text-indigo-600 transition hover:text-indigo-500 dark:text-indigo-400 dark:hover:text-indigo-300"
                        >
                            Visit website
                            <ExternalLink size={12} />
                        </a>
                    ) : (
                        <p className="mt-1 text-xs text-slate-400">
                            Website not verified
                        </p>
                    )}
                </div>

                <span className={`rounded-full px-3 py-1 text-xs font-medium ${researched
                    ? darkMode
                        ? 'bg-emerald-950 text-emerald-300'
                        : 'bg-emerald-50 text-emerald-700'
                    : darkMode
                        ? 'bg-amber-950 text-amber-300'
                        : 'bg-amber-50 text-amber-700'
                    }`}>
                    {researched ? 'Researched' : 'AI suggested'}
                </span>
            </div>

            <p className={`mt-4 text-sm leading-6 ${darkMode ? 'text-slate-300' : 'text-slate-600'
                }`}>
                {competitor.overview}
            </p>

            <div className={`mt-4 rounded-xl p-4 ${darkMode ? 'bg-slate-700/60' : 'bg-slate-50'
                }`}>
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                    Why this competitor matters
                </p>
                <p className={`mt-2 text-sm leading-6 ${darkMode ? 'text-slate-300' : 'text-slate-600'
                    }`}>
                    {competitor.reason_for_relevance}
                </p>
            </div>

            {(competitor.strengths.length > 0 ||
                competitor.weaknesses_or_gaps.length > 0) && (
                    <div className="mt-4 grid gap-4 sm:grid-cols-2">
                        {competitor.strengths.length > 0 && (
                            <div>
                                <p className={`mb-2 text-xs font-semibold ${darkMode ? 'text-slate-200' : 'text-slate-700'
                                    }`}>
                                    Strengths
                                </p>
                                <ul className="space-y-1">
                                    {competitor.strengths.map((item, index) => (
                                        <li key={index} className={`text-sm leading-5 ${darkMode ? 'text-slate-400' : 'text-slate-500'
                                            }`}>
                                            • {item}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        )}

                        {competitor.weaknesses_or_gaps.length > 0 && (
                            <div>
                                <p className={`mb-2 text-xs font-semibold ${darkMode ? 'text-slate-200' : 'text-slate-700'
                                    }`}>
                                    Weaknesses / gaps
                                </p>
                                <ul className="space-y-1">
                                    {competitor.weaknesses_or_gaps.map((item, index) => (
                                        <li key={index} className={`text-sm leading-5 ${darkMode ? 'text-slate-400' : 'text-slate-500'
                                            }`}>
                                            • {item}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        )}
                    </div>
                )}

            {competitor.sources.length > 0 && (
                <div className={`mt-4 border-t pt-4 ${darkMode ? 'border-slate-700' : 'border-slate-100'
                    }`}>
                    <p className={`mb-2 text-xs font-semibold ${darkMode ? 'text-slate-200' : 'text-slate-700'
                        }`}>
                        Research sources
                    </p>
                    <p className={`text-sm ${darkMode ? 'text-slate-400' : 'text-slate-500'
                        }`}>
                        {competitor.sources.length} source(s) available
                    </p>
                </div>
            )}
        </article>
    )
}

export default function AnalysisDashboard({ result, darkMode, onClearResults }: Props) {
    const { brand, analysis, website } = result

    const {
        competitor_analysis,
        target_search_queries,
        top_services,
        target_audience,
    } = analysis

    const audienceCount =
        target_audience.primary_audience.length +
        target_audience.secondary_audience.length

    const [view, setView] = useState<'dashboard' | 'json'>('dashboard')

    return (
        <section className="mx-auto mt-16 w-full max-w-6xl text-left">
            {/* View switcher */}
            <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
                <div>
                    <h2 className={`text-lg font-semibold ${darkMode ? 'text-slate-100' : 'text-slate-900'
                        }`}>
                        Analysis Results
                    </h2>
                    <p className={`mt-1 text-sm ${darkMode ? 'text-slate-400' : 'text-slate-500'
                        }`}>
                        Explore insights or inspect the raw API response.
                    </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                    {/* Dashboard / JSON switcher */}
                    <div className={`inline-flex rounded-xl border p-1 ${darkMode
                        ? 'border-slate-700 bg-slate-800'
                        : 'border-slate-200 bg-white'
                        }`}>
                        <button
                            onClick={() => setView('dashboard')}
                            className={`inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition ${view === 'dashboard'
                                ? 'bg-indigo-600 text-white shadow-sm'
                                : darkMode
                                    ? 'text-slate-300 hover:bg-slate-700'
                                    : 'text-slate-600 hover:bg-slate-50'
                                }`}
                        >
                            <LayoutDashboard size={16} />
                            Dashboard
                        </button>

                        <button
                            onClick={() => setView('json')}
                            className={`inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition ${view === 'json'
                                ? 'bg-indigo-600 text-white shadow-sm'
                                : darkMode
                                    ? 'text-slate-300 hover:bg-slate-700'
                                    : 'text-slate-600 hover:bg-slate-50'
                                }`}
                        >
                            <Braces size={16} />
                            JSON
                        </button>
                    </div>

                    {/* Clear results */}
                    <button
                        onClick={onClearResults}
                        className={`inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-sm font-medium transition ${darkMode
                            ? 'border-slate-700 bg-slate-800 text-slate-300 hover:border-red-800 hover:bg-red-950 hover:text-red-300'
                            : 'border-slate-200 bg-white text-slate-600 hover:border-red-200 hover:bg-red-50 hover:text-red-600'
                            }`}
                    >
                        <Trash2 size={15} />
                        Clear
                    </button>
                </div>
            </div>

            {view === 'dashboard' && (
                <>
                    {/* Brand overview */}
                    <div className={`rounded-3xl border p-6 shadow-sm sm:p-8 ${darkMode
                        ? 'border-slate-700 bg-slate-800'
                        : 'border-slate-200 bg-white'
                        }`}>
                        <div className="flex flex-wrap items-center gap-2 text-sm text-indigo-600">
                            <Sparkles size={16} />
                            Website analysis complete
                        </div>

                        <div className="mt-5 flex flex-col justify-between gap-5 sm:flex-row sm:items-start">
                            <div>
                                <h2 className={`text-3xl font-bold tracking-tight sm:text-4xl ${darkMode ? 'text-slate-100' : 'text-slate-900'
                                    }`}>
                                    {brand.name}
                                </h2>
                                <p className="mt-2 text-sm font-medium text-indigo-600">
                                    {brand.category}
                                </p>
                            </div>

                            <a
                                href={website}
                                target="_blank"
                                rel="noopener noreferrer"
                                className={`inline-flex items-center gap-2 text-sm transition hover:text-indigo-500 ${darkMode ? 'text-slate-400' : 'text-slate-500'
                                    }`}
                            >
                                <Globe size={16} />
                                {new URL(website).hostname}
                                <ExternalLink size={14} />
                            </a>
                        </div>

                        <p className={`mt-5 max-w-4xl text-sm leading-7 ${darkMode ? 'text-slate-300' : 'text-slate-600'
                            }`}>
                            {brand.summary}
                        </p>

                        <div className={`mt-6 border-t pt-5 ${darkMode ? 'border-slate-700' : 'border-slate-100'
                            }`}>
                            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                                Market positioning
                            </p>
                            <p className={`mt-2 text-sm leading-7 ${darkMode ? 'text-slate-300' : 'text-slate-600'
                                }`}>
                                {competitor_analysis.brand_overview}
                            </p>
                        </div>
                    </div>

                    {/* Overview statistics */}
                    <div className="mt-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
                        <StatCard icon={<Globe size={19} />} label="Competitors identified" value={competitor_analysis.competitors.length} darkMode={darkMode} />
                        <StatCard icon={<Search size={19} />} label="Search queries" value={target_search_queries.length} darkMode={darkMode} />
                        <StatCard icon={<BriefcaseBusiness size={19} />} label="Services identified" value={top_services.length} darkMode={darkMode} />
                        <StatCard icon={<Users size={19} />} label="Audience segments" value={audienceCount} darkMode={darkMode} />
                    </div>

                    {/* Competitor intelligence */}
                    <div className="mt-12">
                        <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
                            <div>
                                <p className="text-sm font-medium text-indigo-600">
                                    Competitive landscape
                                </p>
                                <h2 className={`mt-1 text-2xl font-bold tracking-tight ${darkMode ? 'text-slate-100' : 'text-slate-900'
                                    }`}>
                                    Competitor intelligence
                                </h2>
                                <p className={`mt-2 text-sm ${darkMode ? 'text-slate-400' : 'text-slate-500'
                                    }`}>
                                    Understand the businesses competing for the same audience.
                                </p>
                            </div>

                            <span className={`rounded-full px-3 py-1.5 text-xs font-medium ${darkMode
                                ? 'bg-slate-800 text-slate-300'
                                : 'bg-slate-100 text-slate-600'
                                }`}>
                                {competitor_analysis.competitors.length} competitors
                            </span>
                        </div>

                        <div className="grid gap-4 lg:grid-cols-2">
                            {competitor_analysis.competitors.map((competitor, index) => (
                                <CompetitorCard
                                    key={`${competitor.name}-${index}`}
                                    competitor={competitor}
                                    darkMode={darkMode}
                                />
                            ))}
                        </div>
                    </div>

                    {/* Brand strengths, competitive advantages and opportunities */}
                    <div className="mt-12 grid gap-5 lg:grid-cols-3">
                        {/* Brand strengths */}
                        <div className={`rounded-2xl border p-6 ${darkMode
                            ? 'border-slate-700 bg-slate-800'
                            : 'border-slate-200 bg-white'
                            }`}>
                            <h3 className={`font-semibold ${darkMode ? 'text-slate-100' : 'text-slate-900'
                                }`}>
                                Brand strengths
                            </h3>

                            <ul className="mt-4 space-y-3">
                                {competitor_analysis.brand_strengths.map((item, index) => (
                                    <li key={index} className={`flex gap-3 text-sm leading-6 ${darkMode ? 'text-slate-300' : 'text-slate-600'
                                        }`}>
                                        <span className="mt-2 h-2 w-2 shrink-0 rounded-full bg-emerald-500" />
                                        {item}
                                    </li>
                                ))}
                            </ul>
                        </div>

                        {/* Competitive advantages */}
                        <div className={`rounded-2xl border p-6 ${darkMode
                            ? 'border-slate-700 bg-slate-800'
                            : 'border-slate-200 bg-white'
                            }`}>
                            <h3 className={`font-semibold ${darkMode ? 'text-slate-100' : 'text-slate-900'
                                }`}>
                                Competitive advantages
                            </h3>

                            <ul className="mt-4 space-y-3">
                                {competitor_analysis.competitive_advantages.length > 0 ? (
                                    competitor_analysis.competitive_advantages.map((item, index) => (
                                        <li key={index} className={`flex gap-3 text-sm leading-6 ${darkMode ? 'text-slate-300' : 'text-slate-600'
                                            }`}>
                                            <span className="mt-2 h-2 w-2 shrink-0 rounded-full bg-violet-500" />
                                            {item}
                                        </li>
                                    ))
                                ) : (
                                    <li className={`text-sm ${darkMode ? 'text-slate-400' : 'text-slate-500'
                                        }`}>
                                        No distinct competitive advantages identified.
                                    </li>
                                )}
                            </ul>
                        </div>

                        {/* Growth opportunities */}
                        <div className={`rounded-2xl border p-6 ${darkMode
                            ? 'border-slate-700 bg-slate-800'
                            : 'border-slate-200 bg-white'
                            }`}>
                            <h3 className={`font-semibold ${darkMode ? 'text-slate-100' : 'text-slate-900'
                                }`}>
                                Growth opportunities
                            </h3>

                            <ul className="mt-4 space-y-3">
                                {competitor_analysis.opportunities.map((item, index) => (
                                    <li key={index} className={`flex gap-3 text-sm leading-6 ${darkMode ? 'text-slate-300' : 'text-slate-600'
                                        }`}>
                                        <span className="mt-2 h-2 w-2 shrink-0 rounded-full bg-indigo-500" />
                                        {item}
                                    </li>
                                ))}
                            </ul>
                        </div>
                    </div>

                    {/* Remaining analysis sections */}
                    <SEOSection seo={analysis.seo_improvements} darkMode={darkMode} />
                    <SearchQuerySection queries={analysis.target_search_queries} darkMode={darkMode} />
                    <ServicesSection services={analysis.top_services} darkMode={darkMode} />
                    <AudienceSection audience={analysis.target_audience} darkMode={darkMode} />
                </>
            )}

            {view === 'json' && <JsonViewer result={result} darkMode={darkMode} />}

        </section>
    )
}