"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Briefcase,
  CheckCircle2,
  ChevronDown,
  GraduationCap,
  HeartPulse,
  HelpCircle,
  Tractor,
  User,
  Users,
  Accessibility,
  Award,
  CreditCard,
  FileText,
  Home as HomeIcon,
  ExternalLink,
} from "lucide-react";
import {
  createSession,
  fetchMatches,
  fetchNeeds,
  fetchNextQuestion,
  fetchCatalogStats,
  fetchCatalogSchemes,
  MatchesData,
  NeedItem,
  NextQuestionData,
  SchemeCatalogItem,
  SchemeStatsResponse,
  submitAnswer,
  updateSessionNeeds,
} from "@/lib/api";
import { Language, STRINGS } from "@/lib/strings";
import { NavigationRail } from "@/components/NavigationRail";
import { Footer } from "@/components/Footer";
import { LatestNewsJobsStrips } from "@/components/LatestNewsJobsStrips";

interface Persona {
  id: string;
  titleEn: string;
  titleHi: string;
  descEn: string;
  descHi: string;
  icon: React.ElementType;
  needSlug: string;
}

const PERSONAS: Persona[] = [
  {
    id: "farmer",
    titleEn: "Farmer",
    titleHi: "किसान",
    descEn: "Input subsidies, crop cover & direct income",
    descHi: "खाद-बीज अनुदान, फसल बीमा व सम्मान निधि",
    icon: Tractor,
    needSlug: "farming",
  },
  {
    id: "student",
    titleEn: "Student",
    titleHi: "विद्यार्थी / छात्र",
    descEn: "Scholarships, fee waivers & education support",
    descHi: "छात्रवृत्ति, शुल्क छूट एवं अध्ययन सहायता",
    icon: GraduationCap,
    needSlug: "education",
  },
  {
    id: "woman",
    titleEn: "Woman",
    titleHi: "महिला",
    descEn: "Livelihood, maternity aid & welfare grants",
    descHi: "मातृत्व सहायता, स्वरोजगार व सुरक्षा योजनाएं",
    icon: Users,
    needSlug: "health",
  },
  {
    id: "senior",
    titleEn: "Senior Citizen",
    titleHi: "वरिष्ठ नागरिक",
    descEn: "Pension schemes, healthcare & concessions",
    descHi: "वृद्धावस्था पेंशन, स्वास्थ्य बीमा व रियायतें",
    icon: User,
    needSlug: "health",
  },
  {
    id: "worker",
    titleEn: "Worker",
    titleHi: "श्रमिक / कामगार",
    descEn: "Social security, e-Shram & wage assistance",
    descHi: "श्रमिक कार्ड, बीमा व असंगठित क्षेत्र सहायता",
    icon: Briefcase,
    needSlug: "farming",
  },
  {
    id: "disability",
    titleEn: "Person with Disability",
    titleHi: "दिव्यांगजन",
    descEn: "Assistive aids, monthly pension & allowances",
    descHi: "सहायक उपकरण, विशेष पेंशन व प्रमाण पत्र",
    icon: Accessibility,
    needSlug: "health",
  },
  {
    id: "family",
    titleEn: "Family in Need",
    titleHi: "ज़रूरतमंद परिवार",
    descEn: "Ration support, housing & subsidized health",
    descHi: "राशन, आवास योजना व आयुष्मान कार्ड",
    icon: HeartPulse,
    needSlug: "health",
  },
];

const PARTICLES = Array.from({ length: 20 }, (_, i) => ({
  id: i,
  left: `${(i * 17) % 94 + 3}%`,
  top: `${(i * 23) % 85 + 5}%`,
  size: (i % 3) * 2 + 3,
  delay: `${(i * 0.3) % 3}s`,
  duration: `${4 + (i % 4)}s`,
  opacity: 0.2 + (i % 4) * 0.15,
}));

export default function HomePage() {
  const [lang, setLang] = useState<Language>("en");
  const t = STRINGS[lang];

  // Stats and category data
  const [stats, setStats] = useState<SchemeStatsResponse | null>(null);
  const [needs, setNeeds] = useState<NeedItem[]>([]);
  const [schemes, setSchemes] = useState<SchemeCatalogItem[]>([]);
  const [selectedCategory, setSelectedCategory] = useState<string>("all");

  // Inline Quick-check state
  const [selectedPersona, setSelectedPersona] = useState<Persona | null>(null);
  const [quickSessionId, setQuickSessionId] = useState<string | null>(null);
  const [quickQuestion, setQuickQuestion] = useState<NextQuestionData | null>(null);
  const [questionIndex, setQuestionIndex] = useState<number>(0);
  const [quickLoading, setQuickLoading] = useState<boolean>(false);
  const [quickResults, setQuickResults] = useState<MatchesData | null>(null);

  useEffect(() => {
    const saved = sessionStorage.getItem("yojana_lang") as Language | null;
    if (saved) setLang(saved);

    Promise.all([
      fetchCatalogStats(),
      fetchNeeds(lang),
      fetchCatalogSchemes({ lang, page: 1, page_size: 6 }),
    ])
      .then(([statsData, needsData, schemesData]) => {
        setStats(statsData);
        setNeeds(needsData);
        setSchemes(schemesData.items.slice(0, 6));
      })
      .catch((err) => console.error("Initial load error:", err));
  }, [lang]);

  const handleLanguageToggle = () => {
    const next: Language = lang === "en" ? "hi" : "en";
    setLang(next);
    sessionStorage.setItem("yojana_lang", next);
  };

  const handleCategorySelect = (slug: string) => {
    setSelectedCategory(slug);
    fetchCatalogSchemes({
      lang,
      need: slug === "all" ? undefined : slug,
      page: 1,
      page_size: 6,
    })
      .then((data) => setSchemes(data.items.slice(0, 6)))
      .catch((err) => console.error("Category schemes error:", err));
  };

  // Start Quick Check when a persona tile is selected
  const handleSelectPersona = async (persona: Persona) => {
    setSelectedPersona(persona);
    setQuickLoading(true);
    setQuickResults(null);
    setQuestionIndex(0);

    try {
      const session = await createSession(lang);
      setQuickSessionId(session.id);
      sessionStorage.setItem("yojana_session_id", session.id);

      const matchedNeed = needs.find((n) => n.slug === persona.needSlug);
      const needIds = matchedNeed ? [matchedNeed.id] : needs.slice(0, 1).map((n) => n.id);
      await updateSessionNeeds(session.id, needIds);

      const q = await fetchNextQuestion(session.id, lang);
      if (q.done) {
        const matches = await fetchMatches(session.id, lang);
        setQuickResults(matches);
      } else {
        setQuickQuestion(q);
        setQuestionIndex(1);
      }
    } catch (err) {
      console.error("Quick check start failed:", err);
    } finally {
      setQuickLoading(false);
    }
  };

  // Handle answering inline quick-check questions
  const handleAnswerQuestion = async (value: unknown, isUnknown: boolean = false) => {
    if (!quickSessionId || !quickQuestion?.profile_field) return;
    setQuickLoading(true);

    try {
      await submitAnswer(quickSessionId, quickQuestion.profile_field, value, isUnknown);

      if (questionIndex >= 3) {
        const matches = await fetchMatches(quickSessionId, lang);
        setQuickResults(matches);
        setQuickQuestion(null);
      } else {
        const nextQ = await fetchNextQuestion(quickSessionId, lang);
        if (nextQ.done) {
          const matches = await fetchMatches(quickSessionId, lang);
          setQuickResults(matches);
          setQuickQuestion(null);
        } else {
          setQuickQuestion(nextQ);
          setQuestionIndex((prev) => prev + 1);
        }
      }
    } catch (err) {
      console.error("Answer submission failed:", err);
    } finally {
      setQuickLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#FDFBF7] dark:bg-[#0E1A14] text-[#1A1A1A] dark:text-[#F5F0E8] transition-colors">
      <NavigationRail lang={lang} onLanguageToggle={handleLanguageToggle} t={t} />

      {/* Main full-width container (no pl-60) */}
      <main className="w-full flex-1 flex flex-col">
        {/* ========================================================= */}
        {/* SECTION A: FULL-SCREEN HERO (100vh) */}
        {/* ========================================================= */}
        <section className="relative w-full min-h-[calc(100vh-4rem)] flex flex-col justify-between items-center px-4 sm:px-6 py-12 bg-gradient-to-b from-[#FDFBF7] via-[#FAF4EA] to-[#F5EFE6] dark:from-[#0E1A14] dark:via-[#12221A] dark:to-[#162820] overflow-hidden">
          {/* Subtle animated floating dots */}
          <div className="absolute inset-0 pointer-events-none overflow-hidden">
            {PARTICLES.map((p) => (
              <span
                key={p.id}
                className="absolute rounded-full bg-[#C9A84C]"
                style={{
                  left: p.left,
                  top: p.top,
                  width: `${p.size}px`,
                  height: `${p.size}px`,
                  opacity: p.opacity,
                  animation: `driftUp ${p.duration} ease-in-out infinite alternate ${p.delay}`,
                }}
              />
            ))}
          </div>

          <div className="my-auto max-w-4xl w-full text-center space-y-7 z-10">
            {/* Top Chip */}
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/80 dark:bg-[#1B4332]/60 border border-[#E8E0D0] dark:border-[#2A3F35] shadow-xs text-xs font-semibold text-[#1B4332] dark:text-[#C9A84C]">
              <span className="w-2 h-2 rounded-full bg-[#E07B39] animate-pulse" />
              <span>
                {lang === "hi"
                  ? "भारत सरकार एवं उत्तर प्रदेश राज्य योजनाएं · सत्यापित 2026"
                  : "Government of India & UP State Schemes · Verified 2026"}
              </span>
            </div>

            {/* H1 */}
            <h1 className="text-4xl sm:text-6xl font-black font-heading tracking-tight text-[#1A1A1A] dark:text-white leading-[1.15]">
              {lang === "hi" ? (
                <>
                  अपनी हर <span className="text-[#C9A84C]">हक की योजना</span> पाएं।
                </>
              ) : (
                <>
                  Find every scheme you <span className="text-[#C9A84C]">deserve</span>.
                </>
              )}
            </h1>

            {/* Subtitle */}
            <p className="text-base sm:text-lg text-[#5C5C5C] dark:text-slate-300 max-w-2xl mx-auto leading-relaxed">
              {lang === "hi"
                ? "18 सत्यापित योजनाएं · शून्य भटकाव · 100% आधिकारिक स्रोत — सरकारी योजनाओं का अधिकार, अब हर नागरिक के पास।"
                : "18 verified schemes · zero guesswork · 100% official sources. Complete eligibility checklists & verified direct links."}
            </p>

            {/* Two CTA Buttons */}
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-2">
              <Link
                href="/match"
                className="w-full sm:w-auto px-8 py-4 rounded-xl bg-[#E07B39] hover:bg-[#d06d2c] text-white font-bold text-base shadow-md hover:shadow-lg transition-all duration-200 transform hover:-translate-y-0.5"
              >
                {lang === "hi" ? "अपनी पात्रता जांचें →" : "Check Your Eligibility →"}
              </Link>
              <Link
                href="/schemes"
                className="w-full sm:w-auto px-7 py-4 rounded-xl bg-white/70 dark:bg-white/10 hover:bg-white dark:hover:bg-white/20 border border-[#E8E0D0] dark:border-[#2A3F35] text-[#1A1A1A] dark:text-white font-bold text-base transition-all duration-200"
              >
                {lang === "hi" ? "सभी योजनाएं देखें" : "Browse All Schemes"}
              </Link>
            </div>

            {/* Three Stat Pills */}
            <div className="pt-6 flex flex-wrap items-center justify-center gap-3 text-xs sm:text-sm font-semibold text-[#5C5C5C] dark:text-slate-300">
              <div className="px-4 py-2 rounded-full bg-white/90 dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] flex items-center gap-2 shadow-xs">
                <span className="w-2 h-2 rounded-full bg-[#1B4332] dark:bg-[#C9A84C]" />
                <span>
                  {stats?.total || 18} {lang === "hi" ? "योजनाएं सूचीबद्ध" : "Schemes Indexed"}
                </span>
              </div>
              <div className="px-4 py-2 rounded-full bg-white/90 dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] flex items-center gap-2 shadow-xs">
                <span className="w-2 h-2 rounded-full bg-[#E07B39]" />
                <span>{lang === "hi" ? "केंद्र + उत्तर प्रदेश राज्य" : "Central + UP State"}</span>
              </div>
              <div className="px-4 py-2 rounded-full bg-white/90 dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] flex items-center gap-2 shadow-xs">
                <span className="w-2 h-2 rounded-full bg-[#1B4332] dark:bg-[#C9A84C]" />
                <span>{lang === "hi" ? "100% आधिकारिक स्रोत" : "100% Official Sources"}</span>
              </div>
            </div>
          </div>

          {/* Bouncing Chevron down */}
          <div className="z-10 pb-4">
            <a
              href="#who-are-you"
              aria-label="Scroll down"
              className="inline-flex items-center justify-center p-2 rounded-full text-[#5C5C5C] dark:text-slate-300 hover:text-[#1B4332] dark:hover:text-[#C9A84C] animate-bounce transition-colors"
            >
              <ChevronDown className="w-6 h-6" />
            </a>
          </div>
        </section>

        {/* ========================================================= */}
        {/* SECTION B: WHO ARE YOU? (min-h-screen, py-20) */}
        {/* ========================================================= */}
        <section
          id="who-are-you"
          className="w-full min-h-screen py-20 px-4 sm:px-6 max-w-7xl mx-auto flex flex-col justify-center space-y-10"
        >
          <div className="max-w-2xl space-y-3">
            <span className="text-xs font-bold uppercase tracking-wider text-[#E07B39]">
              {lang === "hi" ? "त्वरित पहचान" : "Instant Profile Match"}
            </span>
            <h2 className="text-3xl sm:text-4xl font-black font-heading text-[#1A1A1A] dark:text-white">
              {lang === "hi" ? "अपनी स्थिति से शुरुआत करें" : "Start with who you are"}
            </h2>
            <p className="text-sm sm:text-base text-[#5C5C5C] dark:text-slate-400">
              {lang === "hi"
                ? "अपनी श्रेणी चुनें और केवल 3 सवालों में अपने हक की सरकारी योजनाओं की प्रारंभिक सूची पाएं।"
                : "Select the profile that best fits you to run an interactive 3-question evaluation."}
            </p>
          </div>

          {/* 7 Persona Cards Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
            {PERSONAS.map((persona) => {
              const Icon = persona.icon;
              const isSelected = selectedPersona?.id === persona.id;
              return (
                <button
                  key={persona.id}
                  onClick={() => handleSelectPersona(persona)}
                  className={`text-left p-5 rounded-xl border bg-white dark:bg-[#162820] transition-all duration-200 flex flex-col justify-between group hover:-translate-y-1 hover:shadow-md ${
                    isSelected
                      ? "border-[#1B4332] dark:border-[#C9A84C] border-l-4 border-l-[#E07B39] shadow-md ring-2 ring-[#E07B39]/20"
                      : "border-[#E8E0D0] dark:border-[#2A3F35] hover:border-[#C9A84C]"
                  }`}
                >
                  <div>
                    <div className="w-12 h-12 rounded-xl bg-[#F5EFE6] dark:bg-[#1B4332]/40 text-[#1B4332] dark:text-[#C9A84C] flex items-center justify-center mb-4 group-hover:scale-105 transition-transform">
                      <Icon className="w-6 h-6" />
                    </div>
                    <h3 className="text-base font-bold text-[#1A1A1A] dark:text-white font-heading">
                      {lang === "hi" ? persona.titleHi : persona.titleEn}
                    </h3>
                    <p className="text-xs text-[#5C5C5C] dark:text-slate-400 mt-2 leading-relaxed">
                      {lang === "hi" ? persona.descHi : persona.descEn}
                    </p>
                  </div>
                  <div className="mt-4 pt-3 border-t border-[#E8E0D0] dark:border-[#2A3F35] flex items-center justify-between text-xs font-bold text-[#1B4332] dark:text-[#C9A84C]">
                    <span>{lang === "hi" ? "जांच शुरू करें" : "Start check"}</span>
                    <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
                  </div>
                </button>
              );
            })}
          </div>

          {/* INLINE QUESTION BOX (Sliding down below grid) */}
          {selectedPersona && (
            <div className="p-6 sm:p-8 rounded-2xl border-2 border-[#1B4332] dark:border-[#C9A84C] bg-white dark:bg-[#162820] shadow-xl space-y-6 transition-all duration-300">
              <div className="flex items-center justify-between pb-4 border-b border-[#E8E0D0] dark:border-[#2A3F35]">
                <div className="flex items-center gap-3">
                  <span className="w-3 h-3 rounded-full bg-[#E07B39] animate-pulse" />
                  <span className="text-sm font-bold text-[#1A1A1A] dark:text-white font-heading">
                    {lang === "hi"
                      ? `${selectedPersona.titleHi} — प्रश्न ${questionIndex || 1} / 3`
                      : `${selectedPersona.titleEn} — Question ${questionIndex || 1} of 3`}
                  </span>
                </div>
                <button
                  onClick={() => {
                    setSelectedPersona(null);
                    setQuickQuestion(null);
                    setQuickResults(null);
                  }}
                  className="text-xs text-[#5C5C5C] dark:text-slate-400 hover:text-red-600 transition-colors"
                >
                  {lang === "hi" ? "बंद करें [✕]" : "Close [✕]"}
                </button>
              </div>

              {quickLoading && (
                <div className="py-10 text-center text-sm text-[#5C5C5C] dark:text-slate-400 font-medium animate-pulse">
                  {t.loading}
                </div>
              )}

              {!quickLoading && quickQuestion && !quickResults && (
                <div className="space-y-5 max-w-2xl">
                  <h4 className="text-lg sm:text-xl font-bold text-[#1B4332] dark:text-white">
                    {quickQuestion.label?.replace(/^SAMPLE\s*-\s*/i, "")}
                  </h4>
                  {quickQuestion.help_text && (
                    <p className="text-xs sm:text-sm text-[#5C5C5C] dark:text-slate-400">
                      {quickQuestion.help_text}
                    </p>
                  )}

                  <div className="flex flex-wrap gap-2.5 pt-2">
                    {quickQuestion.options?.map((opt) => (
                      <button
                        key={opt}
                        onClick={() => handleAnswerQuestion(opt)}
                        className="px-5 py-2.5 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] hover:border-[#E07B39] hover:bg-white text-xs sm:text-sm font-semibold text-[#1A1A1A] dark:text-slate-200 transition-all"
                      >
                        {opt}
                      </button>
                    ))}

                    {quickQuestion.input_type === "yes_no" && (
                      <>
                        <button
                          onClick={() => handleAnswerQuestion(true)}
                          className="px-6 py-2.5 rounded-xl border border-[#1B4332] bg-[#1B4332] hover:bg-[#122e22] text-xs sm:text-sm font-bold text-white transition-all"
                        >
                          {t.yes}
                        </button>
                        <button
                          onClick={() => handleAnswerQuestion(false)}
                          className="px-6 py-2.5 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] hover:border-red-500 text-xs sm:text-sm font-bold text-[#1A1A1A] dark:text-slate-200 transition-all"
                        >
                          {t.no}
                        </button>
                      </>
                    )}

                    <button
                      onClick={() => handleAnswerQuestion(null, true)}
                      className="px-5 py-2.5 rounded-xl border border-dashed border-[#E8E0D0] dark:border-[#2A3F35] bg-transparent hover:bg-[#FDFBF7] dark:hover:bg-[#0E1A14] text-xs sm:text-sm text-[#5C5C5C] dark:text-slate-400 font-medium transition-all flex items-center gap-1.5"
                    >
                      <HelpCircle className="w-4 h-4" />
                      <span>{t.dontKnowBtn}</span>
                    </button>
                  </div>
                </div>
              )}

              {/* RESULT STRIP */}
              {!quickLoading && quickResults && (
                <div className="space-y-5">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5">
                      <CheckCircle2 className="w-5 h-5 text-[#1B4332] dark:text-[#C9A84C]" />
                      <h4 className="text-base font-bold text-[#1B4332] dark:text-[#C9A84C]">
                        {lang === "hi"
                          ? `${[...quickResults.eligible, ...quickResults.needs_info].length} योजनाएं आपकी प्रोफ़ाइल से मेल खाती हैं`
                          : `${[...quickResults.eligible, ...quickResults.needs_info].length} schemes match your profile`}
                      </h4>
                    </div>
                    <Link
                      href="/match"
                      className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-[#E07B39] text-white text-xs sm:text-sm font-bold hover:bg-[#d06d2c] transition-all"
                    >
                      <span>{lang === "hi" ? "पूर्ण पात्रता परिणाम देखें →" : "See Full Match Results →"}</span>
                    </Link>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                    {[...quickResults.eligible, ...quickResults.needs_info].slice(0, 4).map((item) => (
                      <Link
                        key={item.id}
                        href={`/schemes/${item.id}`}
                        className="p-4 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] hover:border-[#C9A84C] flex items-start justify-between gap-3 group transition-all"
                      >
                        <div className="space-y-1.5">
                          <h5 className="text-sm font-bold text-[#1A1A1A] dark:text-white group-hover:text-[#1B4332] dark:group-hover:text-[#C9A84C] transition-colors">
                            {item.name}
                          </h5>
                          <p className="text-xs text-[#5C5C5C] dark:text-slate-400 line-clamp-1">
                            {item.benefit_summary}
                          </p>
                        </div>
                        <ArrowRight className="w-4 h-4 text-[#5C5C5C] group-hover:text-[#C9A84C] shrink-0 mt-1" />
                      </Link>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </section>

        {/* ========================================================= */}
        {/* SECTION C: BROWSE BY CATEGORY */}
        {/* ========================================================= */}
        <section className="w-full py-20 px-4 sm:px-6 bg-[#F5EFE6]/50 dark:bg-[#12221A]/50 border-y border-[#E8E0D0] dark:border-[#2A3F35]">
          <div className="max-w-7xl mx-auto space-y-8">
            <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
              <div className="space-y-2">
                <span className="text-xs font-bold uppercase tracking-wider text-[#E07B39]">
                  {lang === "hi" ? "योजना निर्देशिका" : "Scheme Directory"}
                </span>
                <h2 className="text-3xl sm:text-4xl font-black font-heading text-[#1A1A1A] dark:text-white">
                  {lang === "hi" ? "श्रेणी अनुसार देखें" : "Browse by Category"}
                </h2>
              </div>
              <Link
                href="/schemes"
                className="text-sm font-bold text-[#1B4332] dark:text-[#C9A84C] hover:underline flex items-center gap-1"
              >
                <span>{lang === "hi" ? "सभी 18 योजनाएं देखें →" : "View all 18 schemes →"}</span>
              </Link>
            </div>

            {/* Horizontal Pill List */}
            <div className="flex flex-wrap gap-2.5">
              <button
                onClick={() => handleCategorySelect("all")}
                className={`px-4 py-2 rounded-xl text-xs font-bold transition-all ${
                  selectedCategory === "all"
                    ? "bg-[#1B4332] text-white shadow-xs"
                    : "bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] text-[#1A1A1A] dark:text-slate-200 hover:border-[#C9A84C]"
                }`}
              >
                {t.allNeeds}
              </button>
              {needs.map((need) => {
                const cleanLabel = need.label.replace(/^SAMPLE\s*-\s*/i, "");
                const isCatSelected = selectedCategory === need.slug;
                return (
                  <button
                    key={need.id}
                    onClick={() => handleCategorySelect(need.slug)}
                    className={`px-4 py-2 rounded-xl text-xs font-bold transition-all ${
                      isCatSelected
                        ? "bg-[#1B4332] text-white shadow-xs"
                        : "bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] text-[#5C5C5C] dark:text-slate-300 hover:border-[#C9A84C] hover:text-[#1B4332] dark:hover:text-[#C9A84C]"
                    }`}
                  >
                    {cleanLabel}
                  </button>
                );
              })}
            </div>

            {/* 3-column Card Grid (Max 6 schemes) */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {schemes.slice(0, 6).map((s) => (
                <div
                  key={s.id}
                  className="p-6 rounded-2xl bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] flex flex-col justify-between hover:border-l-[3px] hover:border-l-[#C9A84C] hover:shadow-lg transition-all duration-200 group"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <span
                        className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full ${
                          s.level === "central"
                            ? "bg-[#1B4332]/10 text-[#1B4332] dark:bg-[#1B4332]/40 dark:text-[#C9A84C]"
                            : "bg-[#E07B39]/10 text-[#E07B39] dark:bg-[#E07B39]/30 dark:text-[#E07B39]"
                        }`}
                      >
                        {s.level === "central"
                          ? lang === "hi"
                            ? "केंद्र सरकार"
                            : "Central Government"
                          : lang === "hi"
                          ? "उत्तर प्रदेश सरकार"
                          : "UP State Government"}
                      </span>
                    </div>

                    <Link href={`/schemes/${s.id}`} className="block">
                      <h3 className="text-base font-bold text-[#1A1A1A] dark:text-white group-hover:text-[#1B4332] dark:group-hover:text-[#C9A84C] transition-colors font-heading leading-snug">
                        {s.name}
                      </h3>
                    </Link>

                    <p className="text-xs text-[#5C5C5C] dark:text-slate-400 line-clamp-2 leading-relaxed">
                      {s.benefit_summary}
                    </p>
                  </div>

                  <div className="pt-4 mt-4 border-t border-[#E8E0D0] dark:border-[#2A3F35] flex items-center justify-between">
                    {s.apply_url ? (
                      <a
                        href={s.apply_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1.5 text-xs font-bold text-[#1B4332] dark:text-[#C9A84C] hover:underline"
                      >
                        <span>{lang === "hi" ? "आधिकारिक पोर्टल" : "Official Application Portal"}</span>
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    ) : (
                      <Link
                        href={`/schemes/${s.id}`}
                        className="inline-flex items-center gap-1 text-xs font-bold text-[#1B4332] dark:text-[#C9A84C] hover:underline"
                      >
                        <span>{lang === "hi" ? "विवरण देखें" : "View Details"}</span>
                        <ArrowRight className="w-3.5 h-3.5" />
                      </Link>
                    )}
                  </div>
                </div>
              ))}
            </div>

            <div className="pt-4 flex justify-end">
              <Link
                href="/schemes"
                className="text-sm font-bold text-[#1B4332] dark:text-[#C9A84C] hover:underline flex items-center gap-1.5"
              >
                <span>{lang === "hi" ? "सभी 18 योजनाएं देखें" : "View all 18 schemes"}</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
          </div>
        </section>

        {/* ========================================================= */}
        {/* SECTION D: KEY CITIZEN PROCEDURES (6 Guide Cards) */}
        {/* ========================================================= */}
        <section className="w-full py-20 px-4 sm:px-6 max-w-7xl mx-auto space-y-10">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
            <div className="space-y-2">
              <span className="text-xs font-bold uppercase tracking-wider text-[#E07B39]">
                {lang === "hi" ? "नागरिक सेवा निर्देश" : "Citizen Procedures"}
              </span>
              <h2 className="text-3xl sm:text-4xl font-black font-heading text-[#1A1A1A] dark:text-white">
                {lang === "hi" ? "प्रमुख नागरिक प्रक्रियाएं" : "Key Citizen Procedures"}
              </h2>
              <p className="text-sm text-[#5C5C5C] dark:text-slate-400">
                {lang === "hi"
                  ? "सरकारी प्रमाण पत्रों एवं पहचान दस्तावेजों के लिए सत्यापित चरणबद्ध मार्गदर्शिकाएं"
                  : "Step-by-step verified procedures for government certificates and identity registrations."}
              </p>
            </div>
            <Link
              href="/guides"
              className="text-sm font-bold text-[#1B4332] dark:text-[#C9A84C] hover:underline flex items-center gap-1"
            >
              <span>{lang === "hi" ? "सभी मार्गदर्शिकाएं देखें →" : "View all guides →"}</span>
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {[
              {
                slug: "income-certificate",
                titleEn: "Income Certificate",
                titleHi: "आय प्रमाण पत्र",
                descEn: "Verification protocol for annual income declarations & scholarship quotas.",
                descHi: "वार्षिक पारिवारिक आय सत्यापन एवं छात्रवृत्ति कोटा आवंटन प्रक्रिया।",
                icon: FileText,
                deptEn: "Revenue Dept",
                deptHi: "राजस्व विभाग",
                borderColor: "#E07B39",
              },
              {
                slug: "caste-certificate",
                titleEn: "Caste Certificate",
                titleHi: "जाति प्रमाण पत्र",
                descEn: "SC, ST, and OBC community verification for institutional reservations.",
                descHi: "आरक्षित श्रेणियों हेतु सक्षम अधिकारी द्वारा जारी जाति प्रमाण पत्र।",
                icon: Award,
                deptEn: "Social Welfare",
                deptHi: "समाज कल्याण",
                borderColor: "#1B4332",
              },
              {
                slug: "domicile-certificate",
                titleEn: "Domicile Certificate",
                titleHi: "मूल निवास प्रमाण पत्र",
                descEn: "Official permanent residence documentation under state tenancy rules.",
                descHi: "राज्य नियमानुसार स्थायी निवास व अधिवास प्रमाण पत्र की प्रक्रिया।",
                icon: HomeIcon,
                deptEn: "Administration",
                deptHi: "गृह प्रशासन",
                borderColor: "#2D6A4F",
              },
              {
                slug: "aadhaar-update",
                titleEn: "Aadhaar Update",
                titleHi: "आधार विवरण अद्यतन",
                descEn: "Demographic and address changes for smooth Direct Benefit Transfer.",
                descHi: "डीबीटी अनुदान हेतु नाम, पता संशोधन तथा बायोमेट्रिक नवीनीकरण।",
                icon: CheckCircle2,
                deptEn: "UIDAI",
                deptHi: "यूआईडीएआई",
                borderColor: "#0077B6",
              },
              {
                slug: "pan-card",
                titleEn: "PAN Card Allotment",
                titleHi: "पैन कार्ड आवेदन",
                descEn: "10-digit tax identity allotment through paperless e-KYC or Form 49A.",
                descHi: "आयकर पहचान पत्र आवंटन व ई-केवाईसी आधार पर तत्काल ई-पैन।",
                icon: CreditCard,
                deptEn: "Income Tax",
                deptHi: "आयकर विभाग",
                borderColor: "#D4A373",
              },
              {
                slug: "scholarships",
                titleEn: "Central Scholarships",
                titleHi: "केंद्रीय छात्रवृत्ति",
                descEn: "National Scholarship Portal registration, institute verification & DBT.",
                descHi: "राष्ट्रीय पोर्टल पर प्री/पोस्ट-मैट्रिक छात्रवृत्ति पंजीकरण व अनुदान।",
                icon: GraduationCap,
                deptEn: "Education Ministry",
                deptHi: "शिक्षा मंत्रालय",
                borderColor: "#457B9D",
              },
            ].map((g) => {
              const IconComponent = g.icon;
              return (
                <Link
                  key={g.slug}
                  href={`/guides/${g.slug}`}
                  className="p-5 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-white dark:bg-[#162820] hover:shadow-md flex flex-col justify-between group transition-all"
                  style={{ borderLeftWidth: "4px", borderLeftColor: g.borderColor }}
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="w-9 h-9 rounded-lg bg-[#F5EFE6] dark:bg-[#1B4332]/40 text-[#1B4332] dark:text-[#C9A84C] flex items-center justify-center">
                        <IconComponent className="w-5 h-5" />
                      </div>
                      <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-md bg-[#FDFBF7] dark:bg-[#0E1A14] text-[#5C5C5C] dark:text-slate-400 border border-[#E8E0D0] dark:border-[#2A3F35]">
                        {lang === "hi" ? g.deptHi : g.deptEn}
                      </span>
                    </div>
                    <h3 className="text-sm font-bold text-[#1A1A1A] dark:text-white group-hover:text-[#1B4332] dark:group-hover:text-[#C9A84C] transition-colors font-heading">
                      {lang === "hi" ? g.titleHi : g.titleEn}
                    </h3>
                    <p className="text-xs text-[#5C5C5C] dark:text-slate-400 leading-relaxed line-clamp-2">
                      {lang === "hi" ? g.descHi : g.descEn}
                    </p>
                  </div>
                  <div className="pt-3 mt-4 border-t border-[#E8E0D0] dark:border-[#2A3F35] flex items-center justify-between text-xs font-bold text-[#1B4332] dark:text-[#C9A84C]">
                    <span>{lang === "hi" ? "प्रक्रिया पढ़ें" : "Read procedure"}</span>
                    <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
                  </div>
                </Link>
              );
            })}
          </div>
        </section>

        <LatestNewsJobsStrips />
      </main>

      <Footer t={t} />
    </div>
  );
}
