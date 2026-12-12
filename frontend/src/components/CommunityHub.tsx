import { useEffect, useState, type FormEvent } from 'react';
import {
  BadgeCheck,
  Clock,
  IndianRupee,
  MapPin,
  Plus,
  Search,
  Star,
  ThumbsUp,
  X,
} from 'lucide-react';
import { api } from '../api/client';
import collegeConfig from '../college.config.json';
import type { CommunityReview, User } from '../types';

interface CommunityHubProps {
  user: User | null;
  prefillCompany?: string;
  prefillUrl?: string;
  onRequireAuth: () => void;
  onReviewCreated: () => void;
}

const VERDICT_PILL: Record<string, string> = {
  scam: 'bg-rose-100 text-rose-800 dark:bg-rose-950/60 dark:text-rose-300',
  suspicious: 'bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300',
  legit: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300',
};

export function CommunityHub({
  user,
  prefillCompany = '',
  prefillUrl = '',
  onRequireAuth,
  onReviewCreated,
}: CommunityHubProps) {
  const [reviews, setReviews] = useState<CommunityReview[]>([]);
  const [myReviews, setMyReviews] = useState<CommunityReview[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [verdictFilter, setVerdictFilter] = useState('all');
  const [showForm, setShowForm] = useState(Boolean(prefillCompany));
  const [submitSuccess, setSubmitSuccess] = useState<string | null>(null);

  const [companyName, setCompanyName] = useState(prefillCompany);
  const [opportunityTitle, setOpportunityTitle] = useState('');
  const [opportunityUrl, setOpportunityUrl] = useState(prefillUrl);
  const [verdict, setVerdict] = useState<'scam' | 'suspicious' | 'legit'>('scam');
  const [rating, setRating] = useState(1);
  const [askedForFee, setAskedForFee] = useState(false);
  const [feeAmount, setFeeAmount] = useState('');
  const [roleLocation, setRoleLocation] = useState('');
  const [comment, setComment] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (prefillCompany) {
      setCompanyName(prefillCompany);
      setOpportunityUrl(prefillUrl || '');
      setShowForm(true);
    }
  }, [prefillCompany, prefillUrl]);

  const loadReviews = async () => {
    setLoading(true);
    try {
      const data = await api.listReviews({
        q: search.trim() || undefined,
        verdict: verdictFilter,
      });
      setReviews(data);
      if (user) {
        const mine = await api.listMyReviews();
        setMyReviews(mine);
      } else {
        setMyReviews([]);
      }
    } catch {
      setReviews([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReviews();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [verdictFilter, user]);

  const handleSearch = (e: FormEvent) => {
    e.preventDefault();
    loadReviews();
  };

  const handleHelpful = async (id: number) => {
    try {
      const updated = await api.markReviewHelpful(id);
      setReviews((prev) => prev.map((r) => (r.id === id ? updated : r)));
    } catch {
      // ignore transient error
    }
  };

  const handleSubmitReview = async (e: FormEvent) => {
    e.preventDefault();
    if (!user) {
      onRequireAuth();
      return;
    }
    setFormError(null);
    setSubmitSuccess(null);
    setSubmitting(true);
    try {
      const created = await api.createReview({
        company_name: companyName,
        opportunity_title: opportunityTitle,
        opportunity_url: opportunityUrl || undefined,
        verdict,
        rating,
        asked_for_fee: askedForFee,
        fee_amount_inr: askedForFee && feeAmount ? Number(feeAmount) : undefined,
        role_location: roleLocation || undefined,
        comment,
      });
      setMyReviews((prev) => [created, ...prev]);
      setShowForm(false);
      setCompanyName('');
      setOpportunityTitle('');
      setOpportunityUrl('');
      setComment('');
      setAskedForFee(false);
      setFeeAmount('');
      setSubmitSuccess(
        'Your anonymous report has been submitted and is pending Placement Officer approval before affecting company scores.'
      );
      onReviewCreated();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Failed to submit report');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              Approved Student Reports (Anonymous)
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              All student identities are hidden. Submissions are reviewed by the {collegeConfig.collegeShortName}{' '}
              Placement Officer before publication.
            </p>
          </div>
          <button
            type="button"
            onClick={() => {
              if (!user) {
                onRequireAuth();
              } else {
                setShowForm((prev) => !prev);
              }
            }}
            style={{ backgroundColor: collegeConfig.colors.primary }}
            className="inline-flex items-center justify-center gap-1.5 rounded-xl px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:opacity-90"
          >
            <Plus className="h-4 w-4" />
            {user ? 'Submit Anonymous Report' : 'Sign In to Report'}
          </button>
        </div>

        <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center">
          <form onSubmit={handleSearch} className="relative flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search company, role, or keywords..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-20 text-sm outline-none focus:border-blue-500 focus:bg-white dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
            <button
              type="submit"
              className="absolute right-1.5 top-1.5 rounded-lg bg-slate-900 px-3 py-1 text-xs font-medium text-white dark:bg-blue-600"
            >
              Search
            </button>
          </form>

          <div className="flex flex-wrap gap-1.5">
            {(['all', 'scam', 'suspicious', 'legit'] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                onClick={() => setVerdictFilter(tab)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold capitalize transition ${
                  verdictFilter === tab
                    ? 'bg-slate-900 text-white dark:bg-blue-600'
                    : 'border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                {tab}
              </button>
            ))}
          </div>
        </div>
      </div>

      {submitSuccess && (
        <div
          role="status"
          className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800 dark:border-emerald-900/50 dark:bg-emerald-950/30 dark:text-emerald-300"
        >
          {submitSuccess}
        </div>
      )}

      {showForm && (
        <form
          onSubmit={handleSubmitReview}
          className="rounded-2xl border border-blue-200 bg-white p-5 shadow-sm dark:border-blue-900/50 dark:bg-slate-900"
        >
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">
                Submit Anonymous Company Review / Scam Report
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Starts with status &ldquo;pending&rdquo; until approved by a Placement Officer.
              </p>
            </div>
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {formError && (
            <div className="mb-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/40 dark:text-rose-300">
              {formError}
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <input
              type="text"
              required
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder="Company Name *"
              className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
            <input
              type="text"
              required
              value={opportunityTitle}
              onChange={(e) => setOpportunityTitle(e.target.value)}
              placeholder="Role / Internship Title *"
              className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
            <input
              type="text"
              value={opportunityUrl}
              onChange={(e) => setOpportunityUrl(e.target.value)}
              placeholder="Posting URL (optional)"
              className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
            <input
              type="text"
              value={roleLocation}
              onChange={(e) => setRoleLocation(e.target.value)}
              placeholder="Location e.g. Remote / Bengaluru"
              className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </div>

          <div className="mt-3 flex flex-wrap items-center gap-4">
            <div className="flex items-center gap-2">
              <span className="text-xs font-medium text-slate-600 dark:text-slate-300">Report Type:</span>
              {(['scam', 'suspicious', 'legit'] as const).map((v) => (
                <button
                  key={v}
                  type="button"
                  onClick={() => {
                    setVerdict(v);
                    setRating(v === 'legit' ? 5 : v === 'suspicious' ? 2 : 1);
                  }}
                  className={`rounded-lg px-3 py-1 text-xs font-semibold capitalize ${
                    verdict === v
                      ? 'bg-slate-900 text-white dark:bg-blue-600'
                      : 'border border-slate-200 bg-slate-50 text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300'
                  }`}
                >
                  {v}
                </button>
              ))}
            </div>

            <label className="flex items-center gap-2 text-xs font-medium text-slate-700 dark:text-slate-300">
              <input
                type="checkbox"
                checked={askedForFee}
                onChange={(e) => setAskedForFee(e.target.checked)}
                className="rounded border-slate-300 text-blue-600"
              />
              Asked for upfront fee / deposit
            </label>

            {askedForFee && (
              <input
                type="number"
                min={0}
                value={feeAmount}
                onChange={(e) => setFeeAmount(e.target.value)}
                placeholder="Fee (INR)"
                className="w-32 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            )}
          </div>

          <textarea
            required
            minLength={10}
            rows={3}
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            placeholder="Share factual details (interview process, recruiter email domain, fee requested, etc.)..."
            className="mt-3 w-full rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
          />

          <div className="mt-3 flex justify-end">
            <button
              type="submit"
              disabled={submitting}
              style={{ backgroundColor: collegeConfig.colors.primary }}
              className="rounded-xl px-5 py-2 text-sm font-semibold text-white hover:opacity-90 disabled:opacity-60"
            >
              {submitting ? 'Submitting...' : 'Submit for Moderation'}
            </button>
          </div>
        </form>
      )}

      {/* Logged-in user's own pending/moderated submissions */}
      {user && myReviews.some((r) => r.status === 'pending') && (
        <div className="rounded-2xl border border-amber-200 bg-amber-50/70 p-4 dark:border-amber-900/50 dark:bg-amber-950/20">
          <div className="mb-2 flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-amber-800 dark:text-amber-300">
            <Clock className="h-4 w-4" />
            Your Pending Submissions (Awaiting Placement Officer Approval)
          </div>
          <div className="space-y-2">
            {myReviews
              .filter((r) => r.status === 'pending')
              .map((r) => (
                <div
                  key={r.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-white/80 px-3 py-2 text-xs dark:bg-slate-900/70"
                >
                  <div>
                    <span className="font-bold text-slate-900 dark:text-white">{r.company_name}</span>{' '}
                    <span className="text-slate-500">— {r.opportunity_title}</span>
                  </div>
                  <span className="rounded-full bg-amber-100 px-2.5 py-0.5 font-semibold uppercase text-amber-800 dark:bg-amber-950 dark:text-amber-300">
                    {r.status}
                  </span>
                </div>
              ))}
          </div>
        </div>
      )}

      {/* Approved Public Reports */}
      {loading ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900">
          Loading approved student reports...
        </div>
      ) : reviews.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900">
          No approved reports match this filter yet.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {reviews.map((review) => (
            <article
              key={review.id}
              className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900 dark:hover:border-slate-700"
            >
              <div>
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <h3 className="text-base font-bold text-slate-900 dark:text-white">
                      {review.company_name}
                    </h3>
                    <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                      {review.opportunity_title}
                    </p>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-bold uppercase ${
                      VERDICT_PILL[review.verdict] || VERDICT_PILL.suspicious
                    }`}
                  >
                    {review.verdict}
                  </span>
                </div>

                <div className="mt-2.5 flex flex-wrap items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                  <span className="inline-flex items-center gap-0.5 font-semibold text-amber-500">
                    <Star className="h-3.5 w-3.5 fill-current" />
                    {review.rating}/5
                  </span>
                  {review.role_location && (
                    <span className="inline-flex items-center gap-1">
                      <MapPin className="h-3 w-3" />
                      {review.role_location}
                    </span>
                  )}
                  {review.asked_for_fee && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2 py-0.5 font-semibold text-rose-700 dark:bg-rose-950/60 dark:text-rose-300">
                      <IndianRupee className="h-3 w-3" />
                      Fee Reported{review.fee_amount_inr ? `: ₹${review.fee_amount_inr}` : ''}
                    </span>
                  )}
                </div>

                <p className="mt-3 text-sm leading-relaxed text-slate-700 dark:text-slate-300">
                  {review.comment}
                </p>
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs dark:border-slate-800">
                <div className="flex items-center gap-1.5 text-slate-600 dark:text-slate-400">
                  <span className="inline-flex items-center gap-1 font-medium text-slate-700 dark:text-slate-200">
                    <BadgeCheck className="h-3.5 w-3.5 text-emerald-500" />
                    {review.author_name}
                  </span>
                </div>

                <button
                  type="button"
                  onClick={() => handleHelpful(review.id)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 transition hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                >
                  <ThumbsUp className="h-3.5 w-3.5" />
                  Helpful ({review.helpful_count})
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
