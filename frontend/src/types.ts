export interface User {
  id: number;
  email: string;
  full_name: string;
  usn?: string | null;
  role: 'student' | 'officer' | string;
  account_status?: string;
  college_email?: string | null;
  college_name?: string | null;
  college_verified: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token?: string | null;
  token_type: string;
  user: User;
  requires_officer_approval?: boolean;
  message?: string | null;
}

export interface RosterStudent {
  id: number;
  email: string;
  usn: string;
  full_name: string;
  department?: string | null;
  created_at: string;
}

export interface HighlightSpan {
  start: number;
  end: number;
  matched_text: string;
  rule_id: string;
  severity: 'critical' | 'high' | 'medium' | 'low' | string;
  title: string;
}

export interface RedFlagItem {
  rule_id: string;
  title: string;
  category: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
  weight: number;
  description: string;
  matched_phrases: string[];
}

export interface AIRedFlagItem {
  phrase: string;
  reason: string;
}

export interface CompanyVerificationResult {
  provider_name: string;
  domain?: string | null;
  website_present: boolean;
  website_reachable: boolean;
  domain_age_days?: number | null;
  email_domain_matches_website?: boolean | null;
  is_free_email_provider: boolean;
  is_lookalike_domain: boolean;
  trust_indicator: 'Verified' | 'Caution' | 'Unverified' | 'High Risk';
  verification_risk_score: number;
  summary: string;
  notes: string[];
}

export interface ScoreBreakdown {
  ml_score: number;
  rule_score: number;
  ai_score?: number | null;
  community_score?: number | null;
  verification_score: number;
  ml_model_name: string;
  ai_provider: string;
  ai_fallback_used: boolean;
  weights_used: Record<string, number>;
}

export interface ExtractOfferResponse {
  filename: string;
  extracted_text: string;
  extraction_method: string;
  warning?: string | null;
  auto_filled: {
    company_name?: string | null;
    recruiter_email?: string | null;
    recruiter_phone?: string | null;
    detected_amounts?: string[];
  };
}

export interface OpportunityCheckResponse {
  id: number;
  company_name?: string | null;
  job_url?: string | null;
  recruiter_email?: string | null;
  recruiter_phone?: string | null;
  uploaded_filename?: string | null;
  analyzed_text: string;
  risk_score: number;
  risk_label: 'Low Risk' | 'Suspicious' | 'High Risk';
  verified_by_college: boolean;
  verified_by_label?: string | null;
  breakdown: ScoreBreakdown;
  red_flags: RedFlagItem[];
  highlights: HighlightSpan[];
  ai_explanation?: string | null;
  ai_red_flags: AIRedFlagItem[];
  suggested_questions: string[];
  verification: CompanyVerificationResult;
  community_summary: {
    review_count?: number;
    scam_reports?: number;
    suspicious_reports?: number;
    legit_reports?: number;
    fee_reports?: number;
    matched_company_id?: number | null;
  };
  safety_tips: string[];
  disclaimer: string;
  created_at: string;
}

export interface ReviewModerationHint {
  ai_summary: string;
  spam_or_abuse_flag: boolean;
  spam_or_abuse_reason?: string | null;
  duplicate_flag: boolean;
  duplicate_reason?: string | null;
}

export interface CommunityReview {
  id: number;
  company_id?: number | null;
  company_name: string;
  opportunity_title: string;
  opportunity_url?: string | null;
  verdict: 'legit' | 'suspicious' | 'scam';
  rating: number;
  asked_for_fee: boolean;
  fee_amount_inr?: number | null;
  role_location?: string | null;
  comment: string;
  helpful_count: number;
  status: 'pending' | 'approved' | 'rejected' | string;
  moderation_reason?: string | null;
  moderation_hints?: ReviewModerationHint | null;
  author_name: string;
  author_college_verified: boolean;
  created_at: string;
}

export interface CompanySummary {
  id: number;
  name: string;
  domain?: string | null;
  website_url?: string | null;
  industry?: string | null;
  trust_status: 'verified' | 'caution' | 'unverified' | 'flagged' | string;
  domain_age_days?: number | null;
  is_verified_entity: boolean;
  verified_by_college: boolean;
  verified_note?: string | null;
  review_count: number;
  scam_reports_count: number;
  legit_reports_count: number;
  community_risk_score?: number | null;
  average_rating?: number | null;
}

export interface CampusAlert {
  id: number;
  title: string;
  message: string;
  severity: 'high' | 'medium' | 'info' | string;
  is_active: boolean;
  created_at: string;
}

export interface PlatformStats {
  total_checks: number;
  high_risk_flagged: number;
  total_reviews: number;
  pending_reviews: number;
  tracked_companies: number;
  verified_recruiters: number;
}
