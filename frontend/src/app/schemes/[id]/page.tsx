"use client";

export const dynamic = "force-dynamic";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  ArrowLeft,
  CheckCircle2,
  ExternalLink,
  RefreshCw,
} from "lucide-react";
import {
  checkSchemeEligibility,
  fetchSchemeDetail,
  NextQuestionData,
  SchemeCheckResponse,
  SchemeDetailData,
} from "@/lib/api";
import { Language, STRINGS } from "@/lib/strings";
import { NavigationRail } from "@/components/NavigationRail";
import { Footer } from "@/components/Footer";

export default function SchemeDetailPage() {
  const params = useParams();
  const schemeId = Number(params?.id);

  const [lang, setLang] = useState<Language>("en");
  const t = STRINGS[lang];

  const [scheme, setScheme] = useState<SchemeDetailData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"overview" | "eligibility" | "documents" | "apply">("overview");

  // "Do I qualify?" inline stepper state
  const [checkResult, setCheckResult] = useState<SchemeCheckResponse | null>(null);
  const [answers, setAnswers] = useState<Record<string, unknown>>({});
  const [activeQuestionIdx, setActiveQuestionIdx] = useState(0);



  useEffect(() => {
    const savedLang = sessionStorage.getItem("yojana_lang") as Language | null;
    if (savedLang) setLang(savedLang);
  }, []);

  const handleLanguageToggle = () => {
    const next: Language = lang === "en" ? "hi" : "en";
    setLang(next);
    sessionStorage.setItem("yojana_lang", next);
  };

  const loadSchemeData = useCallback(() => {
    if (!schemeId) return;
    setLoading(true);
    setError(null);
    fetchSchemeDetail(schemeId, lang)
      .then((data) => setScheme(data))
      .catch((err) => {
        console.error("Scheme fetch error:", err);
        setError(err instanceof Error ? err.message : "Cannot reach the server.");
      })
      .finally(() => setLoading(false));
  }, [schemeId, lang]);

  useEffect(() => {
    loadSchemeData();
  }, [loadSchemeData]);

  // Initial qualification check
  useEffect(() => {
    if (!schemeId) return;
    let stored: Record<string, unknown> = {};
    const raw = sessionStorage.getItem("yojana_answers");
    if (raw) {
      try {
        stored = JSON.parse(raw);
      } catch {}
    }
    setAnswers(stored);

    const savedSessionId = sessionStorage.getItem("yojana_session_id");
    checkSchemeEligibility(schemeId, stored, savedSessionId, lang)
      .then((res) => setCheckResult(res))
      .catch((err) => console.error("Initial check error:", err));
  }, [schemeId, lang]);

  const handleAnswerStep = async (field: string, value: unknown, isUnknown = false) => {
    const nextAnswers = {
      ...answers,
      [field]: isUnknown ? "unknown" : value,
    };
    setAnswers(nextAnswers);
    sessionStorage.setItem("yojana_answers", JSON.stringify(nextAnswers));

    const questions = checkResult?.questions || [];
    if (activeQuestionIdx + 1 < questions.length) {
      setActiveQuestionIdx((i) => i + 1);
    } else {
      const savedSessionId = sessionStorage.getItem("yojana_session_id");
      try {
        const updated = await checkSchemeEligibility(schemeId, nextAnswers, savedSessionId, lang);
        setCheckResult(updated);
        setActiveQuestionIdx(updated.questions.length);
      } catch (err) {
        console.error("Stepper re-evaluation failed:", err);
      }
    }
  };

  const currentQuestions = checkResult?.questions || [];
  const hasPendingQuestions =
    checkResult?.status === "NEEDS_INFO" &&
    currentQuestions.length > 0 &&
    activeQuestionIdx < currentQuestions.length;
  const currentQ: NextQuestionData | undefined = currentQuestions[activeQuestionIdx];

  return (
    <div className="min-h-screen flex flex-col bg-offwhite dark:bg-offwhite-dark text-ink dark:text-slate-100 dot-grid transition-colors">
      <NavigationRail lang={lang} onLanguageToggle={handleLanguageToggle} t={t} />

      <div className="w-full flex-1 flex flex-col justify-between">
        <main className="max-w-7xl mx-auto w-full px-4 sm:px-6 py-6 space-y-6">
          {/* Back navigation */}
          <Link
            href="/schemes"
            className="inline-flex items-center gap-1.5 text-xs font-bold text-ink-muted hover:text-ink bg-offwhite-surface dark:bg-offwhite-darkSurface border border-offwhite-border dark:border-offwhite-darkBorder px-3 py-1.5 rounded-lg transition-all"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>{t.schemesDashboard}</span>
          </Link>

          {/* Loading state */}
          {loading && (
            <div className="py-20 flex flex-col items-center justify-center text-center space-y-3">
              <RefreshCw className="w-8 h-8 text-teal-deep animate-spin" />
              <p className="text-xs font-semibold text-ink-muted">{t.loading}</p>
            </div>
          )}

          {/* Error state */}
          {error && (
            <div className="p-4 rounded-card bg-coral-50 border border-coral/30 text-coral flex items-center justify-between gap-3 text-xs">
              <span className="font-semibold">{error}</span>
              <button
                onClick={loadSchemeData}
                className="px-3 py-1 bg-coral text-white font-bold rounded-lg shrink-0"
              >
                {t.errorRetry}
              </button>
            </div>
          )}

          {/* Main content */}
          {!loading && scheme && (
            <div className="space-y-6">
              {/* Header Box - PART 7: #1B4332 dark green with scheme name in white, ministry in white 70%, and "Government Portal ↗" button in #C9A84C gold. */}
              <div className="rounded-2xl bg-[#1B4332] text-white p-6 sm:p-8 space-y-4 shadow-sm">
                <div className="flex items-center justify-between gap-3 flex-wrap">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-[10px] font-black uppercase px-2.5 py-0.5 rounded-sm bg-white/20 text-white">
                      {scheme.level} Scheme
                    </span>
                    {scheme.state && (
                      <span className="text-[10px] font-bold text-white/80">
                        {scheme.state}
                      </span>
                    )}
                    {scheme.is_sample && (
                      <span className="text-[10px] font-bold px-1.5 py-0.5 rounded-sm bg-[#E07B39] text-white">
                        SAMPLE
                      </span>
                    )}
                  </div>

                  {scheme.apply_url && scheme.apply_url.trim() && (
                    <div className="flex items-center gap-2">
                      <a
                        href={scheme.apply_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="px-4 py-2 rounded-xl bg-[#C9A84C] hover:bg-[#b5953e] text-[#1B4332] font-black text-xs inline-flex items-center gap-1.5 transition-colors shadow-xs"
                      >
                        <span>{lang === "hi" ? "सरकारी पोर्टल ↗" : "Government Portal ↗"}</span>
                      </a>
                      {scheme.apply_url.trim().toLowerCase().endsWith(".pdf") && (
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-100 text-amber-900">
                          {t.opensPdfWarning}
                        </span>
                      )}
                    </div>
                  )}
                </div>

                <h1 className="text-2xl sm:text-3xl font-black text-white font-heading">
                  {scheme.name}
                </h1>

                {scheme.ministry && (
                  <p className="text-sm text-white/70">
                    {scheme.ministry}
                  </p>
                )}
              </div>

              {/* Tabs */}
              <div className="flex border-b border-[#E8E0D0] dark:border-[#2A3F35]">
                {(["overview", "eligibility", "documents", "apply"] as const).map((tab) => (
                  <button
                    key={tab}
                    onClick={() => setActiveTab(tab)}
                    className={`px-5 py-3 text-xs sm:text-sm font-bold transition-all border-b-2 ${
                      activeTab === tab
                        ? "border-[#E07B39] text-[#1B4332] dark:text-[#C9A84C]"
                        : "border-transparent text-[#5C5C5C] hover:text-[#1A1A1A] dark:hover:text-white"
                    }`}
                  >
                    {tab === "overview"
                      ? (lang === "hi" ? "विवरण" : "Overview")
                      : tab === "eligibility"
                      ? t.tabEligibility
                      : tab === "documents"
                      ? t.tabDocuments
                      : t.tabApply}
                  </button>
                ))}
              </div>

              {/* Tab 0: Overview */}
              {activeTab === "overview" && (
                <div className="p-6 sm:p-8 rounded-2xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-white dark:bg-[#162820] space-y-4">
                  <div className="p-4 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] space-y-2">
                    <span className="text-xs font-bold uppercase tracking-wider text-[#1B4332] dark:text-[#C9A84C] block">
                      {t.benefitLabel}
                    </span>
                    <p className="text-sm sm:text-base font-semibold text-[#1A1A1A] dark:text-white leading-relaxed">
                      {scheme.benefit_summary}
                    </p>
                    {scheme.benefit_amount_yearly && (
                      <div className="pt-2 text-xs sm:text-sm text-[#5C5C5C] dark:text-slate-400">
                        <span>{lang === "hi" ? "वार्षिक वित्तीय लाभ: " : "Annual Financial Benefit: "}</span>
                        <span className="font-bold text-[#1B4332] dark:text-[#C9A84C]">
                          ₹{scheme.benefit_amount_yearly.toLocaleString("en-IN")} / year
                        </span>
                      </div>
                    )}
                  </div>

                  {scheme.source_url && scheme.source_url.trim() && (
                    <div className="pt-2">
                      <a
                        href={scheme.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-xs sm:text-sm font-semibold text-[#1B4332] dark:text-[#C9A84C] hover:underline inline-flex items-center gap-1.5"
                      >
                        <span>{t.viewOfficialSource}</span>
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    </div>
                  )}
                </div>
              )}

              {/* Tab 1: Eligibility */}
              {activeTab === "eligibility" && (
                <div className="p-6 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface space-y-4">
                  {/* Official Eligibility Criteria Checklist */}
                  {Array.isArray(scheme.eligibility_summary) && scheme.eligibility_summary.length > 0 ? (
                    <div className="space-y-3">
                      <h3 className="text-xs font-bold uppercase tracking-wider text-ink-muted">
                        {t.eligibilityCriteria}
                      </h3>
                      <ul className="space-y-2 text-xs">
                        {scheme.eligibility_summary.map((item, i) => (
                          <li
                            key={i}
                            className="flex items-start gap-2.5 p-3 rounded-xl bg-[#FDFBF7] dark:bg-[#0E1A14] border border-[#E8E0D0] dark:border-[#2A3F35]"
                          >
                            <span className="w-2.5 h-2.5 rounded-full bg-[#E07B39] shrink-0 mt-1.5" />
                            <span className="text-[#1A1A1A] dark:text-slate-200">{item}</span>
                          </li>
                        ))}
                      </ul>
                      <p className="text-[11px] text-ink-muted italic pt-1">
                        {t.eligibilityDisclaimer}
                      </p>
                      {scheme.source_url && scheme.source_url.trim() && (
                        <div>
                          <a
                            href={scheme.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-xs font-semibold text-teal-deep dark:text-amber-warm hover:underline inline-flex items-center gap-1"
                          >
                            <span>{t.viewOfficialSource}</span>
                            <ExternalLink className="w-3 h-3" />
                          </a>
                        </div>
                      )}
                    </div>
                  ) : typeof scheme.eligibility_summary === "string" && scheme.eligibility_summary.trim() ? (
                    <div className="space-y-3">
                      <h3 className="text-xs font-bold uppercase tracking-wider text-ink-muted">
                        {t.eligibilityCriteria}
                      </h3>
                      <p className="text-xs text-ink dark:text-slate-200">{scheme.eligibility_summary}</p>
                      <p className="text-[11px] text-ink-muted italic pt-1">
                        {t.eligibilityDisclaimer}
                      </p>
                      {scheme.source_url && scheme.source_url.trim() && (
                        <div>
                          <a
                            href={scheme.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-xs font-semibold text-teal-deep dark:text-amber-warm hover:underline inline-flex items-center gap-1"
                          >
                            <span>{t.viewOfficialSource}</span>
                            <ExternalLink className="w-3 h-3" />
                          </a>
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="p-4 rounded-xl border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/40 dark:bg-offwhite-dark/30 space-y-2 text-xs">
                      <p className="text-ink-light dark:text-slate-300">
                        {lang === "hi"
                          ? "पात्रता मानदंडों का सत्यापन किया जा रहा है। वर्तमान पात्रता आवश्यकताओं के लिए आधिकारिक स्रोत देखें।"
                          : "Eligibility criteria are being verified. Check the official source for current eligibility requirements."}
                      </p>
                      {scheme.source_url && scheme.source_url.trim() && (
                        <div>
                          <a
                            href={scheme.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-xs font-semibold text-teal-deep dark:text-amber-warm hover:underline inline-flex items-center gap-1"
                          >
                            <span>{t.viewOfficialSource}</span>
                            <ExternalLink className="w-3 h-3" />
                          </a>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Optional Interactive Evaluation Stepper if rule criteria exist */}
                  {scheme.criteria && scheme.criteria.length > 0 && (
                    <div className="space-y-3 pt-3 border-t border-offwhite-border dark:border-offwhite-darkBorder">
                      <div className="p-4 rounded-xl border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/40 dark:bg-offwhite-dark/30 space-y-3">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-black font-heading text-teal-deep dark:text-amber-warm">
                            {t.doIQualify}
                          </span>
                          {checkResult && (
                            <span
                              className={`text-[10px] font-black uppercase px-2 py-0.5 rounded-sm border ${
                                checkResult.status === "ELIGIBLE"
                                  ? "bg-emerald-50 text-emerald-700 border-emerald-300"
                                  : checkResult.status === "NOT_ELIGIBLE"
                                  ? "bg-coral-50 text-coral border-coral/30"
                                  : "bg-amber-50 text-amber-700 border-amber-300"
                              }`}
                            >
                              {checkResult.status === "ELIGIBLE"
                                ? t.verdictEligible
                                : checkResult.status === "NOT_ELIGIBLE"
                                ? t.verdictNotEligible
                                : t.verdictNeedsInfo}
                            </span>
                          )}
                        </div>

                        {hasPendingQuestions && currentQ && (
                          <div className="space-y-2 pt-2 border-t border-offwhite-border">
                            <p className="text-xs font-bold text-ink dark:text-white">
                              {currentQ.label}
                            </p>
                            <div className="flex flex-wrap gap-2">
                              {currentQ.options?.map((opt) => (
                                <button
                                  key={opt}
                                  onClick={() => handleAnswerStep(currentQ.profile_field || "", opt)}
                                  className="px-3 py-1.5 rounded-lg border border-offwhite-border bg-white dark:bg-offwhite-darkSurface text-xs font-medium hover:border-amber-warm"
                                >
                                  {opt}
                                </button>
                              ))}
                              {currentQ.input_type === "yes_no" && (
                                <>
                                  <button
                                    onClick={() => handleAnswerStep(currentQ.profile_field || "", true)}
                                    className="px-4 py-1.5 rounded-lg border border-offwhite-border bg-white dark:bg-offwhite-darkSurface text-xs font-bold text-teal-deep"
                                  >
                                    {t.yes}
                                  </button>
                                  <button
                                    onClick={() => handleAnswerStep(currentQ.profile_field || "", false)}
                                    className="px-4 py-1.5 rounded-lg border border-offwhite-border bg-white dark:bg-offwhite-darkSurface text-xs font-bold text-coral"
                                  >
                                    {t.no}
                                  </button>
                                </>
                              )}
                              <button
                                onClick={() => handleAnswerStep(currentQ.profile_field || "", null, true)}
                                className="px-3 py-1.5 rounded-lg border border-dashed border-offwhite-border text-xs text-ink-muted"
                              >
                                {t.dontKnowBtn}
                              </button>
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Tab 2: Documents */}
              {activeTab === "documents" && (
                <div className="p-6 sm:p-8 rounded-2xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-white dark:bg-[#162820] space-y-4">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-[#5C5C5C] dark:text-slate-400">
                    {t.documentsTitle}
                  </h3>
                  {scheme.documents.length === 0 ? (
                    <div className="p-4 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] space-y-2 text-xs">
                      <p className="text-[#5C5C5C] dark:text-slate-300">
                        {lang === "hi"
                          ? "अभी कोई दस्तावेज़ सूचीबद्ध नहीं हैं। आधिकारिक स्रोत देखें।"
                          : "No documents listed yet. Check the official source."}
                      </p>
                      {scheme.source_url && scheme.source_url.trim() && (
                        <div>
                          <a
                            href={scheme.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-xs font-semibold text-[#1B4332] dark:text-[#C9A84C] hover:underline inline-flex items-center gap-1"
                          >
                            <span>{t.viewOfficialSource}</span>
                            <ExternalLink className="w-3 h-3" />
                          </a>
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="space-y-4">
                      <div className="space-y-2.5">
                        {scheme.documents.map((doc) => (
                          <div
                            key={doc.id || doc.name}
                            className="p-3.5 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] flex items-start justify-between gap-3 text-xs"
                          >
                            <div className="space-y-1">
                              <div className="font-bold text-[#1A1A1A] dark:text-white flex items-center gap-2">
                                <CheckCircle2 className="w-4 h-4 text-[#1B4332] dark:text-[#C9A84C] shrink-0" />
                                <span>{doc.document_name || doc.name}</span>
                              </div>
                              {doc.where_to_obtain && (
                                <p className="text-[11px] text-[#5C5C5C] dark:text-slate-400">
                                  <span className="font-semibold text-[#1B4332] dark:text-[#C9A84C]">Where to obtain (carry note): </span>
                                  {doc.where_to_obtain}
                                </p>
                              )}
                            </div>
                            <span
                              className={`text-[10px] font-bold px-2 py-0.5 rounded-sm uppercase shrink-0 ${
                                doc.is_mandatory
                                  ? "bg-[#1B4332]/10 text-[#1B4332] dark:bg-[#1B4332]/40 dark:text-[#C9A84C]"
                                  : "bg-slate-100 dark:bg-slate-800 text-[#5C5C5C]"
                              }`}
                            >
                              {doc.is_mandatory ? t.mandatory : t.optional}
                            </span>
                          </div>
                        ))}
                      </div>

                      <p className="text-[11px] text-[#5C5C5C] dark:text-slate-400 italic pt-1">
                        {t.documentsOriginalsNotice}
                      </p>

                      <div className="pt-2 flex items-center gap-3 flex-wrap border-t border-[#E8E0D0] dark:border-[#2A3F35]">
                        {scheme.apply_url && scheme.apply_url.trim() && (
                          <div className="flex items-center gap-2">
                            <a
                              href={scheme.apply_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="py-3 px-5 rounded-xl bg-[#1B4332] text-white font-bold text-xs inline-flex items-center gap-1.5 hover:bg-[#122e22] transition-all"
                            >
                              <span>{t.officialApplicationPortal}</span>
                              <ExternalLink className="w-3.5 h-3.5 text-[#C9A84C]" />
                            </a>
                            {scheme.apply_url.trim().toLowerCase().endsWith(".pdf") && (
                              <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-200 dark:border-amber-800">
                                {t.opensPdfWarning}
                              </span>
                            )}
                          </div>
                        )}
                        {scheme.source_url && scheme.source_url.trim() && (
                          <a
                            href={scheme.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-xs font-semibold text-[#1B4332] dark:text-[#C9A84C] hover:underline inline-flex items-center gap-1"
                          >
                            <span>{t.viewOfficialSource}</span>
                            <ExternalLink className="w-3 h-3" />
                          </a>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Tab 3: Apply */}
              {activeTab === "apply" && (
                <div className="p-6 sm:p-8 rounded-2xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-white dark:bg-[#162820] space-y-4">
                  <div className="space-y-2.5 text-xs text-[#1A1A1A] dark:text-slate-300">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-[#5C5C5C] dark:text-slate-400">
                      {t.howToApply}
                    </h3>
                    <div className="p-3 rounded-lg border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] flex items-start gap-2.5">
                      <span className="w-5 h-5 rounded-full bg-[#1B4332] text-white flex items-center justify-center font-bold text-xs shrink-0">1</span>
                      <p>Review prerequisites and keep scanned documents ready.</p>
                    </div>
                    <div className="p-3 rounded-lg border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] flex items-start gap-2.5">
                      <span className="w-5 h-5 rounded-full bg-[#1B4332] text-white flex items-center justify-center font-bold text-xs shrink-0">2</span>
                      <p>Access the designated government portal via the button below.</p>
                    </div>
                    <div className="p-3 rounded-lg border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] flex items-start gap-2.5">
                      <span className="w-5 h-5 rounded-full bg-[#1B4332] text-white flex items-center justify-center font-bold text-xs shrink-0">3</span>
                      <p>Submit your application and keep the acknowledgment number saved.</p>
                    </div>
                  </div>

                  {scheme.apply_url && scheme.apply_url.trim() && (
                    <div className="pt-2 flex items-center gap-2 flex-wrap">
                      <a
                        href={scheme.apply_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="w-full py-3.5 px-5 rounded-xl bg-[#1B4332] text-white font-bold text-xs inline-flex items-center justify-center gap-2 hover:bg-[#122e22] transition-all shadow-xs"
                      >
                        <span>{lang === "hi" ? "आधिकारिक पोर्टल पर आवेदन करें" : "Apply on Official Portal"}</span>
                        <ExternalLink className="w-3.5 h-3.5 text-[#C9A84C]" />
                      </a>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </main>

        <Footer t={t} />
      </div>
    </div>
  );
}
