"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  ExternalLink,
  FileText,
  HelpCircle,
  Pencil,
  RefreshCw,
  RotateCcw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import {
  createSession,
  fetchMatches,
  fetchNextQuestion,
  MatchesData,
  NextQuestionData,
  SchemeSummary,
  submitAnswer,
  undoLastAnswer,
} from "@/lib/api";
import { Language, STRINGS } from "@/lib/strings";
import { NavigationRail } from "@/components/NavigationRail";
import { Footer } from "@/components/Footer";

type QuizPhase = "loading" | "question" | "results";

interface QuickOption {
  labelEn: string;
  labelHi: string;
  value: number;
}

const NUMERIC_QUICK_OPTIONS: Record<string, QuickOption[]> = {
  age: [
    { labelEn: "Under 18 years", labelHi: "18 वर्ष से कम", value: 16 },
    { labelEn: "18 – 25 years", labelHi: "18 – 25 वर्ष", value: 22 },
    { labelEn: "26 – 40 years", labelHi: "26 – 40 वर्ष", value: 32 },
    { labelEn: "41 – 59 years", labelHi: "41 – 59 वर्ष", value: 50 },
    { labelEn: "60 years or above", labelHi: "60 वर्ष या अधिक", value: 65 },
  ],
  annual_income: [
    { labelEn: "Up to ₹1,00,000", labelHi: "₹1,00,000 तक", value: 80000 },
    { labelEn: "₹1,00,001 – ₹2,50,000", labelHi: "₹1,00,001 – ₹2,50,000", value: 200000 },
    { labelEn: "₹2,50,001 – ₹5,00,000", labelHi: "₹2,50,001 – ₹5,00,000", value: 350000 },
    { labelEn: "Above ₹5,00,000", labelHi: "₹5,00,000 से अधिक", value: 600000 },
  ],
  land_holding_hectares: [
    { labelEn: "No agricultural land", labelHi: "कोई कृषि भूमि नहीं", value: 0 },
    { labelEn: "Up to 1 hectare", labelHi: "1 हेक्टेयर तक", value: 0.8 },
    { labelEn: "1 – 2 hectares", labelHi: "1 – 2 हेक्टेयर", value: 1.5 },
    { labelEn: "More than 2 hectares", labelHi: "2 हेक्टेयर से अधिक", value: 3.0 },
  ],
};

const CHOICE_LABELS: Record<string, { en: string; hi: string }> = {
  farmer: { en: "Farmer / Agricultural worker", hi: "किसान / कृषि श्रमिक" },
  student: { en: "Student", hi: "विद्यार्थी / छात्र" },
  salaried: { en: "Salaried employee", hi: "वेतनभोगी कर्मचारी" },
  self_employed: { en: "Self-employed / Business", hi: "स्वरोजगार / व्यवसाय" },
  unemployed: { en: "Unemployed / Seeking work", hi: "बेरोजगार / काम की तलाश" },
  other: { en: "Other", hi: "अन्य" },
  GEN: { en: "General / Unreserved", hi: "सामान्य / अनारक्षित" },
  OBC: { en: "OBC (Other Backward Class)", hi: "ओबीसी (अन्य पिछड़ा वर्ग)" },
  SC: { en: "SC (Scheduled Caste)", hi: "एससी (अनुसूचित जाति)" },
  ST: { en: "ST (Scheduled Tribe)", hi: "एसटी (अनुसूचित जनजाति)" },
};

function getChoiceLabel(opt: string, lang: Language): string {
  const entry = CHOICE_LABELS[opt];
  if (entry) return entry[lang];
  return opt.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function MatchPage() {
  const [lang, setLang] = useState<Language>("en");
  const [phase, setPhase] = useState<QuizPhase>("loading");
  const [sessionId, setSessionId] = useState<string | null>(null);

  const [currentQuestion, setCurrentQuestion] = useState<NextQuestionData | null>(null);
  const [questionNumber, setQuestionNumber] = useState<number>(1);
  const [totalQuestions, setTotalQuestions] = useState<number>(5);
  const [numberInputValue, setNumberInputValue] = useState<string>("");
  const [stateInputValue, setStateInputValue] = useState<string>("");

  const [matches, setMatches] = useState<MatchesData | null>(null);
  const [showNotEligible, setShowNotEligible] = useState<boolean>(false);
  const [busy, setBusy] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const t = STRINGS[lang];

  const loadMatchesForSession = useCallback(async (sid: string, activeLang: Language) => {
    setBusy(true);
    setError(null);
    try {
      const results = await fetchMatches(sid, activeLang);
      setMatches(results);
      setPhase("results");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : STRINGS[activeLang].errorTitle);
    } finally {
      setBusy(false);
    }
  }, []);

  const startFreshQuiz = useCallback(
    async (activeLang: Language) => {
      setBusy(true);
      setError(null);
      setMatches(null);
      setShowNotEligible(false);
      setNumberInputValue("");
      setStateInputValue("");
      try {
        const session = await createSession(activeLang);
        setSessionId(session.id);
        sessionStorage.setItem("yojana_session_id", session.id);
        sessionStorage.setItem("yojana_lang", activeLang);

        const q = await fetchNextQuestion(session.id, activeLang);
        if (q.done) {
          await loadMatchesForSession(session.id, activeLang);
        } else {
          setCurrentQuestion(q);
          setQuestionNumber(q.question_number || 1);
          setTotalQuestions(q.total_questions || 5);
          setPhase("question");
        }
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : STRINGS[activeLang].errorTitle);
        setPhase("question");
      } finally {
        setBusy(false);
      }
    },
    [loadMatchesForSession]
  );

  useEffect(() => {
    const savedLang = (sessionStorage.getItem("yojana_lang") as Language | null) || "en";
    setLang(savedLang);

    const savedSessionId = sessionStorage.getItem("yojana_session_id");
    if (!savedSessionId) {
      startFreshQuiz(savedLang);
      return;
    }

    setSessionId(savedSessionId);
    setBusy(true);
    fetchNextQuestion(savedSessionId, savedLang)
      .then((q) => {
        if (q.done) {
          return loadMatchesForSession(savedSessionId, savedLang);
        }
        setCurrentQuestion(q);
        setQuestionNumber(q.question_number || 1);
        setTotalQuestions(q.total_questions || 5);
        setPhase("question");
      })
      .catch(() => {
        sessionStorage.removeItem("yojana_session_id");
        return startFreshQuiz(savedLang);
      })
      .finally(() => setBusy(false));
  }, [loadMatchesForSession, startFreshQuiz]);

  const handleAnswer = async (value: unknown, isUnknown = false) => {
    if (!sessionId || !currentQuestion?.profile_field || busy) return;
    setBusy(true);
    setError(null);

    try {
      await submitAnswer(sessionId, currentQuestion.profile_field, value, isUnknown);
      const nextQ = await fetchNextQuestion(sessionId, lang);
      if (nextQ.done) {
        await loadMatchesForSession(sessionId, lang);
      } else {
        setCurrentQuestion(nextQ);
        setQuestionNumber(nextQ.question_number || questionNumber + 1);
        setTotalQuestions(nextQ.total_questions || 5);
        setNumberInputValue("");
        setStateInputValue("");
        setPhase("question");
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.errorTitle);
    } finally {
      setBusy(false);
    }
  };

  const handleBack = async () => {
    if (!sessionId || busy) return;
    setBusy(true);
    setError(null);
    try {
      await undoLastAnswer(sessionId);
      const prevQ = await fetchNextQuestion(sessionId, lang);
      if (prevQ.done) {
        await startFreshQuiz(lang);
      } else {
        setCurrentQuestion(prevQ);
        setQuestionNumber(prevQ.question_number || Math.max(1, questionNumber - 1));
        setTotalQuestions(prevQ.total_questions || 5);
        setNumberInputValue("");
        setStateInputValue("");
        setPhase("question");
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.errorTitle);
    } finally {
      setBusy(false);
    }
  };

  const handleLanguageToggle = async () => {
    const nextLang: Language = lang === "en" ? "hi" : "en";
    setLang(nextLang);
    sessionStorage.setItem("yojana_lang", nextLang);

    if (!sessionId) return;
    if (phase === "results") {
      await loadMatchesForSession(sessionId, nextLang);
    } else if (phase === "question") {
      setBusy(true);
      try {
        const refreshedQ = await fetchNextQuestion(sessionId, nextLang);
        if (!refreshedQ.done) {
          setCurrentQuestion(refreshedQ);
        }
      } catch {
        // Keep current view if refresh fails
      } finally {
        setBusy(false);
      }
    }
  };

  const renderSchemeCard = (scheme: SchemeSummary, variant: "exact" | "possible") => {
    const isExact = variant === "exact";
    const officialHref =
      (scheme.apply_url && scheme.apply_url.trim()) ||
      (scheme.source_url && scheme.source_url.trim()) ||
      null;
    const docs = scheme.documents || [];
    const matchedReasons = scheme.matched_reasons || [];
    const missingFields = scheme.missing_fields || [];

    return (
      <article
        key={scheme.id}
        className={`rounded-2xl p-6 transition-all duration-200 flex flex-col justify-between gap-4 ${
          isExact
            ? "bg-white dark:bg-[#162820] border-2 border-[#1B4332] dark:border-[#C9A84C] shadow-md"
            : "bg-white dark:bg-[#162820] border border-[#E07B39]/50 shadow-xs"
        }`}
      >
        <div className="space-y-3">
          {/* Top badges */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            {isExact ? (
              <span className="inline-flex items-center gap-1.5 text-[11px] font-black uppercase tracking-wider px-2.5 py-1 rounded-full bg-[#1B4332] text-white">
                <CheckCircle2 className="w-3.5 h-3.5 text-[#C9A84C]" />
                <span>{t.exactFitBadge}</span>
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 text-[11px] font-bold px-2.5 py-1 rounded-full bg-[#E07B39]/15 text-[#E07B39]">
                <HelpCircle className="w-3.5 h-3.5" />
                <span>
                  {t.weNeedPrefix}{" "}
                  {missingFields.length > 0 ? missingFields.join(", ") : t.possibleMatchTitle}
                </span>
              </span>
            )}

            {scheme.benefit_amount_verified && scheme.benefit_amount_yearly && (
              <span className="text-xs font-black px-2.5 py-1 rounded-lg bg-[#C9A84C]/20 text-[#1B4332] dark:text-[#C9A84C]">
                ₹{scheme.benefit_amount_yearly.toLocaleString("en-IN")} {t.perYear}
              </span>
            )}
          </div>

          {/* Name & benefit summary */}
          <div className="space-y-1">
            <h3 className="text-lg font-black font-heading text-[#1A1A1A] dark:text-white leading-snug">
              {scheme.name}
            </h3>
            <p className="text-sm text-[#5C5C5C] dark:text-slate-300 leading-relaxed">
              {scheme.benefit_summary}
            </p>
          </div>

          {/* Why you match */}
          {matchedReasons.length > 0 && (
            <div className="p-3 rounded-xl bg-[#FDFAF5] dark:bg-[#0F1F18] border border-[#E8E0D0] dark:border-[#2A3F35] text-xs space-y-1">
              <div className="font-bold text-[#1B4332] dark:text-[#C9A84C]">{t.whyYouMatch}</div>
              <p className="text-[#1A1A1A] dark:text-slate-200">{matchedReasons.join(" · ")}</p>
            </div>
          )}

          {/* Required documents */}
          <div className="space-y-1.5 text-xs">
            <div className="font-bold text-[#5C5C5C] dark:text-slate-400 flex items-center gap-1.5">
              <FileText className="w-3.5 h-3.5 text-[#E07B39]" />
              <span>{t.requiredDocsLabel}</span>
            </div>
            {docs.length > 0 ? (
              <div className="flex flex-wrap gap-1.5">
                {docs.map((doc, idx) => (
                  <span
                    key={doc.id ?? idx}
                    className="px-2.5 py-1 rounded-lg bg-[#FDFAF5] dark:bg-[#0F1F18] border border-[#E8E0D0] dark:border-[#2A3F35] text-[11px] font-medium text-[#1A1A1A] dark:text-slate-200"
                  >
                    {doc.document_name || doc.name}
                  </span>
                ))}
              </div>
            ) : (
              <p className="text-[11px] text-[#5C5C5C] dark:text-slate-400">{t.noDocsListed}</p>
            )}
          </div>
        </div>

        {/* Action buttons */}
        <div className="pt-3 border-t border-[#E8E0D0] dark:border-[#2A3F35] flex flex-wrap items-center gap-2.5">
          {officialHref && (
            <a
              href={officialHref}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#1B4332] text-white text-xs font-bold hover:bg-[#2D6A4F] transition-colors"
            >
              <span>{t.officialSiteBtn}</span>
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
          )}
          <Link
            href={`/schemes/${scheme.id}`}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] text-[#1B4332] dark:text-[#C9A84C] text-xs font-bold hover:border-[#C9A84C] transition-colors"
          >
            <span>{t.viewDetailsBtn}</span>
            <ChevronRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </article>
    );
  };

  const progressPct = Math.min(100, Math.max(20, (questionNumber / totalQuestions) * 100));
  const fieldName = currentQuestion?.profile_field || "";
  const numericPresets = NUMERIC_QUICK_OPTIONS[fieldName];

  const exactCount = matches?.eligible.length || 0;
  const possibleCount = matches?.needs_info.length || 0;
  const notEligibleCount = matches?.not_eligible.length || 0;

  return (
    <div className="min-h-screen flex flex-col bg-[#FDFAF5] dark:bg-[#0F1F18] text-[#1A1A1A] dark:text-[#F5F0E8] dot-grid transition-colors">
      <NavigationRail lang={lang} onLanguageToggle={handleLanguageToggle} t={t} />

      <main className="flex-1 max-w-4xl w-full mx-auto px-4 sm:px-6 py-8 sm:py-10 space-y-6">
        {/* Quiz Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-[#E8E0D0] dark:border-[#2A3F35]">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-1.5 text-[11px] font-black uppercase tracking-wider text-[#E07B39]">
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>{t.quizTitle}</span>
            </div>
            {phase === "question" && (
              <p className="text-xs sm:text-sm text-[#5C5C5C] dark:text-slate-400">
                {t.quizSubtitle}
              </p>
            )}
          </div>

          {phase !== "loading" && (
            <button
              type="button"
              onClick={() => startFreshQuiz(lang)}
              disabled={busy}
              className="inline-flex items-center gap-1.5 text-xs font-bold text-[#5C5C5C] dark:text-slate-300 hover:text-[#E07B39] transition-colors self-start sm:self-auto"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>{t.startOverBtn}</span>
            </button>
          )}
        </div>

        {/* Error banner (only for real network/server errors) */}
        {error && (
          <div className="p-4 rounded-xl border border-[#E07B39]/40 bg-[#FFF8F3] dark:bg-[#162820] text-xs flex items-center justify-between gap-3">
            <span className="text-[#1A1A1A] dark:text-slate-200">{error}</span>
            <button
              type="button"
              onClick={() => startFreshQuiz(lang)}
              className="font-bold text-[#1B4332] dark:text-[#C9A84C] underline shrink-0"
            >
              {t.errorRetry}
            </button>
          </div>
        )}

        {/* Loading state */}
        {phase === "loading" && (
          <div className="max-w-2xl mx-auto w-full bg-white dark:bg-[#162820] rounded-2xl p-8 border border-[#E8E0D0] dark:border-[#2A3F35] flex flex-col items-center justify-center gap-3 py-16">
            <RefreshCw className="w-6 h-6 animate-spin text-[#1B4332] dark:text-[#C9A84C]" />
            <p className="text-sm font-medium text-[#5C5C5C] dark:text-slate-400">{t.loading}</p>
          </div>
        )}

        {/* QUESTION STEP */}
        {phase === "question" && currentQuestion && (
          <div
            key={currentQuestion.profile_field || questionNumber}
            style={{ animation: "fadeIn 0.25s ease-out" }}
            className="max-w-2xl mx-auto w-full bg-white dark:bg-[#162820] rounded-2xl p-6 sm:p-8 shadow-md border border-[#E8E0D0] dark:border-[#2A3F35] space-y-6"
          >
            {/* Progress & Back button */}
            <div className="space-y-2.5">
              <div className="flex items-center justify-between text-xs">
                {questionNumber > 1 ? (
                  <button
                    type="button"
                    onClick={handleBack}
                    disabled={busy}
                    className="inline-flex items-center gap-1 font-bold text-[#1B4332] dark:text-[#C9A84C] hover:underline disabled:opacity-40"
                  >
                    <ArrowLeft className="w-3.5 h-3.5" />
                    <span>{t.backBtn}</span>
                  </button>
                ) : (
                  <span />
                )}

                <span className="font-bold text-[#E07B39]">
                  {t.questionOf
                    .replace("{current}", String(questionNumber))
                    .replace("{total}", String(totalQuestions))}
                </span>
              </div>

              <div className="w-full bg-[#E8E0D0] dark:bg-[#2A3F35] h-2 rounded-full overflow-hidden">
                <div
                  className="bg-[#E07B39] h-full transition-all duration-300 rounded-full"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>

            {/* Question Label */}
            <div className="space-y-2">
              <h1 className="text-xl sm:text-2xl font-black font-heading text-[#1B4332] dark:text-[#C9A84C] leading-snug">
                {currentQuestion.label?.replace(/^SAMPLE\s*-\s*/i, "")}
              </h1>
              {currentQuestion.help_text && (
                <p className="text-xs sm:text-sm text-[#5C5C5C] dark:text-slate-400 leading-relaxed">
                  {currentQuestion.help_text}
                </p>
              )}
            </div>

            {/* Tap-able Answer Controls */}
            <div className="space-y-3">
              {currentQuestion.input_type === "yes_no" && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => handleAnswer(true)}
                    className="py-4 px-6 rounded-xl border-2 border-[#1B4332] bg-[#1B4332] text-white hover:bg-[#2D6A4F] text-sm sm:text-base font-bold shadow-xs transition-all active:scale-[0.99] disabled:opacity-50"
                  >
                    {t.yes}
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => handleAnswer(false)}
                    className="py-4 px-6 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFAF5] dark:bg-[#0F1F18] text-[#1A1A1A] dark:text-slate-100 hover:border-[#E07B39] text-sm sm:text-base font-bold transition-all active:scale-[0.99] disabled:opacity-50"
                  >
                    {t.no}
                  </button>
                </div>
              )}

              {currentQuestion.input_type === "single_choice" && currentQuestion.options && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  {currentQuestion.options.map((opt) => (
                    <button
                      key={opt}
                      type="button"
                      disabled={busy}
                      onClick={() => handleAnswer(opt)}
                      className="w-full py-3.5 px-4 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFAF5] dark:bg-[#0F1F18] hover:border-[#E07B39] hover:bg-white dark:hover:bg-[#1B4332]/20 text-sm font-semibold text-left flex items-center justify-between gap-2 text-[#1A1A1A] dark:text-slate-100 transition-all active:scale-[0.99] disabled:opacity-50"
                    >
                      <span>{getChoiceLabel(opt, lang)}</span>
                      <ChevronRight className="w-4 h-4 text-[#5C5C5C] shrink-0" />
                    </button>
                  ))}
                </div>
              )}

              {currentQuestion.input_type === "number" && (
                <div className="space-y-4">
                  {numericPresets && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                      {numericPresets.map((preset) => (
                        <button
                          key={preset.value}
                          type="button"
                          disabled={busy}
                          onClick={() => handleAnswer(preset.value)}
                          className="w-full py-3.5 px-4 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFAF5] dark:bg-[#0F1F18] hover:border-[#E07B39] hover:bg-white dark:hover:bg-[#1B4332]/20 text-sm font-semibold text-left flex items-center justify-between gap-2 text-[#1A1A1A] dark:text-slate-100 transition-all active:scale-[0.99] disabled:opacity-50"
                        >
                          <span>{lang === "hi" ? preset.labelHi : preset.labelEn}</span>
                          <ChevronRight className="w-4 h-4 text-[#5C5C5C] shrink-0" />
                        </button>
                      ))}
                    </div>
                  )}

                  <div className="space-y-2 pt-1">
                    {numericPresets && (
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-[#5C5C5C] dark:text-slate-400">
                        {t.orEnterExact}
                      </p>
                    )}
                    <div className="flex gap-2">
                      <input
                        type="number"
                        min={0}
                        step="any"
                        value={numberInputValue}
                        onChange={(e) => setNumberInputValue(e.target.value)}
                        placeholder={fieldName === "age" ? "e.g. 24" : "e.g. 150000"}
                        className="flex-1 py-3 px-4 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFAF5] dark:bg-[#0F1F18] text-sm text-[#1A1A1A] dark:text-white focus:outline-hidden focus:border-[#E07B39]"
                      />
                      <button
                        type="button"
                        disabled={!numberInputValue.trim() || busy}
                        onClick={() => handleAnswer(Number(numberInputValue))}
                        className="px-5 py-3 rounded-xl bg-[#1B4332] text-white text-sm font-bold hover:bg-[#2D6A4F] disabled:opacity-40 transition-all shrink-0"
                      >
                        {t.continueBtn}
                      </button>
                    </div>
                  </div>
                </div>
              )}

              {currentQuestion.input_type === "state_picker" && (
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={stateInputValue}
                    onChange={(e) => setStateInputValue(e.target.value)}
                    placeholder="e.g. Uttar Pradesh"
                    className="flex-1 py-3 px-4 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFAF5] dark:bg-[#0F1F18] text-sm text-[#1A1A1A] dark:text-white focus:outline-hidden focus:border-[#E07B39]"
                  />
                  <button
                    type="button"
                    disabled={!stateInputValue.trim() || busy}
                    onClick={() => handleAnswer(stateInputValue.trim())}
                    className="px-5 py-3 rounded-xl bg-[#1B4332] text-white text-sm font-bold hover:bg-[#2D6A4F] disabled:opacity-40 transition-all shrink-0"
                  >
                    {t.continueBtn}
                  </button>
                </div>
              )}

              {/* Skip / I don't know on every question */}
              <button
                type="button"
                disabled={busy}
                onClick={() => handleAnswer(null, true)}
                className="w-full py-3 px-4 rounded-xl border border-dashed border-[#E8E0D0] dark:border-[#2A3F35] text-xs sm:text-sm font-medium text-[#5C5C5C] dark:text-slate-400 hover:border-[#C9A84C] hover:text-[#1A1A1A] dark:hover:text-white flex items-center justify-center gap-2 transition-all disabled:opacity-50"
              >
                <HelpCircle className="w-4 h-4" />
                <span>{t.skipDontKnow}</span>
              </button>
            </div>
          </div>
        )}

        {/* RESULTS STEP ("Best fit for you") */}
        {phase === "results" && matches && (
          <div style={{ animation: "fadeIn 0.25s ease-out" }} className="space-y-8">
            {/* Summary Banner */}
            <div className="rounded-2xl p-6 sm:p-8 bg-[#1B4332] text-white shadow-md flex flex-col md:flex-row md:items-center justify-between gap-5">
              <div className="space-y-2">
                <span className="inline-flex items-center gap-1.5 text-[11px] font-black uppercase tracking-widest px-2.5 py-1 rounded-md bg-[#E07B39] text-white">
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>{t.bestFitTitle}</span>
                </span>
                <h1 className="text-2xl sm:text-3xl font-black font-heading text-white">
                  {t.bestFitTitle}
                </h1>
                <p className="text-xs sm:text-sm text-white/80 max-w-xl">
                  {t.bestFitSubtitle}
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2.5 shrink-0">
                <button
                  type="button"
                  disabled={busy}
                  onClick={handleBack}
                  className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 border border-white/20 text-xs font-bold text-white transition-colors"
                >
                  <Pencil className="w-3.5 h-3.5" />
                  <span>{t.editAnswersBtn}</span>
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => startFreshQuiz(lang)}
                  className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-white text-[#1B4332] hover:bg-[#FDFAF5] text-xs font-bold transition-colors"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  <span>{t.startOverBtn}</span>
                </button>
              </div>
            </div>

            {/* Zero matches friendly empty state */}
            {exactCount === 0 && possibleCount === 0 && (
              <div className="p-8 sm:p-10 rounded-2xl bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] text-center space-y-4">
                <HelpCircle className="w-9 h-9 mx-auto text-[#C9A84C]" />
                <div className="space-y-1">
                  <h2 className="text-lg font-black font-heading text-[#1A1A1A] dark:text-white">
                    {t.emptyMatchesTitle}
                  </h2>
                  <p className="text-sm text-[#5C5C5C] dark:text-slate-400">
                    {t.emptyMatchesSubtitle}
                  </p>
                </div>
                <div className="flex flex-wrap justify-center gap-3 pt-2">
                  <Link
                    href="/schemes"
                    className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-[#1B4332] text-white text-xs font-bold hover:bg-[#2D6A4F] transition-colors"
                  >
                    <span>{t.browseAllSchemesBtn}</span>
                    <ChevronRight className="w-4 h-4" />
                  </Link>
                  <button
                    type="button"
                    onClick={handleBack}
                    className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] text-xs font-bold text-[#1B4332] dark:text-[#C9A84C] hover:border-[#C9A84C]"
                  >
                    <Pencil className="w-3.5 h-3.5" />
                    <span>{t.editAnswersBtn}</span>
                  </button>
                </div>
              </div>
            )}

            {/* Exact fit (ELIGIBLE) */}
            {exactCount > 0 && (
              <section className="space-y-4">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-[#1B4332] dark:bg-[#C9A84C]" />
                  <h2 className="text-base sm:text-lg font-black font-heading text-[#1A1A1A] dark:text-white">
                    {t.exactFitTitle} ({exactCount})
                  </h2>
                </div>
                <div className="grid grid-cols-1 gap-4">
                  {matches.eligible.map((s) => renderSchemeCard(s, "exact"))}
                </div>
              </section>
            )}

            {/* Possible match (NEEDS_INFO) */}
            {possibleCount > 0 && (
              <section className="space-y-4">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-[#E07B39]" />
                  <h2 className="text-base sm:text-lg font-black font-heading text-[#1A1A1A] dark:text-white">
                    {t.possibleMatchTitle} ({possibleCount})
                  </h2>
                </div>
                <div className="grid grid-cols-1 gap-4">
                  {matches.needs_info.map((s) => renderSchemeCard(s, "possible"))}
                </div>
              </section>
            )}

            {/* Collapsed "Why not others?" (NOT_ELIGIBLE) */}
            {notEligibleCount > 0 && (
              <section className="pt-2">
                <button
                  type="button"
                  onClick={() => setShowNotEligible((prev) => !prev)}
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] text-xs font-bold text-[#5C5C5C] dark:text-slate-300 hover:border-[#C9A84C] transition-colors"
                >
                  <span>
                    {t.whyNotOthers} ({notEligibleCount})
                  </span>
                  <ChevronDown
                    className={`w-4 h-4 transition-transform ${showNotEligible ? "rotate-180" : ""}`}
                  />
                </button>

                {showNotEligible && (
                  <div className="grid grid-cols-1 gap-3 pt-3">
                    {matches.not_eligible.map((s) => (
                      <div
                        key={s.id}
                        className="p-4 rounded-xl bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] space-y-1.5"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <h3 className="text-sm font-bold font-heading text-[#1A1A1A] dark:text-white">
                            {s.name}
                          </h3>
                          <Link
                            href={`/schemes/${s.id}`}
                            className="text-xs font-bold text-[#1B4332] dark:text-[#C9A84C] hover:underline shrink-0"
                          >
                            {t.viewDetailsBtn}
                          </Link>
                        </div>
                        <p className="text-xs text-[#E07B39] font-medium">
                          {t.failedConditionLabel}{" "}
                          {(s.failed_reasons && s.failed_reasons.length > 0
                            ? s.failed_reasons
                            : [s.benefit_summary]
                          ).join("; ")}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            )}

            {/* Disclaimer */}
            <p className="text-xs text-[#5C5C5C] dark:text-slate-400 text-center pt-2 border-t border-[#E8E0D0] dark:border-[#2A3F35]">
              {t.quizDisclaimer}
            </p>
          </div>
        )}
      </main>

      <Footer t={t} />
    </div>
  );
}
