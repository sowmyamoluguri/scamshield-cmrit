import { useEffect, useState, type FormEvent } from 'react';
import { BadgeCheck, Building2, ExternalLink, Search, ShieldAlert, ShieldCheck } from 'lucide-react';
import { api } from '../api/client';
import collegeConfig from '../college.config.json';
import type { CompanySummary } from '../types';

const STATUS_STYLE: Record<string, string> = {
  verified: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300',
  caution: 'bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300',
  unverified: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
  flagged: 'bg-rose-100 text-rose-800 dark:bg-rose-950/60 dark:text-rose-300',
};

export function CompanyDirectory() {
  const [companies, setCompanies] = useState<CompanySummary[]>([]);
  const [query, setQuery] = useState('');
  const [filterMode, setFilterMode] = useState<'all' | 'verified_college' | 'caution' | 'flagged'>('all');
  const [loading, setLoading] = useState(true);

  const loadCompanies = async () => {
    setLoading(true);
    try {
      const data = await api.listCompanies({
        q: query.trim() || undefined,
        trust_status: filterMode === 'caution' || filterMode === 'flagged' ? filterMode : undefined,
        verified_only: filterMode === 'verified_college',
      });
      setCompanies(data);
    } catch {
      setCompanies([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCompanies();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filterMode]);

  const handleSearch = (e: FormEvent) => {
    e.preventDefault();
    loadCompanies();
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-lg font-bold text-slate-900 dark:text-white">
          Company Verification &amp; {collegeConfig.collegeShortName} Recruiters
        </h2>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Verified recruiters approved by the {collegeConfig.placementCellName} alongside approved student report counts.
        </p>

        <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center">
          <form onSubmit={handleSearch} className="relative flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search company name or domain..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-20 text-sm outline-none focus:border-blue-500 focus:bg-white dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
            <button
              type="submit"
              className="absolute right-1.5 top-1.5 rounded-lg bg-slate-900 px-3 py-1 text-xs font-medium text-white dark:bg-blue-600"
            >
              Filter
            </button>
          </form>

          <div className="flex flex-wrap gap-1.5">
            {[
              { id: 'all', label: 'All' },
              { id: 'verified_college', label: `Verified by ${collegeConfig.collegeShortName}` },
              { id: 'caution', label: 'Caution' },
              { id: 'flagged', label: 'Flagged' },
            ].map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setFilterMode(item.id as typeof filterMode)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  filterMode === item.id
                    ? 'bg-slate-900 text-white dark:bg-blue-600'
                    : 'border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {loading ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900">
          Loading companies...
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {companies.map((c) => (
            <div
              key={c.id}
              className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                      {c.verified_by_college || c.trust_status === 'verified' ? (
                        <ShieldCheck className="h-5 w-5 text-emerald-500" />
                      ) : c.trust_status === 'flagged' ? (
                        <ShieldAlert className="h-5 w-5 text-rose-500" />
                      ) : (
                        <Building2 className="h-5 w-5 text-slate-400" />
                      )}
                    </div>
                    <div>
                      <h3 className="text-sm font-bold text-slate-900 dark:text-white">{c.name}</h3>
                      <p className="font-mono text-xs text-slate-500 dark:text-slate-400">
                        {c.domain || 'No domain'}
                      </p>
                    </div>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold uppercase ${
                      STATUS_STYLE[c.trust_status] || STATUS_STYLE.unverified
                    }`}
                  >
                    {c.trust_status}
                  </span>
                </div>

                {c.verified_by_college && (
                  <div className="mt-3 inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300">
                    <BadgeCheck className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
                    Verified by {collegeConfig.collegeShortName}
                  </div>
                )}

                {c.verified_note && c.verified_by_college && (
                  <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">{c.verified_note}</p>
                )}
              </div>

              <div className="mt-4">
                <div className="grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 text-center text-xs dark:bg-slate-950/60">
                  <div>
                    <div className="font-bold text-slate-900 dark:text-white">{c.review_count}</div>
                    <div className="text-[11px] text-slate-500">Approved</div>
                  </div>
                  <div>
                    <div className="font-bold text-rose-600 dark:text-rose-400">
                      {c.scam_reports_count}
                    </div>
                    <div className="text-[11px] text-slate-500">Risk Reports</div>
                  </div>
                  <div>
                    <div className="font-bold text-slate-900 dark:text-white">
                      {c.domain_age_days ? `${c.domain_age_days}d` : '—'}
                    </div>
                    <div className="text-[11px] text-slate-500">Domain Age</div>
                  </div>
                </div>

                {c.website_url && (
                  <a
                    href={c.website_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-3 inline-flex items-center gap-1 truncate text-xs font-medium text-blue-600 hover:underline dark:text-blue-400"
                  >
                    {c.website_url}
                    <ExternalLink className="h-3 w-3 shrink-0" />
                  </a>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
