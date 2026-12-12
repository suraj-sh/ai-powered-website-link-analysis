import { useState } from 'react'
import { Copy, Check, Download, FileJson } from 'lucide-react'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism'
import type { AnalysisResponse } from '../../types'

interface Props {
    result: AnalysisResponse
    darkMode: boolean
}

export default function JsonViewer({ result, darkMode }: Props) {
    const [copied, setCopied] = useState(false)

    const formattedJson = JSON.stringify(result, null, 2)

    const handleCopy = async () => {
        try {
            await navigator.clipboard.writeText(formattedJson)
            setCopied(true)
            window.setTimeout(() => setCopied(false), 2000)
        } catch {
            setCopied(false)
        }
    }

    const handleDownload = () => {
        const blob = new Blob([formattedJson], {
            type: 'application/json',
        })

        const url = URL.createObjectURL(blob)
        const link = document.createElement('a')

        link.href = url
        link.download = `${result.brand.name
            .toLowerCase()
            .replace(/[^a-z0-9]+/g, '-')}-analysis.json`

        document.body.appendChild(link)
        link.click()
        document.body.removeChild(link)

        URL.revokeObjectURL(url)
    }

    return (
        <section className={`mt-8 overflow-hidden rounded-2xl border ${darkMode
            ? 'border-slate-700 bg-slate-900'
            : 'border-slate-200 bg-white'
            }`}>
            <div className={`flex flex-wrap items-center justify-between gap-4 border-b p-4 sm:p-5 ${darkMode ? 'border-slate-700' : 'border-slate-200'
                }`}>
                <div className="flex items-center gap-3">
                    <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${darkMode
                        ? 'bg-indigo-500/10 text-indigo-400'
                        : 'bg-indigo-50 text-indigo-600'
                        }`}>
                        <FileJson size={20} />
                    </div>

                    <div>
                        <h3 className={`font-semibold ${darkMode ? 'text-slate-100' : 'text-slate-900'
                            }`}>
                            JSON Response
                        </h3>
                        <p className={`text-xs ${darkMode ? 'text-slate-400' : 'text-slate-500'
                            }`}>
                            Raw API response · Formatted JSON
                        </p>
                    </div>
                </div>

                <div className="flex gap-2">
                    <button
                        onClick={handleCopy}
                        className={`inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm font-medium transition ${darkMode
                            ? 'border-slate-600 text-slate-200 hover:bg-slate-800'
                            : 'border-slate-200 text-slate-700 hover:bg-slate-50'
                            }`}
                    >
                        {copied ? <Check size={15} /> : <Copy size={15} />}
                        {copied ? 'Copied' : 'Copy JSON'}
                    </button>

                    <button
                        onClick={handleDownload}
                        className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-3 py-2 text-sm font-medium text-white transition hover:bg-indigo-700"
                    >
                        <Download size={15} />
                        Download
                    </button>
                </div>
            </div>

            <div className="max-h-187.5 overflow-auto bg-[#1e1e1e]">
                <SyntaxHighlighter
                    language="json"
                    style={vscDarkPlus}
                    showLineNumbers
                    wrapLongLines
                    customStyle={{
                        margin: 0,
                        padding: '24px 16px',
                        background: '#1e1e1e',
                        fontSize: '13px',
                        lineHeight: '1.7',
                    }}
                    codeTagProps={{
                        style: {
                            fontFamily: 'Consolas, Monaco, monospace',
                        },
                    }}
                >
                    {formattedJson}
                </SyntaxHighlighter>
            </div>
        </section>
    )
}