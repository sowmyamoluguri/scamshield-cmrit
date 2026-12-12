import { useEffect, useState } from 'react';
import { Megaphone, ShieldAlert, ShieldCheck, Users } from 'lucide-react';
import { api, getStoredToken, setStoredToken } from './api/client';
import collegeConfig from './college.config.json';
import { AuthModal } from './components/AuthModal';
import { CommunityHub } from './components/CommunityHub';
import { CompanyDirectory } from './components/CompanyDirectory';
import { AboutPage, PrivacyPage } from './components/InfoPages';
import { Navbar, type ActiveTab } from './components/Navbar';
import { OfficerDashboard } from './components/OfficerDashboard';
import { OpportunityChecker } from './components/OpportunityChecker';
import { ScanHistory } from './components/ScanHistory';
import type { CampusAlert, PlatformStats, User } from './types';

export default function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>('check');
  const [darkMode, setDarkMode] = useState<boolean>(() =>
    document.documentElement.classList.contains('dark')
  );
  const [user, setUser] = useState<User | null>(null);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [stats, setStats] = useState<PlatformStats | null>(null);
  const [alerts, setAlerts] = useState<CampusAlert[]>([]);
  const [prefillReport, setPrefillReport] = useState<{ company: string; url?: string }>({
    company: '',
  });

  const refreshHomeData = () => {
    api.getStats().then(setStats).catch(() => {});
    api.getActiveAlerts().then(setAlerts).catch(() => {});
  };

  useEffect(() => {
    document.title = `ScamShield – ${collegeConfig.collegeShortName} Placement Protection`;
    refreshHomeData();
    if (getStoredToken()) {
      api
        .getMe()
        .then(setUser)
        .catch(() => setStoredToken(null));
    }
  }, []);

  const toggleDarkMode = () => {
    const next = !darkMode;
    setDarkMode(next);
    document.documentElement.classList.toggle('dark', next);
    localStorage.setItem('scamshield-theme', next ? 'dark' : 'light');
  };

  const handleLogout = () => {
    setStoredToken(null);
    setUser(null);
    if (activeTab === 'history' || activeTab === 'officer') {
      setActiveTab('check');
    }
  };

  const handleReportCompany = (companyName: string, jobUrl?: string | null) => {
    setPrefillReport({ company: companyName, url: jobUrl || undefined });
    setActiveTab('community');
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <Navbar
        activeTab={activeTab}
        onTabChange={setActiveTab}
        darkMode={darkMode}
        onToggleDarkMode={toggleDarkMode}
        user={user}
        pendingCount={stats?.pending_reviews || 0}
        onOpenAuth={() => setAuthModalOpen(true)}
        onLogout={handleLogout}
      />

      {/* Hero Strip branded from college.config.json */}
      <section className="border-b border-slate-200/70 bg-gradient-to-b from-blue-50/70 to-slate-50 dark:border-slate-800/80 dark:from-blue-950/25 dark:to-slate-950">
        <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
          <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
            <div className="max-w-2xl">
              <div
                style={{ borderColor: `${collegeConfig.colors.primary}33`, color: collegeConfig.colors.primary }}
                className="inline-flex items-center gap-1.5 rounded-full border bg-white px-3 py-1 text-xs font-semibold shadow-sm dark:bg-slate-900 dark:text-blue-300"
              >
                <ShieldCheck className="h-3.5 w-3.5" />
                {collegeConfig.collegeName} ({collegeConfig.collegeShortName}) Campus Prototype
              </div>
              <h1 className="mt-3 text-2xl font-extrabold tracking-tight text-slate-900 dark:text-white sm:text-3xl">
                Check Any Job or Internship Offer Before You Pay or Share Documents
              </h1>
              <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                Displays an advisory risk level based on automated text/domain analysis and approved
                anonymous student reports from {collegeConfig.collegeShortName}.
              </p>
            </div>

            {stats && (
              <div className="grid grid-cols-3 gap-2.5 sm:gap-3 lg:shrink-0">
                <div className="rounded-xl border border-slate-200/90 bg-white p-3 text-center shadow-sm dark:border-slate-800 dark:bg-slate-900">
                  <div
                    className="text-lg font-extrabold"
                    style={{ color: collegeConfig.colors.primary }}
                  >
                    {stats.total_checks}
                  </div>
                  <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
                    Offers Checked
                  </div>
                </div>
                <div className="rounded-xl border border-slate-200/90 bg-white p-3 text-center shadow-sm dark:border-slate-800 dark:bg-slate-900">
                  <div className="flex items-center justify-center gap-1 text-lg font-extrabold text-rose-600 dark:text-rose-400">
                    <ShieldAlert className="h-4 w-4" />
                    {stats.high_risk_flagged}
                  </div>
                  <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
                    Risks Flagged
                  </div>
                </div>
                <div className="rounded-xl border border-slate-200/90 bg-white p-3 text-center shadow-sm dark:border-slate-800 dark:bg-slate-900">
                  <div className="flex items-center justify-center gap-1 text-lg font-extrabold text-emerald-600 dark:text-emerald-400">
                    <Users className="h-4 w-4" />
                    {stats.total_reviews}
                  </div>
                  <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
                    Approved Reports
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Active Campus Scam Alerts on Student Home Page */}
          {activeTab === 'check' && alerts.length > 0 && (
            <div className="mt-5 space-y-2.5">
              {alerts.map((alert) => (
                <div
                  key={alert.id}
                  className={`flex items-start gap-3 rounded-2xl border p-4 shadow-sm ${
                    alert.severity === 'high'
                      ? 'border-rose-200 bg-rose-50/90 text-rose-950 dark:border-rose-900/60 dark:bg-rose-950/30 dark:text-rose-100'
                      : 'border-amber-200 bg-amber-50/90 text-amber-950 dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-100'
                  }`}
                >
                  <Megaphone
                    className={`mt-0.5 h-5 w-5 shrink-0 ${
                      alert.severity === 'high' ? 'text-rose-600 dark:text-rose-400' : 'text-amber-600 dark:text-amber-400'
                    }`}
                  />
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded bg-white/80 px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-slate-800 dark:bg-slate-900 dark:text-slate-200">
                        {collegeConfig.collegeShortName} Placement Cell Alert
                      </span>
                      <h2 className="text-sm font-bold">{alert.title}</h2>
                    </div>
                    <p className="mt-1 text-xs leading-relaxed opacity-90">{alert.message}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-8">
        {activeTab === 'check' && (
          <OpportunityChecker
            onCheckCompleted={refreshHomeData}
            onReportCompany={handleReportCompany}
          />
        )}
        {activeTab === 'community' && (
          <CommunityHub
            user={user}
            prefillCompany={prefillReport.company}
            prefillUrl={prefillReport.url}
            onRequireAuth={() => setAuthModalOpen(true)}
            onReviewCreated={refreshHomeData}
          />
        )}
        {activeTab === 'companies' && <CompanyDirectory />}
        {activeTab === 'about' && <AboutPage />}
        {activeTab === 'privacy' && <PrivacyPage />}
        {activeTab === 'history' && user && <ScanHistory />}
        {activeTab === 'officer' && user?.role === 'officer' && (
          <OfficerDashboard onDataChanged={refreshHomeData} />
        )}
      </main>

      <footer className="border-t border-slate-200/80 px-4 py-6 text-center text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
        <p className="font-medium text-slate-600 dark:text-slate-300">
          Disclaimer: Risk levels shown on ScamShield are automated advisory indicators based on text/domain
          patterns and moderated student reports — never a definitive claim against any organization.
        </p>
        <p className="mt-1">
          {collegeConfig.placementCellName} · Report cyber financial fraud at{' '}
          <a
            href="https://cybercrime.gov.in"
            target="_blank"
            rel="noreferrer"
            className="font-semibold text-blue-600 hover:underline dark:text-blue-400"
          >
            cybercrime.gov.in
          </a>{' '}
          or helpline <span className="font-semibold">1930</span>.
        </p>
      </footer>

      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        onAuthSuccess={(u) => {
          setUser(u);
          refreshHomeData();
        }}
      />
    </div>
  );
}
