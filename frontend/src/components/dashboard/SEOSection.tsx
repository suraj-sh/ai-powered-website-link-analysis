import {
    Search,
    Target,
    FileText,
    Lightbulb,
    Copy,
    Check,
} from 'lucide-react'
import { useState } from 'react'
import type { SEOImprovements } from '../../types'

interface Props {
    seo: SEOImprovements
    darkMode: boolean
}

function KeywordGroup({
    title,
    description,
    keywords,
    darkMode,
}: {
    title: string
    description: string
    keywords: string[]
    darkMode: boolean
}) {
    if (keywords.length === 0) return null

    return (
        <div>
            <h4 className={`text-sm font-semibold ${darkMode ? 'text-slate-200' : 'text-slate-800'
                }`}>
                {title}
            </h4>

            <p className="mt-1 text-xs text-slate-400">{description}</p>

            <div className="mt-3 flex flex-wrap gap-2">
                {keywords.map((keyword, index) => (
                    <span
                        key={`${keyword}-${index}`}
                        className={`rounded-lg border px-3 py-2 text-sm ${darkMode
                            ? 'border-slate-600 bg-slate-700 text-slate-200'
                            : 'border-slate-200 bg-slate-50 text-slate-700'
                            }`}
                    >
                        {keyword}
                    </span>
                ))}
            </div>
        </div>
    )
}

function CopyableText({
    label,
    value,
    darkMode,
}: {
    label: string
    value: string
    darkMode: boolean
}) {
    const [copied, setCopied] = useState(false)

    const handleCopy = async () => {
        try {
            await navigator.clipboard.writeText(value)
            setCopied(true)
            window.setTimeout(() => setCopied(false), 1800)
        } catch {
            setCopied(false)
        }
    }

    return (
        <div className={`rounded-xl border p-4 ${darkMode
            ? 'border-slate-600 bg-slate-700/60'
            : 'border-slate-200 bg-slate-50'
            }`}>
            <div className="flex items-center justify-between gap-3">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    {label}
                </p>

                <button
                    onClick={handleCopy}
                    className="inline-flex items-center gap-1.5 text-xs font-medium text-indigo-500 transition hover:text-indigo-400"
                >
                    {copied ? <Check size={14} /> : <Copy size={14} />}
                    {copied ? 'Copied' : 'Copy'}
                </button>
            </div>

            <p className={`mt-3 text-sm leading-6 ${darkMode ? 'text-slate-200' : 'text-slate-700'
                }`}>
                {value}
            </p>
        </div>
    )
}

export default function SEOSection({ seo, darkMode }: Props) {
    const cardClass = `rounded-2xl border p-6 ${darkMode
        ? 'border-slate-700 bg-slate-800'
        : 'border-slate-200 bg-white'
        }`

    const headingClass = darkMode ? 'text-slate-100' : 'text-slate-900'
    const bodyClass = darkMode ? 'text-slate-300' : 'text-slate-600'

    const iconClass = darkMode
        ? 'bg-indigo-950 text-indigo-300'
        : 'bg-indigo-50 text-indigo-600'

    return (
        <section className="mt-14">
            <div className="mb-6">
                <p className="flex items-center gap-2 text-sm font-medium text-indigo-600">
                    <Search size={16} />
                    Search engine optimisation
                </p>

                <h2 className={`mt-1 text-2xl font-bold tracking-tight ${headingClass}`}>
                    SEO Intelligence
                </h2>

                <p className={`mt-2 text-sm ${darkMode ? 'text-slate-400' : 'text-slate-500'
                    }`}>
                    Improve search visibility with targeted keywords and on-page
                    optimisation recommendations.
                </p>
            </div>

            {/* Keyword strategy */}
            <div className={cardClass}>
                <div className="mb-6 flex items-center gap-3">
                    <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${iconClass}`}>
                        <Target size={20} />
                    </div>

                    <div>
                        <h3 className={`font-semibold ${headingClass}`}>
                            Keyword strategy
                        </h3>
                        <p className={`text-xs ${darkMode ? 'text-slate-400' : 'text-slate-500'
                            }`}>
                            Recommended keywords for organic search visibility
                        </p>
                    </div>
                </div>

                <div>
                    <CopyableText
                        label="Primary keyword"
                        value={seo.primary_keyword}
                        darkMode={darkMode}
                    />

                    <p className={`mt-2 text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                        {seo.primary_keyword.length} characters
                    </p>
                </div>

                <div className="mt-6 space-y-6">
                    <KeywordGroup
                        title="Secondary keywords"
                        description="Related keywords that support the primary topic."
                        keywords={seo.secondary_keywords}
                        darkMode={darkMode}
                    />

                    <KeywordGroup
                        title="Long-tail keywords"
                        description="Specific search phrases that target more focused search intent."
                        keywords={seo.long_tail_keywords}
                        darkMode={darkMode}
                    />

                    <KeywordGroup
                        title="Business keywords"
                        description="Commercially relevant terms associated with the brand."
                        keywords={seo.business_keywords}
                        darkMode={darkMode}
                    />
                </div>
            </div>

            {/* Title optimisation */}
            <div className={`mt-5 ${cardClass}`}>
                <div className="mb-5 flex items-center gap-3">
                    <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${iconClass}`}>
                        <FileText size={20} />
                    </div>

                    <div>
                        <h3 className={`font-semibold ${headingClass}`}>
                            Title tag optimisation
                        </h3>
                        <p className={`text-xs ${darkMode ? 'text-slate-400' : 'text-slate-500'
                            }`}>
                            Improve the page title's relevance to search queries.
                        </p>
                    </div>
                </div>

                <div>
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                        Current title assessment
                    </p>
                    <p className={`mt-2 text-sm leading-6 ${bodyClass}`}>
                        {seo.title_assessment}
                    </p>
                </div>

                <div className="mt-5">
                    <CopyableText
                        label="Recommended title"
                        value={seo.recommended_title}
                        darkMode={darkMode}
                    />

                    <p className={`mt-2 text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                        {seo.recommended_title.length} characters
                    </p>
                </div>

                <div className="mt-5 grid gap-4 sm:grid-cols-2">
                    <div>
                        <p className="text-xs font-semibold text-slate-400">
                            Target keyword
                        </p>
                        <p className={`mt-2 text-sm font-medium ${darkMode ? 'text-slate-200' : 'text-slate-800'
                            }`}>
                            {seo.title_keyword}
                        </p>
                    </div>

                    <div>
                        <p className="text-xs font-semibold text-slate-400">
                            Recommended structure
                        </p>
                        <p className={`mt-2 text-sm font-medium ${darkMode ? 'text-slate-200' : 'text-slate-800'
                            }`}>
                            {seo.title_structure}
                        </p>
                    </div>
                </div>
            </div>

            {/* Meta description */}
            <div className={`mt-5 ${cardClass}`}>
                <h3 className={`font-semibold ${headingClass}`}>
                    Meta description optimisation
                </h3>

                <p className={`mt-3 text-sm leading-6 ${bodyClass}`}>
                    {seo.meta_description_assessment}
                </p>

                <div className="mt-5">
                    <CopyableText
                        label="Recommended meta description"
                        value={seo.meta_description}
                        darkMode={darkMode}
                    />

                    <p className={`mt-2 text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                        {seo.meta_description.length} characters
                    </p>
                </div>
            </div>

            {/* Supporting content */}
            <div className={`mt-5 ${cardClass}`}>
                <div className="flex items-center gap-3">
                    <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${darkMode
                        ? 'bg-amber-950 text-amber-300'
                        : 'bg-amber-50 text-amber-600'
                        }`}>
                        <Lightbulb size={20} />
                    </div>

                    <div>
                        <h3 className={`font-semibold ${headingClass}`}>
                            Supporting content opportunities
                        </h3>
                        <p className={`text-xs ${darkMode ? 'text-slate-400' : 'text-slate-500'
                            }`}>
                            Content ideas to strengthen topical relevance.
                        </p>
                    </div>
                </div>

                <ul className="mt-5 space-y-3">
                    {seo.supporting_content.map((item, index) => (
                        <li
                            key={index}
                            className={`flex gap-3 text-sm leading-6 ${bodyClass}`}
                        >
                            <span className="mt-2 h-2 w-2 shrink-0 rounded-full bg-indigo-500" />
                            {item}
                        </li>
                    ))}
                </ul>
            </div>
        </section>
    )
}