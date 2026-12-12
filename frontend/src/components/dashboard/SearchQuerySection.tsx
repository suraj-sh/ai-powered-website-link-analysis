import { useState } from 'react'
import {
    Search,
    Copy,
    Check,
    Target,
    Users,
    Lightbulb,
} from 'lucide-react'

interface SearchQuery {
    query: string
    platforms: string[]
    intent: string
    business_relevance: string
    target_audience: string
}

interface Props {
    queries: SearchQuery[]
    darkMode: boolean
}

const platformStyles: Record<string, string> = {
    Google: 'bg-blue-50 text-blue-700 border-blue-100',
    Facebook: 'bg-indigo-50 text-indigo-700 border-indigo-100',
    Instagram: 'bg-pink-50 text-pink-700 border-pink-100',
    LinkedIn: 'bg-sky-50 text-sky-700 border-sky-100',
    X: 'bg-slate-100 text-slate-800 border-slate-200',
}

const darkPlatformStyles: Record<string, string> = {
    Google: 'bg-blue-950 text-blue-300 border-blue-900',
    Facebook: 'bg-indigo-950 text-indigo-300 border-indigo-900',
    Instagram: 'bg-pink-950 text-pink-300 border-pink-900',
    LinkedIn: 'bg-sky-950 text-sky-300 border-sky-900',
    X: 'bg-slate-700 text-slate-200 border-slate-600',
}

function QueryCard({
    item,
    index,
    darkMode,
}: {
    item: SearchQuery
    index: number
    darkMode: boolean
}) {
    const [copied, setCopied] = useState(false)

    const handleCopy = async () => {
        try {
            await navigator.clipboard.writeText(item.query)
            setCopied(true)
            window.setTimeout(() => setCopied(false), 1800)
        } catch {
            setCopied(false)
        }
    }

    return (
        <article className={`rounded-2xl border p-5 ${darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-200 bg-white'
            }`}>
            <div className="flex flex-wrap items-center justify-between gap-3">
                <span className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                    Query {String(index + 1).padStart(2, '0')}
                </span>

                <div className="flex flex-wrap gap-2">
                    {item.platforms.map((platform) => (
                        <span
                            key={platform}
                            className={`rounded-full border px-3 py-1 text-xs font-medium ${(darkMode ? darkPlatformStyles : platformStyles)[platform] ??
                                (darkMode
                                    ? 'border-slate-600 bg-slate-700 text-slate-200'
                                    : 'border-slate-200 bg-slate-50 text-slate-700')
                                }`}
                        >
                            {platform}
                        </span>
                    ))}
                </div>
            </div>

            <div className="mt-5 flex items-start justify-between gap-3">
                <h3 className={`text-base font-semibold leading-7 ${darkMode ? 'text-slate-100' : 'text-slate-900'
                    }`}>
                    {item.query}
                </h3>

                <button
                    onClick={handleCopy}
                    aria-label="Copy search query"
                    className={`shrink-0 inline-flex items-center gap-1.5 rounded-lg px-2 py-2 text-xs font-medium text-indigo-500 transition ${darkMode ? 'hover:bg-slate-700' : 'hover:bg-indigo-50'
                        }`}
                >
                    {copied ? (
                        <>
                            <Check size={15} />
                            Copied
                        </>
                    ) : (
                        <>
                            <Copy size={15} />
                            Copy
                        </>
                    )}
                </button>
            </div>

            <p className={`mt-2 text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                {item.query.length} characters
            </p>

            <div className="mt-5">
                <span className={`inline-flex rounded-lg px-3 py-1.5 text-xs font-medium ${darkMode
                    ? 'bg-indigo-950 text-indigo-300'
                    : 'bg-indigo-50 text-indigo-700'
                    }`}>
                    {item.intent}
                </span>
            </div>

            <div className={`mt-5 space-y-4 border-t pt-4 ${darkMode ? 'border-slate-700' : 'border-slate-100'
                }`}>
                <div className="flex items-start gap-3">
                    <Users size={17} className="mt-0.5 shrink-0 text-slate-400" />
                    <div>
                        <p className="text-xs font-semibold text-slate-400">
                            Target audience
                        </p>
                        <p className={`mt-1 text-sm leading-6 ${darkMode ? 'text-slate-200' : 'text-slate-700'
                            }`}>
                            {item.target_audience}
                        </p>
                    </div>
                </div>

                <div className="flex items-start gap-3">
                    <Lightbulb size={17} className="mt-0.5 shrink-0 text-slate-400" />
                    <div>
                        <p className="text-xs font-semibold text-slate-400">
                            Business relevance
                        </p>
                        <p className={`mt-1 text-sm leading-6 ${darkMode ? 'text-slate-300' : 'text-slate-600'
                            }`}>
                            {item.business_relevance}
                        </p>
                    </div>
                </div>
            </div>
        </article>
    )
}

export default function SearchQuerySection({ queries, darkMode }: Props) {
    if (!queries || queries.length === 0) return null

    return (
        <section className="mt-14">
            <div className="mb-6">
                <p className="flex items-center gap-2 text-sm font-medium text-indigo-600">
                    <Search size={16} />
                    Search behaviour analysis
                </p>

                <h2 className={`mt-1 text-2xl font-bold tracking-tight ${darkMode ? 'text-slate-100' : 'text-slate-900'
                    }`}>
                    Search Query Strategy
                </h2>

                <p className={`mt-2 text-sm ${darkMode ? 'text-slate-400' : 'text-slate-500'
                    }`}>
                    Discover relevant search phrases, understand user intent and
                    identify opportunities across digital platforms.
                </p>
            </div>

            <div className={`mb-5 flex items-center gap-3 rounded-xl border p-4 ${darkMode
                ? 'border-indigo-900 bg-indigo-950/50'
                : 'border-indigo-100 bg-indigo-50/60'
                }`}>
                <Target size={20} className="shrink-0 text-indigo-500" />
                <p className={`text-sm leading-6 ${darkMode ? 'text-slate-300' : 'text-slate-700'
                    }`}>
                    These queries are AI-generated recommendations based on the
                    analysed brand and its target audience.
                </p>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
                {queries.map((item, index) => (
                    <QueryCard
                        key={`${item.query}-${index}`}
                        item={item}
                        index={index}
                        darkMode={darkMode}
                    />
                ))}
            </div>
        </section>
    )
}