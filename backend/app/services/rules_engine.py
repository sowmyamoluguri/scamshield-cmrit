import json
import re
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

import yaml

from app.config import settings
from app.schemas import HighlightSpan, RedFlagItem


SEVERITY_ORDER = {"critical": 4, "high": 3, "medium": 2, "low": 1}


class RedFlagRulesEngine:
    """Configurable YAML/JSON rule-based red-flag engine with phrase offset extraction."""

    def __init__(self, config_path: Optional[str] = None) -> None:
        self.config_path = Path(config_path or settings.red_flags_config_path)
        self.config: dict[str, Any] = self._load_config()

    def _load_config(self) -> dict[str, Any]:
        raw = self.config_path.read_text(encoding="utf-8")
        if self.config_path.suffix.lower() == ".json":
            return json.loads(raw)
        return yaml.safe_load(raw)

    def reload(self) -> None:
        self.config = self._load_config()

    @property
    def free_email_domains(self) -> set[str]:
        return {d.lower().strip() for d in self.config.get("free_email_domains", [])}

    @property
    def shortener_domains(self) -> set[str]:
        return {d.lower().strip() for d in self.config.get("shortener_domains", [])}

    def evaluate(
        self,
        text: str,
        recruiter_email: Optional[str] = None,
        job_url: Optional[str] = None,
        recruiter_phone: Optional[str] = None,
    ) -> tuple[float, list[RedFlagItem], list[HighlightSpan]]:
        flags_by_id: dict[str, RedFlagItem] = {}
        raw_highlights: list[HighlightSpan] = []

        for rule in self.config.get("rules", []):
            rule_id = rule["id"]
            matched_phrases: list[str] = []

            for pattern in rule.get("patterns", []):
                try:
                    for match in re.finditer(pattern, text):
                        phrase = match.group(0).strip()
                        if not phrase:
                            continue
                        if phrase not in matched_phrases:
                            matched_phrases.append(phrase)
                        raw_highlights.append(
                            HighlightSpan(
                                start=match.start(),
                                end=match.end(),
                                matched_text=text[match.start() : match.end()],
                                rule_id=rule_id,
                                severity=rule["severity"],
                                title=rule["title"],
                            )
                        )
                except re.error:
                    continue

            if matched_phrases:
                flags_by_id[rule_id] = RedFlagItem(
                    rule_id=rule_id,
                    title=rule["title"],
                    category=rule["category"],
                    severity=rule["severity"],
                    weight=int(rule["weight"]),
                    description=rule["description"],
                    matched_phrases=matched_phrases[:6],
                )

        # Structured field checks: recruiter_email against free webmail domains
        if recruiter_email and "@" in recruiter_email:
            email_domain = recruiter_email.strip().lower().split("@")[-1]
            if email_domain in self.free_email_domains:
                rule_id = "free_email_recruiter_field"
                flags_by_id[rule_id] = RedFlagItem(
                    rule_id=rule_id,
                    title="Recruiter Using Free Personal Email Domain",
                    category="identity_mismatch",
                    severity="high",
                    weight=22,
                    description=(
                        f"Recruiter email '{recruiter_email.strip()}' uses '{email_domain}', a free consumer "
                        "email service rather than a verified corporate domain."
                    ),
                    matched_phrases=[recruiter_email.strip()],
                )

        # Structured field checks: job_url shortener / Google Form check
        if job_url and job_url.strip():
            parsed = urlparse(job_url.strip() if "://" in job_url else f"https://{job_url.strip()}")
            host = (parsed.netloc or "").lower().removeprefix("www.")
            if host in self.shortener_domains or host in {"forms.gle", "docs.google.com"}:
                rule_id = "suspicious_job_url_field"
                flags_by_id[rule_id] = RedFlagItem(
                    rule_id=rule_id,
                    title="Unverified Shortlink or Informal Form URL",
                    category="link_safety",
                    severity="medium",
                    weight=14,
                    description=f"The application URL hosts on '{host}' instead of an official company careers page.",
                    matched_phrases=[job_url.strip()],
                )

        # Spelling / formatting anomaly heuristic
        spelling_cfg = self.config.get("spelling_heuristic", {})
        if spelling_cfg.get("enabled", True) and text.strip():
            anomalies: list[str] = []
            lower_text = text.lower()
            for typo in spelling_cfg.get("misspellings", []):
                for match in re.finditer(re.escape(typo.lower()), lower_text):
                    anomalies.append(text[match.start() : match.end()])
                    raw_highlights.append(
                        HighlightSpan(
                            start=match.start(),
                            end=match.end(),
                            matched_text=text[match.start() : match.end()],
                            rule_id="spelling_grammar_anomalies",
                            severity=spelling_cfg.get("severity", "medium"),
                            title=spelling_cfg.get("title", "Unprofessional Formatting / Spelling Anomalies"),
                        )
                    )

            # Excessive exclamation marks or ALL CAPS shout words (>=5 chars, excluding common acronyms)
            for match in re.finditer(r"!{2,}", text):
                anomalies.append(match.group(0))
                raw_highlights.append(
                    HighlightSpan(
                        start=match.start(),
                        end=match.end(),
                        matched_text=match.group(0),
                        rule_id="spelling_grammar_anomalies",
                        severity=spelling_cfg.get("severity", "medium"),
                        title=spelling_cfg.get("title", "Unprofessional Formatting / Spelling Anomalies"),
                    )
                )

            caps_matches = [
                m
                for m in re.finditer(r"\b[A-Z]{5,}\b", text)
                if m.group(0) not in {"INDIA", "HTTPS", "PHONE", "EMAIL", "FRESHERS", "INTERN"}
            ]
            if len(caps_matches) >= 3:
                for m in caps_matches[:4]:
                    anomalies.append(m.group(0))
                    raw_highlights.append(
                        HighlightSpan(
                            start=m.start(),
                            end=m.end(),
                            matched_text=m.group(0),
                            rule_id="spelling_grammar_anomalies",
                            severity=spelling_cfg.get("severity", "medium"),
                            title=spelling_cfg.get("title", "Unprofessional Formatting / Spelling Anomalies"),
                        )
                    )

            if anomalies:
                flags_by_id["spelling_grammar_anomalies"] = RedFlagItem(
                    rule_id="spelling_grammar_anomalies",
                    title=spelling_cfg.get("title", "Unprofessional Formatting / Spelling Anomalies"),
                    category="content_quality",
                    severity=spelling_cfg.get("severity", "medium"),
                    weight=int(spelling_cfg.get("weight", 14)),
                    description=spelling_cfg.get(
                        "description",
                        "Misspellings or aggressive formatting often indicate forged offer letters.",
                    ),
                    matched_phrases=list(dict.fromkeys(anomalies))[:6],
                )

        # Compute bounded rule score
        max_score = float(self.config.get("scoring", {}).get("max_rule_score", 100))
        total_weight = sum(flag.weight for flag in flags_by_id.values())
        rule_score = min(max_score, float(total_weight))

        sorted_flags = sorted(
            flags_by_id.values(),
            key=lambda f: (SEVERITY_ORDER.get(f.severity, 0), f.weight),
            reverse=True,
        )
        merged_highlights = self._merge_highlights(raw_highlights)
        return round(rule_score, 1), sorted_flags, merged_highlights

    @staticmethod
    def _merge_highlights(spans: list[HighlightSpan]) -> list[HighlightSpan]:
        if not spans:
            return []
        ordered = sorted(
            spans,
            key=lambda s: (s.start, -SEVERITY_ORDER.get(s.severity, 0), -(s.end - s.start)),
        )
        result: list[HighlightSpan] = []
        for span in ordered:
            if not result:
                result.append(span)
                continue
            prev = result[-1]
            if span.start < prev.end:
                # Keep the higher-severity or longer span on overlap
                prev_rank = (SEVERITY_ORDER.get(prev.severity, 0), prev.end - prev.start)
                cur_rank = (SEVERITY_ORDER.get(span.severity, 0), span.end - span.start)
                if cur_rank > prev_rank:
                    result[-1] = span
            else:
                result.append(span)
        return result


_rules_engine: Optional[RedFlagRulesEngine] = None


def get_rules_engine() -> RedFlagRulesEngine:
    global _rules_engine
    if _rules_engine is None:
        _rules_engine = RedFlagRulesEngine()
    return _rules_engine
