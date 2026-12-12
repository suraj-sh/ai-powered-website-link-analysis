import {
    BriefcaseBusiness,
    Users,
    Target,
    Lightbulb,
    CheckCircle2,
    Sparkles,
} from 'lucide-react'

interface Service {
    service_name: string
    description: string
    target_industry: string
    target_customer: string
    main_benefit: string
    identification_basis: string
    source_evidence?: string | null
}

interface Props {
    services: Service[]
    darkMode: boolean
}

function ServiceCard({
    service,
    index,
    darkMode,
}: {
    service: Service
    index: number
    darkMode: boolean
}) {
    const explicitlyMentioned =
        service.identification_basis === 'explicitly_mentioned'

    return (
        <article
            className={`rounded-2xl border p-6 transition-colors ${darkMode
                ? 'border-slate-700 bg-slate-900'
                : 'border-slate-200 bg-white'
                }`}
        >
            <div className="flex flex-wrap items-center justify-between gap-3">
                <span
                    className={`text-xs font-semibold uppercase tracking-wide ${darkMode ? 'text-slate-500' : 'text-slate-400'
                        }`}
                >
                    Service {String(index + 1).padStart(2, '0')}
                </span>

                <span
                    className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-medium ${explicitlyMentioned
                        ? darkMode
                            ? 'bg-emerald-500/10 text-emerald-400'
                            : 'bg-emerald-50 text-emerald-700'
                        : darkMode
                            ? 'bg-amber-500/10 text-amber-400'
                            : 'bg-amber-50 text-amber-700'
                        }`}
                >
                    {explicitlyMentioned ? (
                        <CheckCircle2 size={13} />
                    ) : (
                        <Sparkles size={13} />
                    )}
                    {explicitlyMentioned ? 'Explicitly mentioned' : 'Inferred'}
                </span>
            </div>

            <h3
                className={`mt-5 text-lg font-semibold ${darkMode ? 'text-slate-100' : 'text-slate-900'
                    }`}
            >
                {service.service_name}
            </h3>

            <p
                className={`mt-2 text-sm leading-6 ${darkMode ? 'text-slate-400' : 'text-slate-600'
                    }`}
            >
                {service.description}
            </p>

            <div className="mt-5 grid gap-4 sm:grid-cols-2">
                <div className="flex items-start gap-3">
                    <BriefcaseBusiness
                        size={17}
                        className={`mt-0.5 shrink-0 ${darkMode ? 'text-slate-500' : 'text-slate-400'
                            }`}
                    />
                    <div>
                        <p
                            className={`text-xs font-semibold ${darkMode ? 'text-slate-500' : 'text-slate-400'
                                }`}
                        >
                            Target industry
                        </p>
                        <p
                            className={`mt-1 text-sm ${darkMode ? 'text-slate-300' : 'text-slate-700'
                                }`}
                        >
                            {service.target_industry}
                        </p>
                    </div>
                </div>

                <div className="flex items-start gap-3">
                    <Users
                        size={17}
                        className={`mt-0.5 shrink-0 ${darkMode ? 'text-slate-500' : 'text-slate-400'
                            }`}
                    />
                    <div>
                        <p
                            className={`text-xs font-semibold ${darkMode ? 'text-slate-500' : 'text-slate-400'
                                }`}
                        >
                            Target customer
                        </p>
                        <p
                            className={`mt-1 text-sm ${darkMode ? 'text-slate-300' : 'text-slate-700'
                                }`}
                        >
                            {service.target_customer}
                        </p>
                    </div>
                </div>
            </div>

            <div
                className={`mt-5 rounded-xl p-4 ${darkMode ? 'bg-indigo-500/10' : 'bg-indigo-50/60'
                    }`}
            >
                <div className="flex items-center gap-2">
                    <Target
                        size={16}
                        className={
                            darkMode ? 'text-indigo-400' : 'text-indigo-600'
                        }
                    />
                    <p
                        className={`text-xs font-semibold ${darkMode ? 'text-indigo-300' : 'text-indigo-700'
                            }`}
                    >
                        Main benefit
                    </p>
                </div>
                <p
                    className={`mt-2 text-sm leading-6 ${darkMode ? 'text-slate-300' : 'text-slate-700'
                        }`}
                >
                    {service.main_benefit}
                </p>
            </div>

            {explicitlyMentioned && service.source_evidence && (
                <div
                    className={`mt-5 border-t pt-4 ${darkMode ? 'border-slate-700' : 'border-slate-100'
                        }`}
                >
                    <div className="flex items-center gap-2">
                        <Lightbulb
                            size={15}
                            className={
                                darkMode ? 'text-slate-500' : 'text-slate-400'
                            }
                        />
                        <p
                            className={`text-xs font-semibold ${darkMode ? 'text-slate-400' : 'text-slate-500'
                                }`}
                        >
                            Website evidence
                        </p>
                    </div>
                    <blockquote
                        className={`mt-2 border-l-2 pl-3 text-sm italic leading-6 ${darkMode
                            ? 'border-slate-600 text-slate-400'
                            : 'border-slate-200 text-slate-600'
                            }`}
                    >
                        "{service.source_evidence}"
                    </blockquote>
                </div>
            )}
        </article>
    )
}

export default function ServicesSection({ services, darkMode }: Props) {
    if (!services || services.length === 0) return null

    return (
        <section className="mt-14">
            <div className="mb-6">
                <p className="flex items-center gap-2 text-sm font-medium text-indigo-500">
                    <BriefcaseBusiness size={16} />
                    Business offering analysis
                </p>

                <h2
                    className={`mt-1 text-2xl font-bold tracking-tight ${darkMode ? 'text-slate-100' : 'text-slate-900'
                        }`}
                >
                    Services & Offerings
                </h2>

                <p
                    className={`mt-2 text-sm ${darkMode ? 'text-slate-400' : 'text-slate-500'
                        }`}
                >
                    Understand what the business offers, who it serves and the value
                    each service delivers.
                </p>
            </div>

            <div
                className={`mb-5 flex items-center justify-between rounded-xl border p-4 ${darkMode
                    ? 'border-slate-700 bg-slate-900'
                    : 'border-slate-200 bg-white'
                    }`}
            >
                <span
                    className={`text-sm ${darkMode ? 'text-slate-400' : 'text-slate-600'
                        }`}
                >
                    Services identified
                </span>
                <span
                    className={`rounded-full px-3 py-1 text-sm font-semibold ${darkMode
                        ? 'bg-indigo-500/10 text-indigo-300'
                        : 'bg-indigo-50 text-indigo-700'
                        }`}
                >
                    {services.length}
                </span>
            </div>

            <div className={`grid gap-4 ${services.length === 1 ? 'grid-cols-1' : 'md:grid-cols-2'
                }`}>
                {services.map((service, index) => (
                    <ServiceCard
                        key={`${service.service_name}-${index}`}
                        service={service}
                        index={index}
                        darkMode={darkMode}
                    />
                ))}
            </div>
        </section>
    )
}