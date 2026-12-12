import {
    Users,
    BriefcaseBusiness,
    MapPin,
    Target,
    Heart,
    AlertCircle,
    Lightbulb,
} from 'lucide-react'

interface AudienceProfile {
    audience: string
    business_type: string
    requirement: string
    customer_needs: string[]
    challenges: string[]
    interests: string[]
}

interface TargetAudience {
    primary_audience: AudienceProfile[]
    secondary_audience: AudienceProfile[]
    industries: string[]
    business_types: string[]
    geographical_focus: string[]
    customer_needs: string[]
    recommended_marketing_segments: string[]
}

interface Props {
    audience: TargetAudience
    darkMode: boolean
}

function TagList({
    items,
    darkMode,
}: {
    items: string[]
    darkMode: boolean
}) {
    if (!items?.length) return null

    return (
        <div className="flex flex-wrap gap-2">
            {items.map((item, index) => (
                <span
                    key={`${item}-${index}`}
                    className={`rounded-lg border px-3 py-1.5 text-xs font-medium ${darkMode
                        ? 'border-slate-700 bg-slate-800 text-slate-300'
                        : 'border-slate-200 bg-slate-50 text-slate-700'
                        }`}
                >
                    {item}
                </span>
            ))}
        </div>
    )
}

function AudienceCard({
    profile,
    type,
    darkMode,
}: {
    profile: AudienceProfile
    type: 'Primary' | 'Secondary'
    darkMode: boolean
}) {
    return (
        <article
            className={`rounded-2xl border p-6 transition-colors ${darkMode
                ? 'border-slate-700 bg-slate-900'
                : 'border-slate-200 bg-white'
                }`}
        >
            <div className="flex items-center justify-between gap-3">
                <span
                    className={`rounded-full px-3 py-1.5 text-xs font-medium ${type === 'Primary'
                        ? darkMode
                            ? 'bg-indigo-500/10 text-indigo-300'
                            : 'bg-indigo-50 text-indigo-700'
                        : darkMode
                            ? 'bg-slate-800 text-slate-300'
                            : 'bg-slate-100 text-slate-700'
                        }`}
                >
                    {type} audience
                </span>
            </div>

            <h3
                className={`mt-4 text-lg font-semibold ${darkMode ? 'text-slate-100' : 'text-slate-900'
                    }`}
            >
                {profile.audience}
            </h3>

            <p
                className={`mt-2 text-sm ${darkMode ? 'text-slate-400' : 'text-slate-500'
                    }`}
            >
                {profile.business_type}
            </p>

            <div
                className={`mt-5 rounded-xl p-4 ${darkMode ? 'bg-slate-800' : 'bg-slate-50'
                    }`}
            >
                <p
                    className={`text-xs font-semibold uppercase tracking-wide ${darkMode ? 'text-slate-500' : 'text-slate-400'
                        }`}
                >
                    Primary requirement
                </p>
                <p
                    className={`mt-2 text-sm leading-6 ${darkMode ? 'text-slate-300' : 'text-slate-700'
                        }`}
                >
                    {profile.requirement}
                </p>
            </div>


            <div className="mt-5 grid grid-cols-1 gap-4">
                {profile.customer_needs?.length > 0 && (
                    <div className={`rounded-xl border p-4 ${darkMode
                        ? 'border-slate-700 bg-slate-800/50'
                        : 'border-slate-200 bg-white'
                        }`}>
                        <div className="mb-3 flex items-center gap-2">
                            <Heart size={16} className="text-emerald-600" />
                            <h4 className={`text-sm font-semibold ${darkMode ? 'text-slate-200' : 'text-slate-800'
                                }`}>
                                Customer needs
                            </h4>
                        </div>
                        <TagList items={profile.customer_needs} darkMode={darkMode} />
                    </div>
                )}

                {profile.challenges?.length > 0 && (
                    <div className={`rounded-xl border p-4 ${darkMode
                        ? 'border-slate-700 bg-slate-800/50'
                        : 'border-slate-200 bg-white'
                        }`}>
                        <div className="mb-3 flex items-center gap-2">
                            <AlertCircle size={16} className="text-amber-600" />
                            <h4 className={`text-sm font-semibold ${darkMode ? 'text-slate-200' : 'text-slate-800'
                                }`}>
                                Challenges
                            </h4>
                        </div>
                        <TagList items={profile.challenges} darkMode={darkMode} />
                    </div>
                )}

                {profile.interests?.length > 0 && (
                    <div className={`rounded-xl border p-4 ${darkMode
                        ? 'border-slate-700 bg-slate-800/50'
                        : 'border-slate-200 bg-white'
                        }`}>
                        <div className="mb-3 flex items-center gap-2">
                            <Lightbulb size={16} className="text-indigo-600" />
                            <h4 className={`text-sm font-semibold ${darkMode ? 'text-slate-200' : 'text-slate-800'
                                }`}>
                                Interests
                            </h4>
                        </div>
                        <TagList items={profile.interests} darkMode={darkMode} />
                    </div>
                )}
            </div>

        </article>
    )
}

export default function AudienceSection({ audience, darkMode }: Props) {
    if (!audience) return null

    const profiles = [
        ...(audience.primary_audience ?? []).map((profile) => ({
            profile,
            type: 'Primary' as const,
        })),
        ...(audience.secondary_audience ?? []).map((profile) => ({
            profile,
            type: 'Secondary' as const,
        })),
    ]

    const cardClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white'

    const headingClass = darkMode ? 'text-slate-100' : 'text-slate-900'
    const labelClass = darkMode ? 'text-slate-200' : 'text-slate-800'
    const mutedClass = darkMode ? 'text-slate-400' : 'text-slate-500'

    return (
        <section className="mt-14">
            <div className="mb-6">
                <p className="flex items-center gap-2 text-sm font-medium text-indigo-500">
                    <Users size={16} />
                    Customer intelligence
                </p>

                <h2
                    className={`mt-1 text-2xl font-bold tracking-tight ${headingClass}`}
                >
                    Target Audience Intelligence
                </h2>

                <p className={`mt-2 text-sm ${mutedClass}`}>
                    Understand the customer profiles, industries and market
                    segments most relevant to this business.
                </p>
            </div>

            {/* Audience profiles */}
            {profiles.length > 0 && (
                <div
                    className={`grid gap-4 ${profiles.length === 1 ? 'grid-cols-1' : 'md:grid-cols-2'
                        }`}
                >
                    {profiles.map(({ profile, type }, index) => (
                        <AudienceCard
                            key={`${profile.audience}-${index}`}
                            profile={profile}
                            type={type}
                            darkMode={darkMode}
                        />
                    ))}
                </div>
            )}

            {/* Market overview */}
            <div className={`mt-5 rounded-2xl border p-6 ${cardClass}`}>
                <h3 className={`font-semibold ${headingClass}`}>
                    Market overview
                </h3>
                <div className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                    {audience.industries?.length > 0 && (
                        <div>
                            <div className="mb-3 flex items-center gap-2">
                                <BriefcaseBusiness size={17} className="text-indigo-500" />
                                <h4 className={`text-sm font-semibold ${labelClass}`}>
                                    Industries
                                </h4>
                            </div>
                            <TagList items={audience.industries} darkMode={darkMode} />
                        </div>
                    )}

                    {audience.business_types?.length > 0 && (
                        <div>
                            <div className="mb-3 flex items-center gap-2">
                                <Users size={17} className="text-indigo-500" />
                                <h4 className={`text-sm font-semibold ${labelClass}`}>
                                    Business types
                                </h4>
                            </div>
                            <TagList items={audience.business_types} darkMode={darkMode} />
                        </div>
                    )}

                    {audience.geographical_focus?.length > 0 && (
                        <div>
                            <div className="mb-3 flex items-center gap-2">
                                <MapPin size={17} className="text-indigo-500" />
                                <h4 className={`text-sm font-semibold ${labelClass}`}>
                                    Geographical focus
                                </h4>
                            </div>
                            <TagList
                                items={audience.geographical_focus}
                                darkMode={darkMode}
                            />
                        </div>
                    )}
                </div>
            </div>

            {/* Overall customer needs */}
            {audience.customer_needs?.length > 0 && (
                <div className={`mt-5 rounded-2xl border p-6 ${cardClass}`}>
                    <div className="mb-4 flex items-center gap-3">
                        <Heart size={19} className="text-emerald-500" />
                        <h3 className={`font-semibold ${headingClass}`}>
                            Key customer needs
                        </h3>
                    </div>
                    <TagList items={audience.customer_needs} darkMode={darkMode} />
                </div>
            )}

            {/* Marketing segments */}
            {audience.recommended_marketing_segments?.length > 0 && (
                <div
                    className={`mt-5 rounded-2xl border p-6 ${darkMode
                        ? 'border-indigo-500/20 bg-indigo-500/5'
                        : 'border-indigo-100 bg-indigo-50/40'
                        }`}
                >
                    <div className="mb-4 flex items-center gap-3">
                        <Target size={19} className="text-indigo-500" />
                        <div>
                            <h3 className={`font-semibold ${headingClass}`}>
                                Recommended marketing segments
                            </h3>
                            <p className={`mt-1 text-xs ${mutedClass}`}>
                                Potential customer groups to prioritise in marketing campaigns.
                            </p>
                        </div>
                    </div>

                    <ul className="space-y-3">
                        {audience.recommended_marketing_segments.map((segment, index) => (
                            <li
                                key={index}
                                className={`flex items-start gap-3 text-sm leading-6 ${darkMode ? 'text-slate-300' : 'text-slate-700'
                                    }`}
                            >
                                <span className="mt-2 h-2 w-2 shrink-0 rounded-full bg-indigo-500" />
                                {segment}
                            </li>
                        ))}
                    </ul>
                </div>
            )}
        </section>
    )
}