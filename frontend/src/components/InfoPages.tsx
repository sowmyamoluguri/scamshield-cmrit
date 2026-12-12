import { BadgeCheck, Bot, Cpu, EyeOff, FileWarning, Lock, ShieldCheck, Users } from 'lucide-react';
import collegeConfig from '../college.config.json';

export function AboutPage() {
  const layers = [
    {
      title: '1. Configurable Red-Flag Rule Engine',
      desc: 'Detects upfront fee/UPI security-deposit demands, WhatsApp/Telegram-only hiring, personal webmail recruiters, unrealistic part-time pay, no-interview claims, and spelling anomalies.',
      icon: FileWarning,
    },
    {
      title: '2. Machine Learning Text Classifier',
      desc: 'A scikit-learn TF-IDF + Logistic Regression / Random Forest ensemble trained on Indian student job and internship scam vs. genuine patterns.',
      icon: Cpu,
    },
    {
      title: '3. Masked AI Reasoning Layer',
      desc: 'Emails and phone numbers are masked before calling the configured LLM (Gemini, Claude, or Mock fallback) to produce a plain-language explanation and recruiter questions. Falls back silently to Rules + ML on error.',
      icon: Bot,
    },
    {
      title: `4. ${collegeConfig.collegeShortName} Community & Verified Recruiters`,
      desc: `Approved anonymous student reports and ${collegeConfig.placementCellName} Verified Recruiters contribute to the overall advisory risk score.`,
      icon: Users,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-blue-600 dark:text-blue-400">
          <ShieldCheck className="h-4 w-4" />
          About &amp; How It Works
        </div>
        <h2 className="mt-2 text-xl font-bold text-slate-900 dark:text-white">
          How ScamShield Protects {collegeConfig.collegeName} Students
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
          ScamShield combines automated text analysis, domain verification, AI-assisted explanations, and
          Placement Officer–moderated student reports to compute an advisory risk level (Low Risk, Suspicious,
          or High Risk) before you pay fees or share identity documents.
        </p>

        <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-2">
          {layers.map((layer) => {
            const Icon = layer.icon;
            return (
              <div
                key={layer.title}
                className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-950/50"
              >
                <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                  <Icon className="h-4 w-4 text-blue-600 dark:text-blue-400" />
                  {layer.title}
                </div>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
                  {layer.desc}
                </p>
              </div>
            );
          })}
        </div>

        <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-xs leading-relaxed text-amber-900 dark:border-amber-900/50 dark:bg-amber-950/20 dark:text-amber-200">
          <strong>Advisory Disclaimer:</strong> All scores and labels represent automated risk levels based on
          pattern analysis and student reports — never a definitive legal determination that an organization is
          fraudulent. Always verify offers with the {collegeConfig.placementCellName}.
        </div>
      </div>
    </div>
  );
}

export function PrivacyPage() {
  const points = [
    {
      title: 'College Email Access Only',
      desc: `Account signup and login are restricted to verified @${collegeConfig.allowedEmailDomain} college email addresses so community reports stay within the campus community.`,
      icon: Lock,
    },
    {
      title: 'Anonymous Student Reviews',
      desc: `Approved reports are always displayed publicly as "Anonymous ${collegeConfig.collegeShortName} Student". Your name and email are never exposed alongside company reviews.`,
      icon: BadgeCheck,
    },
    {
      title: 'PII Masking Before AI Calls',
      desc: 'Personal email addresses and phone numbers are automatically replaced with [MASKED_EMAIL] and [MASKED_PHONE] before any text is sent to an external AI provider.',
      icon: EyeOff,
    },
    {
      title: 'Minimal Data Storage',
      desc: 'We store only your college account credentials, submitted scan text, and moderated reviews needed for campus scam prevention. No OTPs, Aadhaar, PAN, or bank details are collected.',
      icon: ShieldCheck,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-xl font-bold text-slate-900 dark:text-white">
          Privacy &amp; Data Handling ({collegeConfig.collegeShortName})
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
          ScamShield is designed with student privacy first: minimal data collection, anonymous reporting,
          and automatic masking of personal contact details prior to AI analysis.
        </p>

        <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-2">
          {points.map((pt) => {
            const Icon = pt.icon;
            return (
              <div
                key={pt.title}
                className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-950/50"
              >
                <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                  <Icon className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                  {pt.title}
                </div>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
                  {pt.desc}
                </p>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
