import { useState, type ChangeEvent, type FormEvent } from 'react';
import { FileUp, Loader2, Search, Sparkles, Trash2 } from 'lucide-react';
import { api } from '../api/client';
import collegeConfig from '../college.config.json';
import type { OpportunityCheckResponse } from '../types';
import { ResultDisplay } from './ResultDisplay';

interface OpportunityCheckerProps {
  onCheckCompleted: () => void;
  onReportCompany: (companyName: string, jobUrl?: string | null) => void;
}

const PRESETS = [
  {
    label: 'Fee-Asking Scam',
    companyName: 'BharatInternSkill Hub',
    jobUrl: 'https://bharatinternskill.xyz/apply',
    recruiterEmail: 'hr.bharatintern@gmail.com',
    recruiterPhone: '+91 98XXXXXX10',
    jobText:
      'CONGRADULATIONS!! You are selected directly without interview for Web Development Internship.\n' +
      'Stipend: Rs 35,000 per month part time from mobile.\n' +
      'Pay Rs 499 registration fee via UPI / PhonePe within 2 hours to confirm your seat or offer expires tonight!',
  },
  {
    label: 'WhatsApp-Only Job',
    companyName: 'FastEarn Digital Tasks',
    jobUrl: 'https://bit.ly/fast-task-join',
    recruiterEmail: 'fastjobs.hr@yahoo.com',
    recruiterPhone: '+91 91XXXXXX45',
    jobText:
      'Work from home typing and copy paste job for students! Earn Rs 2,500 daily, just 1 to 2 hours daily from smartphone.\n' +
      'No interview required. Contact only on WhatsApp wa.me/919123456789 or join Telegram channel for daily tasks.',
  },
  {
    label: 'Fake Offer Letter',
    companyName: 'TCS Careers India',
    jobUrl: 'https://tcs-careers-india.xyz/onboarding',
    recruiterEmail: 'tcs.onboarding.hr@yahoo.com',
    recruiterPhone: '+91 91XXXXXX89',
    jobText:
      'OFFICIAL APPOINTMENT LETTER: Your CV was shortlisted for Direct Joining without any technical interview.\n' +
      'Kindly deposit Rs 1999 refundable security deposit for laptop kit & verification charge immediately.\n' +
      'Send Aadhaar card and PAN details on Telegram t.me/tcs_hr_desk.',
  },
  {
    label: 'Genuine Recruiter',
    companyName: 'Zoho Corporation',
    jobUrl: 'https://www.zoho.com/careers',
    recruiterEmail: 'careers@zoho.com',
    recruiterPhone: '',
    jobText:
      'Zoho Corporation is hiring Software Developer Interns (2026 Batch) in Chennai.\n' +
      'Requirements: Strong fundamentals in Data Structures, Algorithms, C/Java/Python, and SQL.\n' +
      'Selection Process: Online programming test followed by 3 technical and HR interview rounds. ' +
      'Stipend: INR 25,000/month. Note: Zoho never charges any registration or placement fee.',
  },
];

export function OpportunityChecker({ onCheckCompleted, onReportCompany }: OpportunityCheckerProps) {
  const [companyName, setCompanyName] = useState('');
  const [jobUrl, setJobUrl] = useState('');
  const [recruiterEmail, setRecruiterEmail] = useState('');
  const [recruiterPhone, setRecruiterPhone] = useState('');
  const [jobText, setJobText] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [extracting, setExtracting] = useState(false);
  const [detectedAmounts, setDetectedAmounts] = useState<string[]>([]);
  const [extractNote, setExtractNote] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<OpportunityCheckResponse | null>(null);

  const applyPreset = (preset: (typeof PRESETS)[number]) => {
    setCompanyName(preset.companyName);
    setJobUrl(preset.jobUrl);
    setRecruiterEmail(preset.recruiterEmail);
    setRecruiterPhone(preset.recruiterPhone);
    setJobText(preset.jobText);
    setFile(null);
    setDetectedAmounts([]);
    setExtractNote(null);
    setError(null);
  };

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const picked = e.target.files?.[0] || null;
    setFile(picked);
    setDetectedAmounts([]);
    setExtractNote(null);
    setError(null);
    if (!picked) return;

    setExtracting(true);
    try {
      const ext = await api.extractOfferDocument(picked);
      if (ext.extracted_text) {
        setJobText(ext.extracted_text);
      }
      if (ext.auto_filled.company_name) setCompanyName(ext.auto_filled.company_name);
      if (ext.auto_filled.recruiter_email) setRecruiterEmail(ext.auto_filled.recruiter_email);
      if (ext.auto_filled.recruiter_phone) setRecruiterPhone(ext.auto_filled.recruiter_phone);
      if (ext.auto_filled.detected_amounts?.length) {
        setDetectedAmounts(ext.auto_filled.detected_amounts);
      }
      setExtractNote(`Extracted via ${ext.extraction_method}${ext.warning ? ` — ${ext.warning}` : ''}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not extract text from uploaded file');
    } finally {
      setExtracting(false);
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('job_text', jobText);
      if (companyName.trim()) formData.append('company_name', companyName.trim());
      if (jobUrl.trim()) formData.append('job_url', jobUrl.trim());
      if (recruiterEmail.trim()) formData.append('recruiter_email', recruiterEmail.trim());
      if (recruiterPhone.trim()) formData.append('recruiter_phone', recruiterPhone.trim());
      // If text wasn't already extracted into jobText, pass the file directly
      if (file && !jobText.trim()) formData.append('file', file);

      const data = await api.checkOpportunity(formData);
      setResult(data);
      onCheckCompleted();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to analyze opportunity');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-6">
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              Check a Job or Internship Offer
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Paste the message or upload an offer-letter image/PDF to auto-fill details. Emails and phone
              numbers are masked before AI analysis.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wide text-slate-400">
              <Sparkles className="h-3.5 w-3.5 text-blue-500" />
              Try sample:
            </span>
            {PRESETS.map((preset) => (
              <button
                key={preset.label}
                type="button"
                onClick={() => applyPreset(preset)}
                className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 transition hover:border-blue-300 hover:bg-blue-50 hover:text-blue-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:border-blue-700 dark:hover:bg-blue-950/60"
              >
                {preset.label}
              </button>
            ))}
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                Company / Organization Name
              </label>
              <input
                type="text"
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                placeholder="e.g. Zoho Corporation or BharatInternSkill Hub"
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm outline-none transition focus:border-blue-500 focus:bg-white dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                Job Posting / Company URL
              </label>
              <input
                type="text"
                value={jobUrl}
                onChange={(e) => setJobUrl(e.target.value)}
                placeholder="https://company.com/careers"
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm outline-none transition focus:border-blue-500 focus:bg-white dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                Recruiter Email
              </label>
              <input
                type="email"
                value={recruiterEmail}
                onChange={(e) => setRecruiterEmail(e.target.value)}
                placeholder="hr@company.com or recruiter@gmail.com"
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm outline-none transition focus:border-blue-500 focus:bg-white dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                Recruiter Phone / WhatsApp (Optional)
              </label>
              <input
                type="text"
                value={recruiterPhone}
                onChange={(e) => setRecruiterPhone(e.target.value)}
                placeholder="+91 98765 43210"
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm outline-none transition focus:border-blue-500 focus:bg-white dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              Job Description, Email, or WhatsApp Offer Message
            </label>
            <textarea
              rows={5}
              value={jobText}
              onChange={(e) => setJobText(e.target.value)}
              placeholder="Paste the complete offer letter text, job description, stipend details, interview instructions, or payment requests here..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-sm outline-none transition focus:border-blue-500 focus:bg-white dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </div>

          {/* File Upload + OCR Auto-Fill */}
          <div className="space-y-2 rounded-xl border border-dashed border-slate-300 bg-slate-50/60 p-4 dark:border-slate-700 dark:bg-slate-950/40">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <label className="flex cursor-pointer items-center gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-blue-600 dark:bg-blue-950 dark:text-blue-400">
                  {extracting ? <Loader2 className="h-5 w-5 animate-spin" /> : <FileUp className="h-5 w-5" />}
                </div>
                <div>
                  <div className="text-sm font-medium text-slate-800 dark:text-slate-200">
                    {extracting
                      ? 'Extracting text & auto-filling offer fields...'
                      : file
                      ? file.name
                      : 'Upload Offer Letter Image or PDF (Auto-fills fields)'}
                  </div>
                  <div className="text-xs text-slate-500 dark:text-slate-400">
                    Supports .pdf, .png, .jpg, .webp, .txt up to 10 MB (OCR / Vision)
                  </div>
                </div>
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.webp,.txt"
                  onChange={handleFileChange}
                  className="hidden"
                />
              </label>
              {file && (
                <button
                  type="button"
                  onClick={() => {
                    setFile(null);
                    setDetectedAmounts([]);
                    setExtractNote(null);
                  }}
                  className="inline-flex items-center gap-1 self-start rounded-lg px-2.5 py-1.5 text-xs font-medium text-rose-600 hover:bg-rose-50 dark:text-rose-400 dark:hover:bg-rose-950/40 sm:self-center"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Remove
                </button>
              )}
            </div>

            {extractNote && (
              <div className="text-xs text-blue-700 dark:text-blue-300">{extractNote}</div>
            )}
            {detectedAmounts.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5 text-xs">
                <span className="font-semibold text-slate-600 dark:text-slate-300">
                  Detected amounts:
                </span>
                {detectedAmounts.map((amt) => (
                  <span
                    key={amt}
                    className="rounded-full bg-amber-100 px-2 py-0.5 font-semibold text-amber-800 dark:bg-amber-950/60 dark:text-amber-300"
                  >
                    {amt}
                  </span>
                ))}
              </div>
            )}
          </div>

          {error && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/40 dark:text-rose-300">
              {error}
            </div>
          )}

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={loading || extracting}
              style={{ backgroundColor: collegeConfig.colors.primary }}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:opacity-90 disabled:opacity-60 sm:w-auto"
            >
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Analyzing Offer...
                </>
              ) : (
                <>
                  <Search className="h-4 w-4" />
                  Analyze Opportunity
                </>
              )}
            </button>
          </div>
        </form>
      </div>

      {result && <ResultDisplay result={result} onReportCompany={onReportCompany} />}
    </div>
  );
}
