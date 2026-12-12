import {
  AlertOctagon,
  AlertTriangle,
  BadgeCheck,
  Bot,
  Building2,
  CheckCircle2,
  Cpu,
  FileWarning,
  Globe,
  HelpCircle,
  Info,
  MailCheck,
  MessageSquarePlus,
  ShieldAlert,
  ShieldCheck,
  Users,
} from 'lucide-react';
import type { HighlightSpan, OpportunityCheckResponse } from '../types';

interface ResultDisplayProps {
  result: OpportunityCheckResponse;
  onReportCompany: (companyName: string, jobUrl?: string | null) => void;
}

const SEVERITY_BADGE: Record<string, string> = {
  critical: 'bg-rose-100 text-rose-800 border-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:border-rose-900',
  high: 'bg-orange-100 text-orange-800 border-orange-200 dark:bg-orange-950/60 dark:text-orange-300 dark:border-orange-900',
  medium: 'bg-amber-100 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-900',
  low: 'bg-slate-100 text-slate-700 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
};

const HIGHLIGHT_STYLE: Record<string, string> = {
  critical: 'bg-rose-200/80 text-rose-950 ring-1 ring-rose-400/60 dark:bg-rose-900/60 dark:text-rose-100',
  high: 'bg-orange-200/80 text-orange-950 ring-1 ring-orange-400/60 dark:bg-orange-900/50 dark:text-orange-100',
  medium: 'bg-amber-200/75 text-amber-950 ring-1 ring-amber-400/60 dark:bg-amber-900/45 dark:text-amber-100',
  low: 'bg-yellow-100 text-yellow-900 dark:bg-yellow-900/40 dark:text-yellow-100',
};

const TRUST_BADGE: Record<string, string> = {
  Verified: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300',
  Caution: 'bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300',
  Unverified: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
  'High Risk': 'bg-rose-100 text-rose-800 dark:bg-rose-950/60 dark:text-rose-300',
};

function renderHighlightedText(text: string, highlights: HighlightSpan[]) {
  if (!text) return null;
  if (!highlights.length) {
    return <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-700 dark:text-slate-300">{text}</p>;
  }

  const ordered = [...highlights]
    .filter((h) => h.start >= 0 && h.end <= text.length && h.start < h.end)
    .sort((a, b) => a.start - b.start);

  const nodes: JSX.Element[] = [];
  let cursor = 0;

  ordered.forEach((span, idx) => {
    if (span.start > cursor) {
      nodes.push(<span key={`plain-${idx}`}>{text.slice(cursor, span.start)}</span>);
    }
    const safeStart = Math.max(cursor, span.start);
    if (safeStart < span.end) {
      nodes.push(
        <mark
          key={`hl-${idx}`}
          title={`${span.title} (${span.severity.toUpperCase()})`}
          className={`rounded px-1 py-0.5 font-medium ${HIGHLIGHT_STYLE[span.severity] || HIGHLIGHT_STYLE.medium}`}
        >
          {text.slice(safeStart, span.end)}
        </mark>
      );
      cursor = span.end;
    }
  });

  if (cursor < text.length) {
    nodes.push(<span key="tail">{text.slice(cursor)}</span>);
  }

  return <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-800 dark:text-slate-200">{nodes}</p>;
}

export function ResultDisplay({ result, onReportCompany }: ResultDisplayProps) {
  const score = Math.round(result.risk_score);
  const isHighRisk = result.risk_label === 'High Risk';
  const isSuspicious = result.risk_label === 'Suspicious';

  const labelTone = isHighRisk
    ? {
        ring: 'stroke-rose-500',
        badge: 'bg-rose-100 text-rose-800 border-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:border-rose-900',
        card: 'border-rose-200 bg-rose-50/40 dark:border-rose-900/50 dark:bg-rose-950/15',
        icon: AlertOctagon,
        iconColor: 'text-rose-600 dark:text-rose-400',
      }
    : isSuspicious
    ? {
        ring: 'stroke-amber-500',
        badge: 'bg-amber-100 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-900',
        card: 'border-amber-200 bg-amber-50/40 dark:border-amber-900/50 dark:bg-amber-950/15',
        icon: AlertTriangle,
        iconColor: 'text-amber-600 dark:text-amber-400',
      }
    : {
        ring: 'stroke-emerald-500',
        badge: 'bg-emerald-100 text-emerald-800 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-900',
        card: 'border-emerald-200 bg-emerald-50/40 dark:border-emerald-900/50 dark:bg-emerald-950/15',
        icon: ShieldCheck,
        iconColor: 'text-emerald-600 dark:text-emerald-400',
      };

  const StatusIcon = labelTone.icon;
  const radius = 42;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;

  const breakdownItems = [
    {
      label: 'Rule Engine',
      score: result.breakdown.rule_score,
      subtitle: `${result.red_flags.length} red flag${result.red_flags.length === 1 ? '' : 's'}`,
      icon: FileWarning,
    },
    {
      label: 'ML Classifier',
      score: result.breakdown.ml_score,
      subtitle: result.breakdown.ml_model_name,
      icon: Cpu,
    },
    {
      label: 'AI Analysis',
      score: result.breakdown.ai_score,
      subtitle: result.breakdown.ai_fallback_used
        ? 'Fallback (rules + ML used)'
        : `${result.breakdown.ai_provider} (PII masked)`,
      icon: Bot,
    },
    {
      label: 'Domain Check',
      score: result.breakdown.verification_score,
      subtitle: `Trust: ${result.verification.trust_indicator}`,
      icon: Building2,
    },
    {
      label: 'Student Reports',
      score: result.breakdown.community_score,
      subtitle:
        result.community_summary.review_count && result.community_summary.review_count > 0
          ? `${result.community_summary.review_count} approved report(s)`
          : 'No approved reports yet',
      icon: Users,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Top Risk Banner */}
      <div className={`rounded-2xl border p-5 shadow-sm sm:p-6 ${labelTone.card}`}>
        <div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-5">
            <div className="relative flex h-24 w-24 shrink-0 items-center justify-center">
              <svg className="h-24 w-24 -rotate-90" viewBox="0 0 100 100">
                <circle
                  cx="50"
                  cy="50"
                  r={radius}
                  strokeWidth="9"
                  fill="none"
                  className="stroke-slate-200 dark:stroke-slate-800"
                />
                <circle
                  cx="50"
                  cy="50"
                  r={radius}
                  strokeWidth="9"
                  fill="none"
                  strokeLinecap="round"
                  strokeDasharray={circumference}
                  strokeDashoffset={offset}
                  className={`${labelTone.ring} transition-all duration-700`}
                />
              </svg>
              <div className="absolute text-center">
                <div className="text-2xl font-extrabold text-slate-900 dark:text-white">{score}</div>
                <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  / 100
                </div>
              </div>
            </div>

            <div>
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-bold uppercase tracking-wide ${labelTone.badge}`}
                >
                  <StatusIcon className={`h-3.5 w-3.5 ${labelTone.iconColor}`} />
                  {result.risk_label}
                </span>
                {result.verified_by_college && result.verified_by_label && (
                  <span className="inline-flex items-center gap-1 rounded-full border border-emerald-300 bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/70 dark:text-emerald-300">
                    <BadgeCheck className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
                    {result.verified_by_label}
                  </span>
                )}
                {result.uploaded_filename && (
                  <span className="rounded-full bg-slate-200/80 px-2.5 py-0.5 text-xs font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                    File: {result.uploaded_filename}
                  </span>
                )}
              </div>
              <h3 className="mt-2 text-lg font-bold text-slate-900 dark:text-white">
                {result.company_name ? `${result.company_name} — ` : ''}Risk Level Based on Automated Analysis &amp; Student Reports
              </h3>
              <p className="mt-0.5 text-sm text-slate-600 dark:text-slate-300">
                {isHighRisk
                  ? 'Strong automated risk indicators detected. Avoid paying fees or sharing sensitive KYC details without verifying with the Placement Cell.'
                  : isSuspicious
                  ? 'Caution indicators detected. Verify through official company channels and the Placement Cell before proceeding.'
                  : 'Low automated risk indicators detected. Still confirm interviews happen on official corporate channels.'}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => onReportCompany(result.company_name || '', result.job_url)}
            className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-800 shadow-sm transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:bg-slate-800"
          >
            <MessageSquarePlus className="h-4 w-4 text-blue-600 dark:text-blue-400" />
            Submit Student Report
          </button>
        </div>

        <div className="mt-4 flex items-start gap-2 rounded-xl border border-slate-200/80 bg-white/80 px-3.5 py-2.5 text-xs text-slate-600 dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-300">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
          <span>{result.disclaimer}</span>
        </div>
      </div>

      {/* 5-Signal Score Breakdown */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {breakdownItems.map((item) => {
          const Icon = item.icon;
          const hasScore = item.score !== null && item.score !== undefined;
          const val = hasScore ? Math.round(item.score as number) : null;
          const barColor =
            val === null
              ? 'bg-slate-300 dark:bg-slate-700'
              : val >= 65
              ? 'bg-rose-500'
              : val >= 35
              ? 'bg-amber-500'
              : 'bg-emerald-500';

          return (
            <div
              key={item.label}
              className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  <Icon className="h-3.5 w-3.5 text-blue-600 dark:text-blue-400" />
                  {item.label}
                </div>
                <span className="text-sm font-bold text-slate-900 dark:text-white">
                  {val !== null ? `${val}/100` : 'N/A'}
                </span>
              </div>
              <div className="mt-2.5 h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${barColor}`}
                  style={{ width: `${val !== null ? Math.max(6, val) : 0}%` }}
                />
              </div>
              <p className="mt-2 truncate text-[11px] text-slate-500 dark:text-slate-400" title={item.subtitle}>
                {item.subtitle}
              </p>
            </div>
          );
        })}
      </div>

      {/* AI Explanation & Suggested Recruiter Questions */}
      {result.ai_explanation && (
        <div className="rounded-2xl border border-violet-200/80 bg-violet-50/40 p-5 shadow-sm dark:border-violet-900/50 dark:bg-violet-950/15">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h4 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <Bot className="h-4 w-4 text-violet-600 dark:text-violet-400" />
              AI Plain-Language Explanation
            </h4>
            <span className="rounded-full border border-violet-200 bg-white px-2.5 py-0.5 text-[11px] font-semibold text-violet-700 dark:border-violet-800 dark:bg-slate-900 dark:text-violet-300">
              AI-generated, may be inaccurate
            </span>
          </div>
          <p className="mt-2 text-sm leading-relaxed text-slate-700 dark:text-slate-300">
            {result.ai_explanation}
          </p>

          {result.suggested_questions.length > 0 && (
            <div className="mt-4 rounded-xl border border-violet-200/70 bg-white/80 p-3.5 dark:border-violet-900/40 dark:bg-slate-900/70">
              <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-slate-800 dark:text-slate-200">
                <HelpCircle className="h-3.5 w-3.5 text-violet-600 dark:text-violet-400" />
                Suggested Questions to Ask the Recruiter
              </div>
              <ul className="space-y-1.5 text-xs text-slate-700 dark:text-slate-300">
                {result.suggested_questions.map((q, i) => (
                  <li key={i} className="flex items-start gap-2">
                    <span className="font-bold text-violet-600 dark:text-violet-400">{i + 1}.</span>
                    <span>{q}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Highlighted Text + Red Flags + Verification */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-7">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h4 className="text-sm font-bold text-slate-900 dark:text-white">
                Analyzed Text with Highlighted Suspicious Phrases
              </h4>
              <span className="text-xs text-slate-500 dark:text-slate-400">
                {result.highlights.length} phrase{result.highlights.length === 1 ? '' : 's'} highlighted
              </span>
            </div>
            <div className="max-h-72 overflow-y-auto rounded-xl border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
              {renderHighlightedText(result.analyzed_text, result.highlights)}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-3 flex items-center justify-between">
              <h4 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                <ShieldAlert className="h-4 w-4 text-rose-500" />
                Detected Red Flags &amp; Reasons ({result.red_flags.length})
              </h4>
            </div>

            {result.red_flags.length === 0 ? (
              <div className="flex items-center gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 text-sm text-emerald-800 dark:border-emerald-900/40 dark:bg-emerald-950/20 dark:text-emerald-300">
                <CheckCircle2 className="h-5 w-5 shrink-0" />
                No rule-based risk patterns matched in the submitted text or recruiter fields.
              </div>
            ) : (
              <div className="space-y-3">
                {result.red_flags.map((flag) => (
                  <div
                    key={flag.rule_id}
                    className="rounded-xl border border-slate-200/80 bg-slate-50/60 p-3.5 dark:border-slate-800 dark:bg-slate-950/50"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-slate-900 dark:text-white">
                        {flag.title}
                      </span>
                      <span
                        className={`rounded-full border px-2 py-0.5 text-[11px] font-bold uppercase ${
                          SEVERITY_BADGE[flag.severity] || SEVERITY_BADGE.medium
                        }`}
                      >
                        {flag.severity} (+{flag.weight})
                      </span>
                    </div>
                    <p className="mt-1 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
                      {flag.description}
                    </p>
                    {flag.matched_phrases.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {flag.matched_phrases.map((phrase, i) => (
                          <code
                            key={`${flag.rule_id}-${i}`}
                            className="rounded bg-rose-100/80 px-1.5 py-0.5 text-[11px] font-medium text-rose-800 dark:bg-rose-950/70 dark:text-rose-300"
                          >
                            “{phrase}”
                          </code>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="space-y-6 lg:col-span-5">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-3 flex items-center justify-between gap-2">
              <h4 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                <Globe className="h-4 w-4 text-blue-600 dark:text-blue-400" />
                Company &amp; Domain Check
              </h4>
              <span
                className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                  TRUST_BADGE[result.verification.trust_indicator] || TRUST_BADGE.Unverified
                }`}
              >
                {result.verification.trust_indicator}
              </span>
            </div>

            <p className="text-xs leading-relaxed text-slate-600 dark:text-slate-300">
              {result.verification.summary}
            </p>

            <dl className="mt-4 divide-y divide-slate-100 text-xs dark:divide-slate-800">
              <div className="flex justify-between py-2">
                <dt className="text-slate-500 dark:text-slate-400">Domain Checked</dt>
                <dd className="font-mono font-medium text-slate-900 dark:text-slate-100">
                  {result.verification.domain || 'None provided'}
                </dd>
              </div>
              <div className="flex justify-between py-2">
                <dt className="text-slate-500 dark:text-slate-400">WHOIS Domain Age</dt>
                <dd className="font-medium text-slate-900 dark:text-slate-100">
                  {result.verification.domain_age_days != null
                    ? `${result.verification.domain_age_days} days`
                    : 'Unknown'}
                </dd>
              </div>
              <div className="flex justify-between py-2">
                <dt className="text-slate-500 dark:text-slate-400">Official Website</dt>
                <dd className="font-medium text-slate-900 dark:text-slate-100">
                  {result.verification.website_present
                    ? result.verification.website_reachable
                      ? 'Present & Reachable'
                      : 'Present (Unreachable)'
                    : 'Not Provided'}
                </dd>
              </div>
              <div className="flex justify-between py-2">
                <dt className="text-slate-500 dark:text-slate-400">Email Matches Website</dt>
                <dd className="flex items-center gap-1 font-medium text-slate-900 dark:text-slate-100">
                  <MailCheck className="h-3.5 w-3.5 text-slate-400" />
                  {result.verification.email_domain_matches_website === null ||
                  result.verification.email_domain_matches_website === undefined
                    ? 'Not checked'
                    : result.verification.email_domain_matches_website
                    ? 'Yes'
                    : 'Mismatch'}
                </dd>
              </div>
            </dl>

            {result.verification.notes.length > 0 && (
              <ul className="mt-3 space-y-1.5 border-t border-slate-100 pt-3 text-xs text-slate-600 dark:border-slate-800 dark:text-slate-400">
                {result.verification.notes.map((note, idx) => (
                  <li key={idx} className="flex items-start gap-1.5">
                    <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-blue-500" />
                    <span>{note}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="rounded-2xl border border-blue-200/80 bg-blue-50/50 p-5 shadow-sm dark:border-blue-900/40 dark:bg-blue-950/20">
            <h4 className="mb-2.5 text-sm font-bold text-blue-950 dark:text-blue-200">
              Recommended Next Steps
            </h4>
            <ul className="space-y-2 text-xs leading-relaxed text-blue-900/90 dark:text-blue-200/90">
              {result.safety_tips.map((tip, i) => (
                <li key={i} className="flex items-start gap-2">
                  <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-blue-500" />
                  <span>{tip}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
