import { useEffect, useState, type FormEvent } from 'react';
import {
  AlertTriangle,
  BadgeCheck,
  BellRing,
  Bot,
  Check,
  CopyCheck,
  GraduationCap,
  Megaphone,
  Plus,
  ShieldCheck,
  Trash2,
  UserCheck,
  X,
} from 'lucide-react';
import { api } from '../api/client';
import collegeConfig from '../college.config.json';
import type { CampusAlert, CommunityReview, CompanySummary, RosterStudent, User } from '../types';

interface OfficerDashboardProps {
  onDataChanged: () => void;
}

export function OfficerDashboard({ onDataChanged }: OfficerDashboardProps) {
  const [section, setSection] = useState<'moderation' | 'students' | 'recruiters' | 'alerts'>('moderation');
  const [reviewFilter, setReviewFilter] = useState<'pending' | 'approved' | 'rejected'>('pending');
  const [reviews, setReviews] = useState<CommunityReview[]>([]);
  const [reasonsById, setReasonsById] = useState<Record<number, string>>({});
  const [companies, setCompanies] = useState<CompanySummary[]>([]);
  const [alerts, setAlerts] = useState<CampusAlert[]>([]);
  const [pendingStudents, setPendingStudents] = useState<User[]>([]);
  const [roster, setRoster] = useState<RosterStudent[]>([]);
  const [loading, setLoading] = useState(true);
  const [banner, setBanner] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [recName, setRecName] = useState('');
  const [recDomain, setRecDomain] = useState('');
  const [recUrl, setRecUrl] = useState('');
  const [recNote, setRecNote] = useState('');

  const [alertTitle, setAlertTitle] = useState('');
  const [alertMsg, setAlertMsg] = useState('');
  const [alertSeverity, setAlertSeverity] = useState<'high' | 'medium' | 'info'>('high');

  const [stuName, setStuName] = useState('');
  const [stuUsn, setStuUsn] = useState('');
  const [stuEmail, setStuEmail] = useState('');
  const [stuDept, setStuDept] = useState('');

  const loadAll = async () => {
    setLoading(true);
    try {
      const [rev, comp, al, pStu, rost] = await Promise.all([
        api.officerListReviews(reviewFilter),
        api.officerListCompanies(),
        api.officerListAlerts(),
        api.officerListStudents('pending'),
        api.officerListRoster(),
      ]);
      setReviews(rev);
      setCompanies(comp);
      setAlerts(al);
      setPendingStudents(pStu);
      setRoster(rost);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [reviewFilter]);

  const handleModerate = async (reviewId: number, action: 'approve' | 'reject') => {
    setErrorMsg(null);
    const reason = (reasonsById[reviewId] || '').trim() || undefined;
    await api.officerModerateReview(reviewId, action, reason);
    setBanner(
      `Review #${reviewId} ${action === 'approve' ? 'approved and published anonymously' : 'rejected'}${
        reason ? ` (${reason})` : ''
      }.`
    );
    await loadAll();
    onDataChanged();
  };

  const handleVerifyStudent = async (userId: number, action: 'approve' | 'reject') => {
    setErrorMsg(null);
    const updated = await api.officerVerifyStudent(userId, action);
    setBanner(
      action === 'approve'
        ? `Student ${updated.full_name} (${updated.usn}) verified and added to ${collegeConfig.collegeShortName} roster.`
        : `Verification request for ${updated.email} declined.`
    );
    await loadAll();
    onDataChanged();
  };

  const handleAddRosterStudent = async (e: FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    try {
      const added = await api.officerAddRosterStudent({
        full_name: stuName,
        usn: stuUsn,
        email: stuEmail,
        department: stuDept || undefined,
      });
      setBanner(`Added ${added.full_name} (${added.usn}) to verified ${collegeConfig.collegeShortName} student roster.`);
      setStuName('');
      setStuUsn('');
      setStuEmail('');
      setStuDept('');
      await loadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to add student to roster');
    }
  };

  const handleDeleteRoster = async (id: number) => {
    await api.officerDeleteRosterStudent(id);
    await loadAll();
  };

  const handleAddRecruiter = async (e: FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    const created = await api.officerAddVerifiedRecruiter({
      company_name: recName,
      domain: recDomain || undefined,
      website_url: recUrl || undefined,
      verified_note: recNote || undefined,
    });
    setBanner(`"${created.name}" marked as Verified by ${collegeConfig.collegeShortName}.`);
    setRecName('');
    setRecDomain('');
    setRecUrl('');
    setRecNote('');
    await loadAll();
    onDataChanged();
  };

  const handleToggleVerified = async (companyId: number) => {
    const updated = await api.officerToggleVerifiedRecruiter(companyId);
    setBanner(
      updated.verified_by_college
        ? `"${updated.name}" added to Verified Recruiters.`
        : `"${updated.name}" removed from Verified Recruiters.`
    );
    await loadAll();
    onDataChanged();
  };

  const handleCreateAlert = async (e: FormEvent) => {
    e.preventDefault();
    await api.officerCreateAlert({
      title: alertTitle,
      message: alertMsg,
      severity: alertSeverity,
    });
    setBanner('Campus Scam Alert posted to Student Home Page.');
    setAlertTitle('');
    setAlertMsg('');
    await loadAll();
    onDataChanged();
  };

  const handleToggleAlert = async (alertId: number) => {
    await api.officerToggleAlert(alertId);
    await loadAll();
    onDataChanged();
  };

  const handleDeleteAlert = async (alertId: number) => {
    await api.officerDeleteAlert(alertId);
    await loadAll();
    onDataChanged();
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              {collegeConfig.placementCellName} — Officer Dashboard
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Verify CMRIT students, moderate reports with AI hints, manage Verified Recruiters, and post alerts.
            </p>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {[
              { id: 'moderation', label: 'Moderation Queue', icon: ShieldCheck },
              {
                id: 'students',
                label: 'Student Verification',
                icon: GraduationCap,
                badge: pendingStudents.length > 0 ? pendingStudents.length : undefined,
              },
              { id: 'recruiters', label: 'Verified Recruiters', icon: BadgeCheck },
              { id: 'alerts', label: 'Campus Alerts', icon: Megaphone },
            ].map((tab) => {
              const Icon = tab.icon;
              const active = section === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setSection(tab.id as typeof section)}
                  className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                    active
                      ? 'bg-slate-900 text-white dark:bg-blue-600'
                      : 'border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {tab.label}
                  {tab.badge !== undefined && (
                    <span className="rounded-full bg-amber-500 px-1.5 py-0.5 text-[10px] font-bold text-white">
                      {tab.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {banner && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800 dark:border-emerald-900/50 dark:bg-emerald-950/30 dark:text-emerald-300">
          {banner}
        </div>
      )}
      {errorMsg && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-800 dark:border-rose-900/50 dark:bg-rose-950/30 dark:text-rose-300">
          {errorMsg}
        </div>
      )}

      {/* 1. Moderation Queue */}
      {section === 'moderation' && (
        <div className="space-y-4">
          <div className="flex gap-2">
            {(['pending', 'approved', 'rejected'] as const).map((st) => (
              <button
                key={st}
                type="button"
                onClick={() => setReviewFilter(st)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold capitalize ${
                  reviewFilter === st
                    ? 'bg-blue-600 text-white'
                    : 'border border-slate-200 bg-white text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300'
                }`}
              >
                {st}
              </button>
            ))}
          </div>

          {loading ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900">
              Loading moderation queue...
            </div>
          ) : reviews.length === 0 ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900">
              No {reviewFilter} reviews in queue.
            </div>
          ) : (
            <div className="space-y-4">
              {reviews.map((r) => (
                <div
                  key={r.id}
                  className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
                >
                  <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                    <div className="flex-1 space-y-2.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                          {r.company_name}
                        </h3>
                        <span className="text-xs text-slate-500">— {r.opportunity_title}</span>
                        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-bold uppercase text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                          {r.verdict}
                        </span>
                        {r.asked_for_fee && (
                          <span className="rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-bold text-rose-700 dark:bg-rose-950/60 dark:text-rose-300">
                            Fee Demanded{r.fee_amount_inr ? ` (₹${r.fee_amount_inr})` : ''}
                          </span>
                        )}
                      </div>

                      <p className="text-sm text-slate-700 dark:text-slate-300">{r.comment}</p>

                      {r.moderation_reason && (
                        <p className="text-xs text-slate-500 dark:text-slate-400">
                          Officer Reason: <strong>{r.moderation_reason}</strong>
                        </p>
                      )}

                      {r.moderation_hints && (
                        <div className="rounded-xl border border-violet-200/80 bg-violet-50/50 p-3 text-xs dark:border-violet-900/50 dark:bg-violet-950/20">
                          <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                            <span className="flex items-center gap-1.5 font-bold text-violet-900 dark:text-violet-200">
                              <Bot className="h-3.5 w-3.5 text-violet-600 dark:text-violet-400" />
                              AI Moderation Suggestions (Officer decides)
                            </span>
                            <span className="text-[10px] font-semibold text-violet-700 dark:text-violet-300">
                              AI-generated, may be inaccurate
                            </span>
                          </div>
                          <p className="text-slate-700 dark:text-slate-300">
                            <strong>Summary:</strong> {r.moderation_hints.ai_summary}
                          </p>
                          <div className="mt-2 flex flex-wrap gap-2">
                            <span
                              className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                                r.moderation_hints.spam_or_abuse_flag
                                  ? 'bg-rose-100 text-rose-800 dark:bg-rose-950/60 dark:text-rose-300'
                                  : 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                              }`}
                            >
                              <AlertTriangle className="h-3 w-3" />
                              {r.moderation_hints.spam_or_abuse_flag
                                ? `Spam/Abuse Flag: ${r.moderation_hints.spam_or_abuse_reason}`
                                : 'No Spam/Abuse Detected'}
                            </span>
                            <span
                              className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                                r.moderation_hints.duplicate_flag
                                  ? 'bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300'
                                  : 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                              }`}
                            >
                              <CopyCheck className="h-3 w-3" />
                              {r.moderation_hints.duplicate_flag
                                ? `Duplicate Check: ${r.moderation_hints.duplicate_reason}`
                                : 'No Duplicate Text Found'}
                            </span>
                          </div>
                        </div>
                      )}
                    </div>

                    <div className="flex w-full flex-col gap-2 lg:w-64 lg:shrink-0">
                      <input
                        type="text"
                        value={reasonsById[r.id] || ''}
                        onChange={(e) =>
                          setReasonsById((prev) => ({ ...prev, [r.id]: e.target.value }))
                        }
                        placeholder="Decision reason (optional)"
                        className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
                      />
                      <div className="flex items-center gap-2">
                        {r.status !== 'approved' && (
                          <button
                            type="button"
                            onClick={() => handleModerate(r.id, 'approve')}
                            className="inline-flex flex-1 items-center justify-center gap-1 rounded-xl bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                          >
                            <Check className="h-3.5 w-3.5" />
                            Approve
                          </button>
                        )}
                        {r.status !== 'rejected' && (
                          <button
                            type="button"
                            onClick={() => handleModerate(r.id, 'reject')}
                            className="inline-flex flex-1 items-center justify-center gap-1 rounded-xl border border-rose-300 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300"
                          >
                            <X className="h-3.5 w-3.5" />
                            Reject
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* 2. Student Verification & Roster */}
      {section === 'students' && (
        <div className="space-y-6">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <h3 className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <UserCheck className="h-4 w-4 text-amber-500" />
              Pending Student Signups ({pendingStudents.length})
            </h3>
            {pendingStudents.length === 0 ? (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                No unverified signup requests waiting right now.
              </p>
            ) : (
              <div className="space-y-2.5">
                {pendingStudents.map((stu) => (
                  <div
                    key={stu.id}
                    className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 dark:border-slate-800 dark:bg-slate-950/50 sm:flex-row sm:items-center"
                  >
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-bold text-slate-900 dark:text-white">
                          {stu.full_name}
                        </span>
                        <span className="rounded bg-blue-100 px-2 py-0.5 font-mono text-xs font-bold text-blue-800 dark:bg-blue-950 dark:text-blue-300">
                          {stu.usn || 'No USN'}
                        </span>
                      </div>
                      <p className="text-xs text-slate-500 dark:text-slate-400">{stu.email}</p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <button
                        type="button"
                        onClick={() => handleVerifyStudent(stu.id, 'approve')}
                        className="inline-flex items-center gap-1 rounded-xl bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                      >
                        <Check className="h-3.5 w-3.5" />
                        Verify &amp; Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => handleVerifyStudent(stu.id, 'reject')}
                        className="inline-flex items-center gap-1 rounded-xl border border-rose-300 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300"
                      >
                        <X className="h-3.5 w-3.5" />
                        Decline
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <form
            onSubmit={handleAddRosterStudent}
            className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
          >
            <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">
              Pre-Approve {collegeConfig.collegeShortName} Student in Official Roster
            </h3>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <input
                type="text"
                required
                value={stuName}
                onChange={(e) => setStuName(e.target.value)}
                placeholder="Student Full Name *"
                className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
              <input
                type="text"
                required
                value={stuUsn}
                onChange={(e) => setStuUsn(e.target.value.toUpperCase())}
                placeholder="Roll No / USN (e.g. 24R01A67A2) *"
                className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-sm uppercase outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
              <input
                type="email"
                required
                value={stuEmail}
                onChange={(e) => setStuEmail(e.target.value)}
                placeholder={`Email @${collegeConfig.allowedEmailDomain} *`}
                className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
              <input
                type="text"
                value={stuDept}
                onChange={(e) => setStuDept(e.target.value)}
                placeholder="Dept (CSE / ISE / ECE)"
                className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>
            <div className="mt-3 flex justify-end">
              <button
                type="submit"
                style={{ backgroundColor: collegeConfig.colors.primary }}
                className="inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold text-white hover:opacity-90"
              >
                <Plus className="h-4 w-4" />
                Add to Verified Roster
              </button>
            </div>
          </form>

          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">
              Verified {collegeConfig.collegeShortName} Student Roster ({roster.length})
            </h3>
            <div className="grid grid-cols-1 gap-2.5 md:grid-cols-2">
              {roster.map((entry) => (
                <div
                  key={entry.id}
                  className="flex items-center justify-between gap-2 rounded-xl border border-slate-200/80 bg-slate-50/70 px-3.5 py-2.5 text-xs dark:border-slate-800 dark:bg-slate-950/50"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-bold text-blue-700 dark:text-blue-400">
                        {entry.usn}
                      </span>
                      <span className="font-semibold text-slate-900 dark:text-white">
                        {entry.full_name}
                      </span>
                      {entry.department && (
                        <span className="rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                          {entry.department}
                        </span>
                      )}
                    </div>
                    <div className="text-slate-500 dark:text-slate-400">{entry.email}</div>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDeleteRoster(entry.id)}
                    aria-label="Remove from roster"
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/40"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* 3. Verified Recruiters */}
      {section === 'recruiters' && (
        <div className="space-y-5">
          <form
            onSubmit={handleAddRecruiter}
            className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
          >
            <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">
              Add Company to Verified by {collegeConfig.collegeShortName} List
            </h3>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <input
                type="text"
                required
                value={recName}
                onChange={(e) => setRecName(e.target.value)}
                placeholder="Company Name *"
                className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
              <input
                type="text"
                value={recDomain}
                onChange={(e) => setRecDomain(e.target.value)}
                placeholder="Official Domain (e.g. infosys.com)"
                className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
              <input
                type="text"
                value={recUrl}
                onChange={(e) => setRecUrl(e.target.value)}
                placeholder="Careers URL"
                className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
              <input
                type="text"
                value={recNote}
                onChange={(e) => setRecNote(e.target.value)}
                placeholder="Verification Note"
                className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>
            <div className="mt-3 flex justify-end">
              <button
                type="submit"
                style={{ backgroundColor: collegeConfig.colors.primary }}
                className="inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold text-white hover:opacity-90"
              >
                <Plus className="h-4 w-4" />
                Verify Recruiter
              </button>
            </div>
          </form>

          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            {companies.map((c) => (
              <div
                key={c.id}
                className="flex items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-bold text-slate-900 dark:text-white">{c.name}</span>
                    {c.verified_by_college && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-bold text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300">
                        <BadgeCheck className="h-3 w-3" />
                        Verified by {collegeConfig.collegeShortName}
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-500">
                    {c.domain || 'No domain'} · {c.review_count} approved reviews
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => handleToggleVerified(c.id)}
                  className={`shrink-0 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                    c.verified_by_college
                      ? 'border border-slate-300 text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200'
                      : 'bg-emerald-600 text-white hover:bg-emerald-700'
                  }`}
                >
                  {c.verified_by_college ? 'Revoke Badge' : 'Mark Verified'}
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 4. Campus Scam Alerts */}
      {section === 'alerts' && (
        <div className="space-y-5">
          <form
            onSubmit={handleCreateAlert}
            className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
          >
            <h3 className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <BellRing className="h-4 w-4 text-amber-500" />
              Post Campus Scam Alert (Visible on Student Home Page)
            </h3>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <input
                type="text"
                required
                minLength={4}
                value={alertTitle}
                onChange={(e) => setAlertTitle(e.target.value)}
                placeholder="Alert Headline *"
                className="sm:col-span-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
              <select
                value={alertSeverity}
                onChange={(e) => setAlertSeverity(e.target.value as 'high' | 'medium' | 'info')}
                className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              >
                <option value="high">High Priority</option>
                <option value="medium">Medium Advisory</option>
                <option value="info">General Notice</option>
              </select>
            </div>
            <textarea
              required
              minLength={10}
              rows={2}
              value={alertMsg}
              onChange={(e) => setAlertMsg(e.target.value)}
              placeholder="Write clear guidance for students..."
              className="mt-3 w-full rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
            <div className="mt-3 flex justify-end">
              <button
                type="submit"
                style={{ backgroundColor: collegeConfig.colors.primary }}
                className="inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold text-white hover:opacity-90"
              >
                <Megaphone className="h-4 w-4" />
                Publish Campus Alert
              </button>
            </div>
          </form>

          <div className="space-y-3">
            {alerts.map((al) => (
              <div
                key={al.id}
                className="flex flex-col justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:flex-row sm:items-center"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-bold text-slate-900 dark:text-white">{al.title}</span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                        al.is_active
                          ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                          : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400'
                      }`}
                    >
                      {al.is_active ? 'Active' : 'Paused'}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">{al.message}</p>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleToggleAlert(al.id)}
                    className="rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200"
                  >
                    {al.is_active ? 'Pause' : 'Activate'}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDeleteAlert(al.id)}
                    aria-label="Delete alert"
                    className="rounded-xl border border-rose-200 p-1.5 text-rose-600 hover:bg-rose-50 dark:border-rose-900 dark:text-rose-400"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
