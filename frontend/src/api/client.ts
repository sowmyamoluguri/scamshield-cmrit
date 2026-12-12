import type {
  AuthResponse,
  CampusAlert,
  CommunityReview,
  CompanySummary,
  ExtractOfferResponse,
  OpportunityCheckResponse,
  PlatformStats,
  RosterStudent,
  User,
} from '../types';

const API_BASE =
  typeof window !== 'undefined' && window.location.hostname.endsWith('.vercel.app')
    ? ''
    : import.meta.env.VITE_API_BASE_URL || '';
const TOKEN_KEY = 'scamshield-token';

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const text = await res.text();
      if (text) {
        const err = JSON.parse(text);
        if (typeof err.detail === 'string') {
          message = err.detail;
        } else if (Array.isArray(err.detail) && err.detail[0]?.msg) {
          message = err.detail[0].msg;
        }
      } else if (res.status >= 500) {
        message = 'Backend server is unreachable. Please ensure the FastAPI server is running on port 8000.';
      }
    } catch {
      if (res.status >= 500) {
        message = 'Backend server error. Please check that the FastAPI server is running on port 8000.';
      }
    }
    throw new Error(message);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return res.json() as Promise<T>;
}

export const api = {
  getStats(): Promise<PlatformStats> {
    return request<PlatformStats>('/api/stats');
  },

  getActiveAlerts(): Promise<CampusAlert[]> {
    return request<CampusAlert[]>('/api/alerts');
  },

  signup(payload: { email: string; full_name: string; usn: string; password: string }): Promise<AuthResponse> {
    return request<AuthResponse>('/api/auth/signup', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  login(payload: { email: string; password: string }): Promise<AuthResponse> {
    return request<AuthResponse>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getMe(): Promise<User> {
    return request<User>('/api/auth/me');
  },

  extractOfferDocument(file: File): Promise<ExtractOfferResponse> {
    const fd = new FormData();
    fd.append('file', file);
    return request<ExtractOfferResponse>('/api/opportunities/extract', {
      method: 'POST',
      body: fd,
    });
  },

  checkOpportunity(formData: FormData): Promise<OpportunityCheckResponse> {
    return request<OpportunityCheckResponse>('/api/opportunities/check', {
      method: 'POST',
      body: formData,
    });
  },

  getHistory(): Promise<OpportunityCheckResponse[]> {
    return request<OpportunityCheckResponse[]>('/api/opportunities/history');
  },

  listReviews(params?: { q?: string; verdict?: string; company_id?: number }): Promise<CommunityReview[]> {
    const sp = new URLSearchParams();
    if (params?.q) sp.set('q', params.q);
    if (params?.verdict && params.verdict !== 'all') sp.set('verdict', params.verdict);
    if (params?.company_id) sp.set('company_id', String(params.company_id));
    const qs = sp.toString();
    return request<CommunityReview[]>(`/api/reviews${qs ? `?${qs}` : ''}`);
  },

  listMyReviews(): Promise<CommunityReview[]> {
    return request<CommunityReview[]>('/api/reviews/mine');
  },

  createReview(payload: {
    company_name: string;
    opportunity_title: string;
    opportunity_url?: string;
    verdict: 'legit' | 'suspicious' | 'scam';
    rating: number;
    asked_for_fee: boolean;
    fee_amount_inr?: number;
    role_location?: string;
    comment: string;
  }): Promise<CommunityReview> {
    return request<CommunityReview>('/api/reviews', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  markReviewHelpful(id: number): Promise<CommunityReview> {
    return request<CommunityReview>(`/api/reviews/${id}/helpful`, {
      method: 'POST',
    });
  },

  listCompanies(params?: { q?: string; trust_status?: string; verified_only?: boolean }): Promise<CompanySummary[]> {
    const sp = new URLSearchParams();
    if (params?.q) sp.set('q', params.q);
    if (params?.trust_status && params.trust_status !== 'all') sp.set('trust_status', params.trust_status);
    if (params?.verified_only) sp.set('verified_only', 'true');
    const qs = sp.toString();
    return request<CompanySummary[]>(`/api/companies${qs ? `?${qs}` : ''}`);
  },

  // Placement Officer Endpoints
  officerListReviews(status: string = 'pending'): Promise<CommunityReview[]> {
    return request<CommunityReview[]>(`/api/officer/reviews?status=${encodeURIComponent(status)}`);
  },

  officerModerateReview(
    reviewId: number,
    action: 'approve' | 'reject',
    reason?: string
  ): Promise<CommunityReview> {
    return request<CommunityReview>(`/api/officer/reviews/${reviewId}/moderate`, {
      method: 'POST',
      body: JSON.stringify({ action, reason: reason || undefined }),
    });
  },

  officerListCompanies(): Promise<CompanySummary[]> {
    return request<CompanySummary[]>('/api/officer/verified-recruiters');
  },

  officerAddVerifiedRecruiter(payload: {
    company_name: string;
    domain?: string;
    website_url?: string;
    industry?: string;
    verified_note?: string;
  }): Promise<CompanySummary> {
    return request<CompanySummary>('/api/officer/verified-recruiters', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  officerToggleVerifiedRecruiter(companyId: number): Promise<CompanySummary> {
    return request<CompanySummary>(`/api/officer/verified-recruiters/${companyId}/toggle`, {
      method: 'PATCH',
    });
  },

  officerListAlerts(): Promise<CampusAlert[]> {
    return request<CampusAlert[]>('/api/officer/alerts');
  },

  officerCreateAlert(payload: { title: string; message: string; severity: 'high' | 'medium' | 'info' }): Promise<CampusAlert> {
    return request<CampusAlert>('/api/officer/alerts', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  officerToggleAlert(alertId: number): Promise<CampusAlert> {
    return request<CampusAlert>(`/api/officer/alerts/${alertId}/toggle`, {
      method: 'PATCH',
    });
  },

  officerDeleteAlert(alertId: number): Promise<void> {
    return request<void>(`/api/officer/alerts/${alertId}`, {
      method: 'DELETE',
    });
  },

  officerListStudents(status: string = 'pending'): Promise<User[]> {
    return request<User[]>(`/api/officer/students?status=${encodeURIComponent(status)}`);
  },

  officerVerifyStudent(userId: number, action: 'approve' | 'reject'): Promise<User> {
    return request<User>(`/api/officer/students/${userId}/verify`, {
      method: 'POST',
      body: JSON.stringify({ action }),
    });
  },

  officerListRoster(): Promise<RosterStudent[]> {
    return request<RosterStudent[]>('/api/officer/roster');
  },

  officerAddRosterStudent(payload: {
    email: string;
    usn: string;
    full_name: string;
    department?: string;
  }): Promise<RosterStudent> {
    return request<RosterStudent>('/api/officer/roster', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  officerDeleteRosterStudent(rosterId: number): Promise<void> {
    return request<void>(`/api/officer/roster/${rosterId}`, {
      method: 'DELETE',
    });
  },
};
