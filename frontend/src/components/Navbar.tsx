import {
  BadgeCheck,
  Building2,
  HelpCircle,
  History,
  Lock,
  LogOut,
  MessageSquareWarning,
  Moon,
  ShieldAlert,
  ShieldCheck,
  Sun,
} from 'lucide-react';
import collegeConfig from '../college.config.json';
import type { User } from '../types';

export type ActiveTab = 'check' | 'community' | 'companies' | 'history' | 'officer' | 'about' | 'privacy';

interface NavbarProps {
  activeTab: ActiveTab;
  onTabChange: (tab: ActiveTab) => void;
  darkMode: boolean;
  onToggleDarkMode: () => void;
  user: User | null;
  pendingCount?: number;
  onOpenAuth: () => void;
  onLogout: () => void;
}

export function Navbar({
  activeTab,
  onTabChange,
  darkMode,
  onToggleDarkMode,
  user,
  pendingCount = 0,
  onOpenAuth,
  onLogout,
}: NavbarProps) {
  const isOfficer = user?.role === 'officer';

  const navItems: {
    id: ActiveTab;
    label: string;
    icon: typeof ShieldCheck;
    visible: boolean;
    badge?: number;
  }[] = [
    { id: 'check', label: 'Check Offer', icon: ShieldCheck, visible: true },
    { id: 'community', label: 'Student Reports', icon: MessageSquareWarning, visible: true },
    { id: 'companies', label: 'Companies', icon: Building2, visible: true },
    { id: 'about', label: 'How It Works', icon: HelpCircle, visible: true },
    { id: 'privacy', label: 'Privacy', icon: Lock, visible: true },
    { id: 'history', label: 'My Scans', icon: History, visible: Boolean(user) },
    {
      id: 'officer',
      label: 'Officer Dashboard',
      icon: ShieldAlert,
      visible: isOfficer,
      badge: pendingCount > 0 ? pendingCount : undefined,
    },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/95 backdrop-blur-md dark:border-slate-800 dark:bg-slate-900/95">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <button
          type="button"
          onClick={() => onTabChange('check')}
          className="flex items-center gap-2.5 text-left"
        >
          <img
            src={collegeConfig.logoUrl}
            alt={`${collegeConfig.collegeShortName} Logo`}
            className="h-10 w-10 rounded-xl shadow-sm"
          />
          <div>
            <div className="flex items-center gap-1.5">
              <span className="text-base font-bold tracking-tight text-slate-900 dark:text-white sm:text-lg">
                ScamShield
              </span>
              <span
                className="rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-white"
                style={{ backgroundColor: collegeConfig.colors.primary }}
              >
                {collegeConfig.collegeShortName}
              </span>
            </div>
            <p className="hidden text-xs text-slate-500 dark:text-slate-400 sm:block">
              {collegeConfig.placementCellName}
            </p>
          </div>
        </button>

        {/* Desktop Nav */}
        <nav className="hidden items-center gap-1 md:flex">
          {navItems
            .filter((item) => item.visible)
            .map((item) => {
              const Icon = item.icon;
              const active = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onTabChange(item.id)}
                  style={active ? { color: collegeConfig.colors.primary } : undefined}
                  className={`flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
                    active
                      ? 'bg-blue-50 font-semibold dark:bg-blue-950/60 dark:text-blue-300'
                      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {item.label}
                  {item.badge !== undefined && (
                    <span className="ml-0.5 rounded-full bg-amber-500 px-1.5 py-0.5 text-[10px] font-bold text-white">
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
        </nav>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onToggleDarkMode}
            aria-label="Toggle dark mode"
            className="rounded-lg border border-slate-200 p-2 text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
          >
            {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          {user ? (
            <div className="flex items-center gap-2">
              <div className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200">
                <BadgeCheck className="h-4 w-4 text-emerald-500" />
                <span className="max-w-[110px] truncate">{user.full_name}</span>
                <span className="rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-bold uppercase text-slate-700 dark:bg-slate-700 dark:text-slate-200">
                  {user.role === 'officer' ? 'Officer' : 'Student'}
                </span>
              </div>
              <button
                type="button"
                onClick={onLogout}
                aria-label="Sign out"
                className="rounded-lg border border-slate-200 p-2 text-slate-600 transition hover:bg-rose-50 hover:text-rose-600 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-rose-950/40 dark:hover:text-rose-400"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <button
              type="button"
              onClick={onOpenAuth}
              style={{ backgroundColor: collegeConfig.colors.primary }}
              className="rounded-lg px-3.5 py-2 text-sm font-semibold text-white shadow-sm transition hover:opacity-90"
            >
              Sign In
            </button>
          )}
        </div>
      </div>

      {/* Mobile Nav */}
      <div className="flex items-center gap-1 overflow-x-auto border-t border-slate-100 px-3 py-1.5 dark:border-slate-800 md:hidden">
        {navItems
          .filter((item) => item.visible)
          .map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onTabChange(item.id)}
                className={`flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                  active
                    ? 'bg-blue-50 text-blue-700 dark:bg-blue-950/70 dark:text-blue-300'
                    : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {item.label}
                {item.badge !== undefined && (
                  <span className="rounded-full bg-amber-500 px-1.5 py-0.5 text-[10px] font-bold text-white">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
      </div>
    </header>
  );
}
