"use client";

import React, { useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  ChevronDown,
  ChevronRight,
  Download,
  ExternalLink,
  FileText,
  GraduationCap,
  HeartPulse,
  HelpCircle,
  RefreshCw,
  Tractor,
} from "lucide-react";
import {
  ChecklistItem,
  createSession,
  fetchChecklist,
  fetchMatches,
  fetchNeeds,
  fetchNextQuestion,
  fetchSchemeDetail,
  fetchSessionInsights,
  getExportPdfUrl,
  MatchesData,
  NeedItem,
  NextQuestionData,
  SchemeDetailData,
  SessionInsightsData,
  submitAnswer,
  undoLastAnswer,
  updateSessionNeeds,
} from "@/lib/api";
import { Language, STRINGS } from "@/lib/strings";
import { NavigationRail } from "@/components/NavigationRail";
import { Footer } from "@/components/Footer";

type Step = "language" | "needs" | "question" | "results" | "detail";

export default function MatchPage() {
  const [lang, setLang] = useState<Language>("en");
  const [step, setStep] = useState<Step>("language");
  const [sessionId, setSessionId] = useState<string | null>(null);

  // Data states
  const [needs, setNeeds] = useState<NeedItem[]>([]);
  const [selectedNeeds, setSelectedNeeds] = useState<number[]>([]);
  const [currentQuestion, setCurrentQuestion] = useState<NextQuestionData | null>(null);
  const [questionCount, setQuestionCount] = useState<number>(1);
  const [numberInputValue, setNumberInputValue] = useState<string>("");
  const [stateInputValue, setStateInputValue] = useState<string>("");
  const [matches, setMatches] = useState<MatchesData | null>(null);
  const [insights, setInsights] = useState<SessionInsightsData | null>(null);
  const [selectedSchemeDetail, setSelectedSchemeDetail] = useState<SchemeDetailData | null>(null);
  const [showIneligible, setShowIneligible] = useState<boolean>(false);
  const [checklist, setChecklist] = useState<ChecklistItem[]>([]);

  // UI state
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const t = STRINGS[lang];

  useEffect(() => {
    const savedSessionId = sessionStorage.getItem("yojana_session_id");
    const savedLang = sessionStorage.getItem("yojana_lang") as Language | null;

    if (savedLang) {
      setLang(savedLang);
    }

    if (savedSessionId) {
      setSessionId(savedSessionId);
      const effectiveLang = savedLang || "en";
      setLoading(true);
      fetchNextQuestion(savedSessionId, effectiveLang)
        .then((q) => {
          if (q.done) {
            loadResults(savedSessionId, effectiveLang);
          } else {
            setCurrentQuestion(q);
            setStep("question");
          }
        })
        .catch(() => {
          sessionStorage.removeItem("yojana_session_id");
          setSessionId(null);
          setStep("language");
        })
        .finally(() => setLoading(false));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const saveSession = (id: string, language: Language) => {
    setSessionId(id);
    sessionStorage.setItem("yojana_session_id", id);
    sessionStorage.setItem("yojana_lang", language);
  };

  const clearSession = () => {
    sessionStorage.removeItem("yojana_session_id");
    setSessionId(null);
    setSelectedNeeds([]);
    setCurrentQuestion(null);
    setMatches(null);
    setSelectedSchemeDetail(null);
    setChecklist([]);
    setStep("language");
  };

  const handleSelectLanguage = async (selectedLang: Language) => {
    setLang(selectedLang);
    setLoading(true);
    setError(null);

    try {
      const session = await createSession(selectedLang);
      saveSession(session.id, selectedLang);

      const needsData = await fetchNeeds(selectedLang);
      setNeeds(needsData);
      setStep("needs");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.errorTitle);
    } finally {
      setLoading(false);
    }
  };

  const toggleNeed = (id: number) => {
    setSelectedNeeds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const handleContinueNeeds = async () => {
    if (!sessionId || selectedNeeds.length === 0) return;
    setLoading(true);
    setError(null);

    try {
      await updateSessionNeeds(sessionId, selectedNeeds);
      const q = await fetchNextQuestion(sessionId, lang);
      if (q.done) {
        await loadResults(sessionId);
      } else {
        setCurrentQuestion(q);
        setStep("question");
        setQuestionCount(1);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.errorTitle);
    } finally {
      setLoading(false);
    }
  };

  const handleAnswer = async (value: unknown, isUnknown: boolean = false) => {
    if (!sessionId || !currentQuestion?.profile_field) return;
    setLoading(true);
    setError(null);

    try {
      await submitAnswer(sessionId, currentQuestion.profile_field, value, isUnknown);
      const nextQ = await fetchNextQuestion(sessionId, lang);
      if (nextQ.done) {
        await loadResults(sessionId);
      } else {
        setCurrentQuestion(nextQ);
        setQuestionCount((prev) => prev + 1);
        setNumberInputValue("");
        setStateInputValue("");
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.errorTitle);
    } finally {
      setLoading(false);
    }
  };

  const handleUndo = async () => {
    if (!sessionId) return;
    setLoading(true);
    setError(null);

    try {
      await undoLastAnswer(sessionId);
      const prevQ = await fetchNextQuestion(sessionId, lang);
      if (!prevQ.done) {
        setCurrentQuestion(prevQ);
        setQuestionCount((prev) => Math.max(1, prev - 1));
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.errorTitle);
    } finally {
      setLoading(false);
    }
  };

  const loadResults = async (sid: string, currentLang: Language = lang) => {
    setLoading(true);
    setError(null);
    try {
      const results = await fetchMatches(sid, currentLang);
      setMatches(results);
      try {
        const ins = await fetchSessionInsights(sid, currentLang);
        setInsights(ins);
      } catch (e) {
        console.error("Failed to load insights", e);
      }
      try {
        const cl = await fetchChecklist(sid, currentLang);
        setChecklist(cl.documents);
      } catch (e) {
        console.error("Failed to load checklist", e);
      }
      setStep("results");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.errorTitle);
    } finally {
      setLoading(false);
    }
  };

  const handleViewDetail = async (schemeId: number) => {
    setLoading(true);
    setError(null);
    try {
      const detail = await fetchSchemeDetail(schemeId, lang);
      setSelectedSchemeDetail(detail);
      setStep("detail");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.errorTitle);
    } finally {
      setLoading(false);
    }
  };

  const handleLanguageToggle = () => {
    const next: Language = lang === "en" ? "hi" : "en";
    setLang(next);
    sessionStorage.setItem("yojana_lang", next);
    if (step === "results" && sessionId) {
      loadResults(sessionId, next);
    }
  };

  const renderNeedIcon = (icon: string) => {
    switch (icon) {
      case "heart-pulse":
        return <HeartPulse className="w-8 h-8 text-rose-600" />;
      case "graduation-cap":
        return <GraduationCap className="w-8 h-8 text-indigo-600" />;
      case "tractor":
        return <Tractor className="w-8 h-8 text-emerald-600" />;
      default:
        return <HelpCircle className="w-8 h-8 text-ink-muted" />;
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-offwhite dark:bg-offwhite-dark text-ink dark:text-slate-100 dot-grid transition-colors">
      <NavigationRail lang={lang} onLanguageToggle={handleLanguageToggle} t={t} />

      <div className="w-full flex-1 flex flex-col justify-between">
        <main className="max-w-4xl w-full mx-auto px-4 sm:px-6 py-8 space-y-6">
          {/* Header Bar */}
          <div className="flex items-center justify-between pb-3 border-b border-offwhite-border dark:border-offwhite-darkBorder">
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-teal-deep dark:bg-amber-warm" />
              <h1 className="text-sm font-black uppercase tracking-wider text-ink dark:text-white font-heading">
                {t.guidedFlow}
              </h1>
            </div>

            {step !== "language" && (
              <button
                onClick={clearSession}
                className="text-xs font-semibold text-ink-muted hover:text-coral transition-colors"
              >
                {t.restart}
              </button>
            )}
          </div>

          {/* Error notice */}
          {error && (
            <div className="p-3.5 rounded-card border border-coral/30 bg-coral-50 text-coral text-xs flex items-center justify-between">
              <span>{error}</span>
              <button
                onClick={() => setError(null)}
                className="text-xs font-bold underline"
              >
                Dismiss
              </button>
            </div>
          )}

          {/* SCREEN 1: LANGUAGE SELECTION */}
          {step === "language" && (
            <div className="space-y-6 py-6">
              <div className="text-center space-y-2">
                <h2 className="text-xl sm:text-2xl font-black text-ink dark:text-white font-heading">
                  {t.selectLanguage}
                </h2>
                <p className="text-xs text-ink-muted">
                  {t.selectLanguageSubtitle}
                </p>
              </div>

              <div className="grid grid-cols-2 gap-4 max-w-sm mx-auto">
                <button
                  onClick={() => handleSelectLanguage("en")}
                  className="p-6 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface hover:border-amber-warm yojana-card text-center space-y-1 transition-all"
                >
                  <div className="text-base font-black text-ink dark:text-white font-heading">
                    English
                  </div>
                  <div className="text-xs text-ink-muted">English</div>
                </button>

                <button
                  onClick={() => handleSelectLanguage("hi")}
                  className="p-6 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface hover:border-amber-warm yojana-card text-center space-y-1 transition-all"
                >
                  <div className="text-base font-black text-ink dark:text-white font-hindi">
                    हिन्दी
                  </div>
                  <div className="text-xs text-ink-muted">Hindi</div>
                </button>
              </div>
            </div>
          )}

          {/* SCREEN 2: NEEDS SELECTION */}
          {step === "needs" && (
            <div className="space-y-6">
              <div className="space-y-1">
                <h2 className="text-lg sm:text-xl font-black text-ink dark:text-white font-heading">
                  {t.selectNeedsTitle}
                </h2>
                <p className="text-xs text-ink-muted">
                  {t.selectNeedsSubtitle}
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                {needs.map((item) => {
                  const isSelected = selectedNeeds.includes(item.id);
                  return (
                    <button
                      key={item.id}
                      onClick={() => toggleNeed(item.id)}
                      className={`p-4 rounded-card border text-left yojana-card transition-all ${
                        isSelected
                          ? "border-teal-deep dark:border-amber-warm border-l-4 border-l-amber-warm bg-offwhite-surface dark:bg-offwhite-darkSurface"
                          : "border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface hover:border-amber-warm"
                      }`}
                    >
                      <div className="mb-2">{renderNeedIcon(item.icon)}</div>
                      <div className="text-xs font-bold text-ink dark:text-white">
                        {item.label}
                      </div>
                    </button>
                  );
                })}
              </div>

              <button
                disabled={selectedNeeds.length === 0 || loading}
                onClick={handleContinueNeeds}
                className="w-full py-3 px-4 rounded-xl bg-teal-deep text-white font-bold text-xs hover:bg-teal-800 disabled:opacity-40 transition-all flex items-center justify-center gap-2"
              >
                {loading ? (
                  <RefreshCw className="w-4 h-4 animate-spin" />
                ) : (
                  <>
                    <span>{t.continueBtn}</span>
                    <ChevronRight className="w-4 h-4" />
                  </>
                )}
              </button>
            </div>
          )}

          {/* SCREEN 3: QUESTIONS */}
          {step === "question" && currentQuestion && (
            <div className="max-w-2xl mx-auto w-full bg-white dark:bg-[#162820] rounded-2xl p-6 sm:p-8 shadow-md border border-[#E8E0D0] dark:border-[#2A3F35] space-y-6">
              {/* Saffron Progress Bar */}
              <div className="space-y-2">
                <div className="flex items-center justify-between text-xs font-semibold text-[#5C5C5C] dark:text-slate-400">
                  <button
                    onClick={handleUndo}
                    className="flex items-center gap-1 font-bold text-[#1B4332] dark:text-[#C9A84C] hover:underline transition-colors"
                  >
                    <ArrowLeft className="w-3.5 h-3.5" />
                    <span>{t.backBtn}</span>
                  </button>
                  <span className="font-bold text-[#E07B39]">
                    {lang === "hi"
                      ? `प्रश्न ${questionCount} / 5`
                      : `Question ${questionCount} of 5`}
                  </span>
                </div>
                <div className="w-full bg-[#E8E0D0] dark:bg-[#2A3F35] h-2 rounded-full overflow-hidden">
                  <div
                    className="bg-[#E07B39] h-full transition-all duration-300 rounded-full"
                    style={{ width: `${Math.min(100, Math.max(20, (questionCount / 5) * 100))}%` }}
                  />
                </div>
              </div>

              <div className="space-y-2 pt-2">
                <h2 className="text-xl sm:text-2xl font-black text-[#1B4332] dark:text-[#C9A84C] font-heading leading-snug">
                  {currentQuestion.label?.replace(/^SAMPLE\s*-\s*/i, "")}
                </h2>
                {currentQuestion.help_text && (
                  <p className="text-xs sm:text-sm text-[#5C5C5C] dark:text-slate-400 leading-relaxed">
                    {currentQuestion.help_text}
                  </p>
                )}
              </div>

              {/* Question Controls */}
              <div className="space-y-3 pt-2">
                {currentQuestion.input_type === "yes_no" && (
                  <div className="grid grid-cols-2 gap-3">
                    <button
                      onClick={() => handleAnswer(true)}
                      className="py-4 px-6 rounded-xl border-2 border-[#1B4332] bg-[#1B4332] text-white hover:bg-[#122e22] text-sm font-bold shadow-xs hover:shadow-md transition-all"
                    >
                      {t.yes}
                    </button>
                    <button
                      onClick={() => handleAnswer(false)}
                      className="py-4 px-6 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] text-[#1A1A1A] dark:text-slate-200 hover:border-red-500 hover:bg-white text-sm font-bold transition-all"
                    >
                      {t.no}
                    </button>
                  </div>
                )}

                {currentQuestion.input_type === "single_choice" && currentQuestion.options && (
                  <div className="space-y-2.5">
                    {currentQuestion.options.map((opt) => (
                      <button
                        key={opt}
                        onClick={() => handleAnswer(opt)}
                        className="w-full py-3.5 px-5 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] hover:bg-white dark:hover:bg-[#1B4332]/20 hover:border-[#E07B39] text-xs sm:text-sm font-semibold text-left flex items-center justify-between text-[#1A1A1A] dark:text-slate-200 transition-all hover:translate-x-1"
                      >
                        <span>{opt}</span>
                        <ChevronRight className="w-4 h-4 text-[#5C5C5C]" />
                      </button>
                    ))}
                  </div>
                )}

                {currentQuestion.input_type === "number" && (
                  <div className="space-y-3">
                    <input
                      type="number"
                      value={numberInputValue}
                      onChange={(e) => setNumberInputValue(e.target.value)}
                      placeholder="e.g. 25"
                      className="w-full py-3 px-4 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] text-sm text-[#1A1A1A] dark:text-white focus:outline-hidden focus:border-[#E07B39]"
                    />
                    <button
                      disabled={!numberInputValue.trim() || loading}
                      onClick={() => handleAnswer(Number(numberInputValue))}
                      className="w-full py-3 px-4 rounded-xl bg-[#1B4332] text-white text-sm font-bold hover:bg-[#122e22] disabled:opacity-40 transition-all"
                    >
                      {t.submitBtn}
                    </button>
                  </div>
                )}

                {currentQuestion.input_type === "state_picker" && (
                  <div className="space-y-3">
                    <input
                      type="text"
                      value={stateInputValue}
                      onChange={(e) => setStateInputValue(e.target.value)}
                      placeholder="State name..."
                      className="w-full py-3 px-4 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] text-sm text-[#1A1A1A] dark:text-white focus:outline-hidden focus:border-[#E07B39]"
                    />
                    <button
                      disabled={!stateInputValue.trim() || loading}
                      onClick={() => handleAnswer(stateInputValue.trim())}
                      className="w-full py-3 px-4 rounded-xl bg-[#1B4332] text-white text-sm font-bold hover:bg-[#122e22] disabled:opacity-40 transition-all"
                    >
                      {t.submitBtn}
                    </button>
                  </div>
                )}

                {/* "I don't know" button */}
                <div className="pt-2">
                  <button
                    onClick={() => handleAnswer(null, true)}
                    className="w-full py-3 px-4 rounded-xl border border-dashed border-[#E8E0D0] dark:border-[#2A3F35] text-xs sm:text-sm text-[#5C5C5C] dark:text-slate-400 hover:bg-[#FDFBF7] dark:hover:bg-[#0E1A14] flex items-center justify-center gap-2 transition-all"
                  >
                    <HelpCircle className="w-4 h-4" />
                    <span>{t.dontKnowBtn}</span>
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* SCREEN 4: RESULTS */}
          {step === "results" && matches && (
            <div className="space-y-6">
              {/* Results screen banner */}
              {(() => {
                const eligibleCount = matches.eligible.length;
                const totalAmount = insights?.missed_benefits?.total_yearly_amount || 0;
                const excludedCount = insights?.missed_benefits?.excluded_count || 0;
                const hasVerifiedAmount = totalAmount > 0;

                return (
                  <div className="p-5 rounded-2xl bg-teal-deep text-white space-y-2 shadow-sm">
                    <div className="flex items-start justify-between gap-3">
                      <div className="space-y-1">
                        <span className="text-[10px] font-black uppercase tracking-wider px-2 py-0.5 rounded-md bg-amber-warm text-ink">
                          {lang === "hi" ? "पात्रता परिणाम" : "Eligibility Verdict"}
                        </span>
                        <h3 className="text-base sm:text-xl font-black font-heading text-white">
                          {hasVerifiedAmount
                            ? t.qualifyBanner
                                .replace("{count}", String(eligibleCount))
                                .replace("{amount}", totalAmount.toLocaleString("en-IN"))
                            : t.qualifyBannerNoAmount.replace("{count}", String(eligibleCount))}
                        </h3>
                      </div>
                      <span className="text-2xl font-black font-heading text-amber-warm shrink-0">
                        {eligibleCount}
                      </span>
                    </div>
                    {hasVerifiedAmount && excludedCount > 0 && (
                      <p className="text-[11px] text-teal-100/80 pt-1 border-t border-teal-800">
                        {t.unverifiedFootnote.replace("{count}", String(excludedCount))}
                      </p>
                    )}
                  </div>
                );
              })()}

              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-offwhite-border dark:border-offwhite-darkBorder">
                <h2 className="text-base sm:text-lg font-black text-ink dark:text-white font-heading">
                  {t.resultsTitle}
                </h2>
                {sessionId && (
                  <a
                    href={getExportPdfUrl(sessionId, lang)}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-teal-deep text-white text-xs font-bold hover:bg-teal-800 transition-all self-start"
                  >
                    <Download className="w-3.5 h-3.5" />
                    <span>{t.downloadPdfBtn}</span>
                  </a>
                )}
              </div>

              {/* Qualifying Schemes */}
              <div className="space-y-3">
                <div className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-emerald-600" />
                  <h3 className="text-xs font-bold uppercase tracking-wider text-ink dark:text-white">
                    {t.eligibleTitle} ({matches.eligible.length})
                  </h3>
                </div>

                {matches.eligible.length === 0 ? (
                  <p className="text-xs text-ink-muted p-4 rounded-card border border-offwhite-border bg-offwhite-surface">
                    {t.noEligibleSchemes}
                  </p>
                ) : (
                  <div className="space-y-2.5">
                    {matches.eligible.map((s) => (
                      <div
                        key={s.id}
                        className="p-4 rounded-card border border-emerald-300 dark:border-emerald-800 bg-offwhite-surface dark:bg-offwhite-darkSurface space-y-2"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <div className="flex items-center gap-2 flex-wrap">
                            <h4 className="text-xs font-bold text-ink dark:text-white font-heading">
                              {s.name}
                            </h4>
                            {s.freshness && (
                              <span
                                className={`text-[9px] font-bold px-1.5 py-0.5 rounded-sm uppercase ${
                                  s.freshness === "fresh"
                                    ? "bg-teal-50 text-teal-deep border border-teal-deep/30 dark:bg-teal-900/40 dark:text-teal-300"
                                    : s.freshness === "ok"
                                    ? "bg-amber-50 text-amber-700 border border-amber-warm/30 dark:bg-amber-950/40 dark:text-amber-300"
                                    : "bg-offwhite text-ink-muted border border-offwhite-border"
                                }`}
                              >
                                {s.freshness === "fresh"
                                  ? t.freshnessFresh
                                  : s.freshness === "ok"
                                  ? t.freshnessOk
                                  : t.freshnessStale}
                              </span>
                            )}
                          </div>
                          <button
                            onClick={() => handleViewDetail(s.id)}
                            className="text-xs font-bold text-teal-deep dark:text-amber-warm hover:underline shrink-0"
                          >
                            {t.viewDetails} →
                          </button>
                        </div>
                        <p className="text-xs text-ink-muted">
                          <span className="font-semibold text-ink dark:text-slate-300">{t.benefitLabel}:</span>{" "}
                          {s.benefit_summary}
                        </p>
                        <div className="pt-2 flex flex-col gap-1.5 text-[11px] border-t border-offwhite-border/50">
                          {s.apply_url && s.apply_url.trim() && (
                            <div className="flex items-center gap-1.5 flex-wrap">
                              <a
                                href={s.apply_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="py-1 px-2.5 rounded-lg bg-teal-deep text-white font-bold text-[10px] inline-flex items-center gap-1 hover:bg-teal-800 transition-all"
                              >
                                <span>{t.applyNow}</span>
                                <ExternalLink className="w-2.5 h-2.5" />
                              </a>
                              {s.apply_url.trim().toLowerCase().endsWith(".pdf") && (
                                <span className="text-[9px] font-bold px-1.5 py-0.5 rounded-full bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-200 dark:border-amber-800">
                                  {t.opensPdfWarning}
                                </span>
                              )}
                            </div>
                          )}
                          <div className="flex items-center justify-between gap-2">
                            {s.source_url && s.source_url.trim() ? (
                              <a
                                href={s.source_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-teal-deep dark:text-amber-warm font-semibold flex items-center gap-1 hover:underline text-[10px]"
                              >
                                <span>{t.viewOfficialSource}</span>
                                <ExternalLink className="w-2.5 h-2.5" />
                              </a>
                            ) : <span />}
                            {process.env.NEXT_PUBLIC_ISSUES_URL && (
                            <a
                              href={`${process.env.NEXT_PUBLIC_ISSUES_URL}/new?title=${encodeURIComponent(
                                `[Data Correction] ${s.name}`
                              )}&body=${encodeURIComponent(
                                `Reporting incorrect information for scheme: ${s.name} (ID: ${s.id})\n\nDetails:\n`
                              )}`}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-ink-muted hover:text-coral underline flex items-center gap-1 text-[10px]"
                            >
                              <AlertCircle className="w-2.5 h-2.5" />
                              <span>{t.reportWrongInfo}</span>
                            </a>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                  </div>
                )}
              </div>

              {/* ALMOST ELIGIBLE SECTION */}
              {insights && insights.near_misses && insights.near_misses.length > 0 && (
                <div className="space-y-3 pt-2">
                  <div className="flex items-center gap-2">
                    <span className="w-2.5 h-2.5 rounded-full bg-amber-warm" />
                    <h3 className="text-xs font-bold uppercase tracking-wider text-ink dark:text-white font-heading">
                      {t.almostEligibleTitle} ({insights.near_misses.length})
                    </h3>
                  </div>
                  <p className="text-[11px] text-ink-muted -mt-1">
                    {t.almostEligibleSubtitle}
                  </p>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {insights.near_misses.map((nm, idx) => {
                      const ruleText =
                        typeof nm.rule_text === "object"
                          ? nm.rule_text[lang] || nm.rule_text.en
                          : nm.rule_text;
                      const gapText =
                        typeof nm.gap_text === "object"
                          ? nm.gap_text?.[lang] || nm.gap_text?.en
                          : nm.gap_text;
                      return (
                        <div
                          key={idx}
                          className="p-3.5 rounded-card border border-amber-warm/40 bg-amber-50/20 dark:bg-amber-950/20 space-y-2"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <h4 className="text-xs font-bold text-ink dark:text-white font-heading truncate">
                              {nm.scheme_name || `Scheme #${nm.scheme_id}`}
                            </h4>
                            {gapText && (
                              <span className="text-[10px] font-black px-2 py-0.5 rounded-md bg-amber-warm text-ink shrink-0">
                                {gapText}
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-ink-muted dark:text-slate-300">
                            {ruleText}
                          </p>
                          {nm.scheme_id && (
                            <button
                              onClick={() => handleViewDetail(nm.scheme_id!)}
                              className="text-[11px] font-bold text-teal-deep dark:text-amber-warm hover:underline"
                            >
                              {t.viewDetails} →
                            </button>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Needs Info Schemes */}
              {matches.needs_info.length > 0 && (
                <div className="space-y-3 pt-2">
                  <div className="flex items-center gap-2">
                    <span className="w-2.5 h-2.5 rounded-full bg-amber-warm" />
                    <h3 className="text-xs font-bold uppercase tracking-wider text-ink dark:text-white">
                      {t.needsInfoTitle} ({matches.needs_info.length})
                    </h3>
                  </div>

                  <div className="space-y-2.5">
                    {matches.needs_info.map((s) => (
                      <div
                        key={s.id}
                        className="p-4 rounded-card border border-amber-warm/40 bg-offwhite-surface dark:bg-offwhite-darkSurface space-y-2"
                      >
                        <div className="flex items-center justify-between">
                          <h4 className="text-xs font-bold text-ink dark:text-white font-heading">
                            {s.name}
                          </h4>
                          <button
                            onClick={() => handleViewDetail(s.id)}
                            className="text-xs font-bold text-teal-deep dark:text-amber-warm hover:underline"
                          >
                            {t.viewDetails} →
                          </button>
                        </div>
                        <p className="text-xs text-ink-muted">
                          {s.benefit_summary}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Checklist Section */}
              {checklist.length > 0 && (
                <div className="space-y-3 pt-2">
                  <div className="flex items-center gap-2">
                    <FileText className="w-3.5 h-3.5 text-amber-warm" />
                    <h3 className="text-xs font-bold uppercase tracking-wider text-ink dark:text-white">
                      {t.checklistTitle} ({checklist.length})
                    </h3>
                  </div>
                  <div className="space-y-2">
                    {checklist.map((doc, idx) => (
                      <div
                        key={idx}
                        className="p-3 rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/50 text-xs flex items-center justify-between"
                      >
                        <span className="font-bold text-ink dark:text-white">{doc.document_name}</span>
                        <span className="text-[10px] text-ink-muted">
                          {doc.is_mandatory ? t.mandatory : t.optional}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Ineligible Toggle */}
              {matches.not_eligible.length > 0 && (
                <div className="pt-2">
                  <button
                    onClick={() => setShowIneligible((prev) => !prev)}
                    className="text-xs font-bold text-ink-muted hover:text-ink flex items-center gap-1"
                  >
                    <span>{showIneligible ? t.hideNotEligible : t.showNotEligible}</span>
                    <ChevronDown className={`w-3.5 h-3.5 transition-transform ${showIneligible ? "rotate-180" : ""}`} />
                  </button>

                  {showIneligible && (
                    <div className="space-y-2 pt-3">
                      {matches.not_eligible.map((s) => (
                        <div
                          key={s.id}
                          className="p-3.5 rounded-card border border-coral/30 bg-coral-50/50 dark:bg-coral/10 text-xs space-y-1"
                        >
                          <h4 className="font-bold text-coral">{s.name}</h4>
                          <p className="text-ink-muted">{s.benefit_summary}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* SCREEN 5: SCHEME DETAIL */}
          {step === "detail" && selectedSchemeDetail && (
            <div className="space-y-6">
              <button
                onClick={() => setStep("results")}
                className="flex items-center gap-1.5 text-xs font-bold text-ink-muted hover:text-ink transition-colors"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                <span>Back to results</span>
              </button>

              <div className="p-5 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface space-y-4">
                <div className="space-y-1">
                  <h2 className="text-base sm:text-lg font-black text-ink dark:text-white font-heading">
                    {selectedSchemeDetail.name}
                  </h2>
                  <p className="text-xs text-ink-muted">
                    {selectedSchemeDetail.benefit_summary}
                  </p>
                </div>

                {selectedSchemeDetail.documents.length > 0 && (
                  <div className="space-y-2 pt-2 border-t border-offwhite-border dark:border-offwhite-darkBorder">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-ink-muted">
                      {t.documentsTitle}
                    </h3>
                    <div className="space-y-1.5">
                      {selectedSchemeDetail.documents.map((doc) => (
                        <div
                          key={doc.id}
                          className="p-2.5 rounded-lg border border-offwhite-border bg-offwhite/50 text-xs flex items-center justify-between"
                        >
                          <span>{doc.document_name}</span>
                          <span className="text-[10px] font-bold text-ink-muted">
                            {doc.is_mandatory ? t.mandatory : t.optional}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {selectedSchemeDetail.apply_url && selectedSchemeDetail.apply_url.trim() && (
                  <div className="pt-2 flex items-center gap-2 flex-wrap">
                    <a
                      href={selectedSchemeDetail.apply_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="w-full py-2.5 px-4 rounded-xl bg-teal-deep text-white text-xs font-bold flex items-center justify-center gap-2 hover:bg-teal-800 transition-all"
                    >
                      <span>{t.applyNow}</span>
                      <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                    {selectedSchemeDetail.apply_url.trim().toLowerCase().endsWith(".pdf") && (
                      <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-200 dark:border-amber-800">
                        {t.opensPdfWarning}
                      </span>
                    )}
                  </div>
                )}

                {selectedSchemeDetail.source_url && selectedSchemeDetail.source_url.trim() && (
                  <div className="pt-1">
                    <a
                      href={selectedSchemeDetail.source_url}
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
            </div>
          )}
        </main>

        <Footer t={t} />
      </div>
    </div>
  );
}
