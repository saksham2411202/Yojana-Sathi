"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  CheckCircle2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  Filter,
  GraduationCap,
  HeartPulse,
  Layers,
  RotateCcw,
  Search,
  Tractor,
  X,
} from "lucide-react";
import {
  checkSchemeEligibility,
  fetchCatalogSchemes,
  fetchNeeds,
  fetchSchemeDetail,
  NeedItem,
  SchemeCatalogItem,
  SchemeCheckResponse,
  SchemeDetailData,
} from "@/lib/api";
import { Language, STRINGS } from "@/lib/strings";
import { NavigationRail } from "@/components/NavigationRail";
import { Footer } from "@/components/Footer";

function SchemesDirectoryContent() {
  const searchParams = useSearchParams();
  const initialNeed = searchParams?.get("need") || "";
  const initialState = searchParams?.get("state") || "";

  const [lang, setLang] = useState<Language>("en");
  const t = STRINGS[lang];

  // Filters state
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedNeed, setSelectedNeed] = useState<string>(initialNeed);
  const [selectedLevel, setSelectedLevel] = useState<string>("");
  const [selectedState, setSelectedState] = useState<string>(initialState);
  const [isFilterCollapsed, setIsFilterCollapsed] = useState<boolean>(false);
  const [currentPage, setCurrentPage] = useState(1);

  // Directory Data
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [schemes, setSchemes] = useState<SchemeCatalogItem[]>([]);
  const [totalPages, setTotalPages] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const [needs, setNeeds] = useState<NeedItem[]>([]);

  // Master-detail Selected Scheme
  const [selectedSchemeId, setSelectedSchemeId] = useState<number | null>(null);
  const [detailData, setDetailData] = useState<SchemeDetailData | null>(null);
  const [detailLoading, setDetailLoading] = useState<boolean>(false);
  const [activeTab, setActiveTab] = useState<"overview" | "eligibility" | "documents" | "apply">("overview");

  // Inline "Am I eligible?" Stepper State
  const [checkResult, setCheckResult] = useState<SchemeCheckResponse | null>(null);
  const [checkAnswers, setCheckAnswers] = useState<Record<string, unknown>>({});
  const [stepperIndex, setStepperIndex] = useState<number>(0);
  const [stepperLoading, setStepperLoading] = useState<boolean>(false);

  // Mobile full-screen sheet
  const [mobileSheetOpen, setMobileSheetOpen] = useState<boolean>(false);



  useEffect(() => {
    const saved = sessionStorage.getItem("yojana_lang") as Language | null;
    if (saved) setLang(saved);
    fetchNeeds(lang).then(setNeeds).catch(console.error);
  }, [lang]);

  const handleLanguageToggle = () => {
    const next: Language = lang === "en" ? "hi" : "en";
    setLang(next);
    sessionStorage.setItem("yojana_lang", next);
  };

  // Fetch schemes when filter/page changes
  useEffect(() => {
    let isCancelled = false;
    setLoading(true);
    setError(null);

    fetchCatalogSchemes({
      page: currentPage,
      page_size: 10,
      need: selectedNeed || undefined,
      level: selectedLevel || undefined,
      state: selectedState || undefined,
      q: searchQuery.trim() || undefined,
      lang,
    })
      .then((res) => {
        if (!isCancelled) {
          setSchemes(res.items);
          setTotalPages(res.total_pages);
          setTotalCount(res.total);
          // Auto select first scheme on desktop if none selected
          if (!selectedSchemeId && res.items.length > 0) {
            setSelectedSchemeId(res.items[0].id);
          }
        }
      })
      .catch((err) => {
        if (!isCancelled) setError(err.message || "Failed to load directory.");
      })
      .finally(() => {
        if (!isCancelled) setLoading(false);
      });

    return () => {
      isCancelled = true;
    };
  }, [currentPage, selectedNeed, selectedLevel, selectedState, searchQuery, lang, selectedSchemeId]);

  // Fetch detail whenever selectedSchemeId changes
  useEffect(() => {
    if (!selectedSchemeId) {
      setDetailData(null);
      setCheckResult(null);
      return;
    }

    setDetailLoading(true);
    setCheckAnswers({});
    setStepperIndex(0);

    Promise.all([
      fetchSchemeDetail(selectedSchemeId, lang),
      checkSchemeEligibility(selectedSchemeId, {}, null, lang),
    ])
      .then(([detail, check]) => {
        setDetailData(detail);
        setCheckResult(check);
      })
      .catch((err) => console.error("Scheme detail fetch error:", err))
      .finally(() => setDetailLoading(false));
  }, [selectedSchemeId, lang]);

  // Handle Stepper answer
  const handleAnswerStep = async (field: string, value: unknown, isUnknown: boolean = false) => {
    if (!selectedSchemeId) return;
    setStepperLoading(true);
    const updated = { ...checkAnswers, [field]: isUnknown ? null : value };
    setCheckAnswers(updated);

    try {
      const res = await checkSchemeEligibility(selectedSchemeId, updated, null, lang);
      setCheckResult(res);
      setStepperIndex((prev) => prev + 1);
    } catch (err) {
      console.error("Evaluation error:", err);
    } finally {
      setStepperLoading(false);
    }
  };

  const getSchemeIcon = (schemeNeeds?: string[]) => {
    if (!schemeNeeds || schemeNeeds.length === 0) return Layers;
    const first = schemeNeeds[0].toLowerCase();
    if (first.includes("health")) return HeartPulse;
    if (first.includes("education")) return GraduationCap;
    if (first.includes("farming")) return Tractor;
    return Layers;
  };

  return (
    <div className="relative min-h-screen flex flex-col bg-offwhite dark:bg-offwhite-dark text-ink dark:text-slate-100 dot-grid transition-colors overflow-hidden">
      {/* Background animated video for schemes dashboard */}
      <video
        autoPlay
        muted
        loop
        playsInline
        style={{
          position: "fixed",
          top: 0,
          left: 0,
          width: "100vw",
          height: "100vh",
          objectFit: "cover",
          zIndex: 0,
          opacity: 0.12,
          pointerEvents: "none",
        }}
      >
        <source src="/dashboard-bg.mp4" type="video/mp4" />
      </video>

      <NavigationRail lang={lang} onLanguageToggle={handleLanguageToggle} t={t} />

      <div className="relative z-10 w-full flex-1 flex flex-col justify-between">
        <main className="max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 space-y-6">
          {/* HEADER & STICKY FILTER BAR */}
          <div className="sticky top-16 z-30 bg-[#FDFBF7] dark:bg-[#0E1A14] py-3 -mx-4 px-4 sm:-mx-6 sm:px-6 border-b border-[#E8E0D0] dark:border-[#2A3F35] space-y-3 shadow-xs">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-xl sm:text-2xl font-black text-ink dark:text-white font-heading">
                  {t.schemesDashboard}
                </h1>
                <p className="text-xs text-ink-muted dark:text-slate-400">
                  {totalCount} {lang === "hi" ? "योजनाएं उपलब्ध" : "verified government benefits catalogued"}
                </p>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={() => setIsFilterCollapsed((prev) => !prev)}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface text-xs font-bold text-ink dark:text-slate-200 hover:border-amber-warm transition-all"
                >
                  <Filter className="w-3.5 h-3.5" />
                  <span>{lang === "hi" ? "फ़िल्टर" : "Filters"}</span>
                  <ChevronDown className={`w-3.5 h-3.5 transition-transform ${isFilterCollapsed ? "rotate-180" : ""}`} />
                </button>
              </div>
            </div>

            {/* Collapsible Filters */}
            {!isFilterCollapsed && (
              <div className="p-4 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface grid grid-cols-1 sm:grid-cols-4 gap-3">
                {/* Search query */}
                <div className="sm:col-span-2 relative">
                  <Search className="w-4 h-4 absolute left-3 top-3 text-ink-muted" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => {
                      setSearchQuery(e.target.value);
                      setCurrentPage(1);
                    }}
                    placeholder={t.searchPlaceholder}
                    className="w-full pl-9 pr-3 py-2 rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/50 dark:bg-offwhite-dark/50 text-xs text-ink dark:text-slate-200 focus:outline-hidden focus:border-amber-warm"
                  />
                </div>

                {/* Need category select */}
                <div>
                  <select
                    value={selectedNeed}
                    onChange={(e) => {
                      setSelectedNeed(e.target.value);
                      setCurrentPage(1);
                    }}
                    className="w-full py-2 px-3 rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/50 dark:bg-offwhite-dark/50 text-xs text-ink dark:text-slate-200 focus:outline-hidden focus:border-amber-warm"
                  >
                    <option value="">{t.allNeeds}</option>
                    {needs.map((n) => (
                      <option key={n.id} value={n.slug}>
                        {n.label}
                      </option>
                    ))}
                  </select>
                </div>

                {/* Level Select */}
                <div>
                  <select
                    value={selectedLevel}
                    onChange={(e) => {
                      setSelectedLevel(e.target.value);
                      setCurrentPage(1);
                    }}
                    className="w-full py-2 px-3 rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/50 dark:bg-offwhite-dark/50 text-xs text-ink dark:text-slate-200 focus:outline-hidden focus:border-amber-warm"
                  >
                    <option value="">{t.allLevels}</option>
                    <option value="central">{t.centralSchemes}</option>
                    <option value="state">{t.stateSchemes}</option>
                  </select>
                </div>

                {/* State Input */}
                <div>
                  <input
                    type="text"
                    value={selectedState}
                    onChange={(e) => {
                      setSelectedState(e.target.value);
                      setCurrentPage(1);
                    }}
                    placeholder={lang === "hi" ? "राज्य खोजें..." : "Filter by state..."}
                    className="w-full py-2 px-3 rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/50 dark:bg-offwhite-dark/50 text-xs text-ink dark:text-slate-200 focus:outline-hidden focus:border-amber-warm"
                  />
                </div>
              </div>
            )}
          </div>

          {/* MASTER-DETAIL GRID */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* LEFT: COMPACT LIST ROWS */}
            <div className="lg:col-span-5 space-y-3">
              {loading && (
                <div className="p-8 text-center text-xs text-ink-muted dark:text-slate-400 font-medium">
                  {t.loading}
                </div>
              )}

              {error && (
                <div className="p-4 rounded-card border border-coral/30 bg-coral-50 text-coral text-xs flex items-center justify-between">
                  <span>{error}</span>
                  <button
                    onClick={() => setCurrentPage(1)}
                    className="flex items-center gap-1 font-bold underline"
                  >
                    <RotateCcw className="w-3.5 h-3.5" />
                    <span>{t.errorRetry}</span>
                  </button>
                </div>
              )}

              {!loading && !error && schemes.length === 0 && (
                <div className="p-8 text-center rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface text-xs text-ink-muted">
                  {t.noSchemesFound}
                </div>
              )}

              {!loading &&
                schemes.map((scheme) => {
                  const Icon = getSchemeIcon(scheme.needs);
                  const isSelected = selectedSchemeId === scheme.id;
                  return (
                    <div
                      key={scheme.id}
                      onClick={() => {
                        setSelectedSchemeId(scheme.id);
                        setMobileSheetOpen(true);
                      }}
                      className={`cursor-pointer p-3.5 yojana-card bg-offwhite-surface dark:bg-offwhite-darkSurface border transition-all ${
                        isSelected
                          ? "border-teal-deep dark:border-amber-warm border-l-4 border-l-amber-warm"
                          : "border-offwhite-border dark:border-offwhite-darkBorder hover:border-amber-warm"
                      }`}
                    >
                      <div className="flex items-start gap-3">
                        <div className="w-8 h-8 rounded-lg bg-teal-50 dark:bg-teal-900/40 text-teal-deep dark:text-amber-warm flex items-center justify-center shrink-0 mt-0.5">
                          <Icon className="w-4 h-4" />
                        </div>
                        <div className="flex-1 min-w-0 space-y-1.5">
                          <div className="flex items-center justify-between gap-1">
                            <h3 className="text-xs font-bold text-ink dark:text-white truncate font-heading">
                              {scheme.name}
                            </h3>
                            <div className="flex items-center gap-1 shrink-0">
                              {scheme.freshness && (
                                <span
                                  className={`text-[9px] font-bold px-1.5 py-0.5 rounded-sm uppercase ${
                                    scheme.freshness === "fresh"
                                      ? "bg-teal-50 text-teal-deep border border-teal-deep/30 dark:bg-teal-900/40 dark:text-teal-300"
                                      : scheme.freshness === "ok"
                                      ? "bg-amber-50 text-amber-700 border border-amber-warm/30 dark:bg-amber-950/40 dark:text-amber-300"
                                      : "bg-offwhite text-ink-muted border border-offwhite-border"
                                  }`}
                                >
                                  {scheme.freshness === "fresh"
                                    ? t.freshnessFresh
                                    : scheme.freshness === "ok"
                                    ? t.freshnessOk
                                    : t.freshnessStale}
                                </span>
                              )}
                              <span className="text-[9px] font-black uppercase px-1.5 py-0.5 rounded-sm bg-offwhite dark:bg-offwhite-dark border border-offwhite-border dark:border-offwhite-darkBorder text-ink-muted">
                                {scheme.level}
                              </span>
                              {scheme.is_sample && (
                                <span className="text-[9px] font-bold px-1 py-0.5 rounded-sm bg-amber-50 text-amber-warm border border-amber-warm/30">
                                  SAMPLE
                                </span>
                              )}
                            </div>
                          </div>
                          <p className="text-[11px] text-ink-muted dark:text-slate-400 line-clamp-1">
                            {scheme.benefit_summary}
                          </p>
                          <div
                            className="pt-2 border-t border-offwhite-border/40 space-y-1.5"
                            onClick={(e) => e.stopPropagation()}
                          >
                            {scheme.apply_url && scheme.apply_url.trim() && (
                              <div className="flex items-center gap-2 flex-wrap">
                                <a
                                  href={scheme.apply_url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="py-1 px-2.5 rounded-lg bg-teal-deep text-white font-bold text-[10px] inline-flex items-center gap-1 hover:bg-teal-800 transition-all"
                                >
                                  <span>{t.applyNow}</span>
                                  <ExternalLink className="w-2.5 h-2.5" />
                                </a>
                                {scheme.apply_url.trim().toLowerCase().endsWith(".pdf") && (
                                  <span className="text-[9px] font-bold px-1.5 py-0.5 rounded-full bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-200 dark:border-amber-800">
                                    {t.opensPdfWarning}
                                  </span>
                                )}
                              </div>
                            )}
                            {scheme.source_url && scheme.source_url.trim() && (
                              <div>
                                <a
                                  href={scheme.source_url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="text-[10px] font-semibold text-teal-deep dark:text-amber-warm hover:underline inline-flex items-center gap-1"
                                >
                                  <span>{t.viewOfficialSource}</span>
                                  <ExternalLink className="w-2.5 h-2.5" />
                                </a>
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}

              {/* Pagination */}
              {totalPages > 1 && (
                <div className="pt-2 flex items-center justify-between text-xs text-ink-muted">
                  <button
                    disabled={currentPage <= 1}
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                    className="p-1.5 rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder disabled:opacity-40"
                  >
                    <ChevronLeft className="w-4 h-4" />
                  </button>
                  <span>
                    {currentPage} / {totalPages}
                  </span>
                  <button
                    disabled={currentPage >= totalPages}
                    onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                    className="p-1.5 rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder disabled:opacity-40"
                  >
                    <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
              )}
            </div>

            {/* RIGHT: STICKY DETAIL PANEL (Desktop) */}
            <div className="hidden lg:block lg:col-span-7 sticky top-6">
              {detailLoading && (
                <div className="p-12 text-center rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface text-xs text-ink-muted">
                  {t.loading}
                </div>
              )}

              {!detailLoading && detailData && (
                <div className="rounded-2xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-white dark:bg-[#162820] overflow-hidden space-y-4 p-6 shadow-sm">
                  {/* Scheme Header - PART 7 */}
                  <div className="rounded-xl bg-[#1B4332] text-white p-5 space-y-3 shadow-xs">
                    <div className="flex items-center justify-between gap-2 flex-wrap">
                      <div className="flex items-center gap-2">
                        <span className="text-[10px] font-black uppercase px-2 py-0.5 rounded-sm bg-white/20 text-white">
                          {detailData.level} Scheme
                        </span>
                        {detailData.state && (
                          <span className="text-[10px] font-bold text-white/80">
                            {detailData.state}
                          </span>
                        )}
                        {detailData.is_sample && (
                          <span className="text-[10px] font-bold px-1.5 py-0.5 rounded-sm bg-[#E07B39] text-white">
                            SAMPLE
                          </span>
                        )}
                      </div>

                      {detailData.apply_url && detailData.apply_url.trim() && (
                        <div className="flex items-center gap-1.5">
                          <a
                            href={detailData.apply_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="px-3.5 py-1.5 rounded-lg bg-[#C9A84C] hover:bg-[#b5953e] text-[#1B4332] font-black text-xs inline-flex items-center gap-1.5 transition-colors shadow-xs"
                          >
                            <span>{lang === "hi" ? "सरकारी पोर्टल ↗" : "Government Portal ↗"}</span>
                          </a>
                          {detailData.apply_url.trim().toLowerCase().endsWith(".pdf") && (
                            <span className="text-[9px] font-bold px-1.5 py-0.5 rounded-full bg-amber-100 text-amber-900">
                              {t.opensPdfWarning}
                            </span>
                          )}
                        </div>
                      )}
                    </div>

                    <h2 className="text-xl sm:text-2xl font-black text-white font-heading">
                      {detailData.name}
                    </h2>

                    {detailData.ministry && (
                      <p className="text-xs text-white/70">
                        {detailData.ministry}
                      </p>
                    )}
                  </div>

                  {/* Tabs */}
                  <div className="flex border-b border-[#E8E0D0] dark:border-[#2A3F35]">
                    {(["overview", "eligibility", "documents", "apply"] as const).map((tab) => (
                      <button
                        key={tab}
                        onClick={() => setActiveTab(tab)}
                        className={`px-4 py-2.5 text-xs font-bold capitalize transition-colors border-b-2 ${
                          activeTab === tab
                            ? "border-[#E07B39] text-[#1B4332] dark:text-[#C9A84C]"
                            : "border-transparent text-[#5C5C5C] hover:text-[#1A1A1A] dark:hover:text-white"
                        }`}
                      >
                        {tab === "overview"
                          ? lang === "hi"
                            ? "विवरण"
                            : "Overview"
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
                    <div className="space-y-4 pt-1 text-xs">
                      <div className="p-4 rounded-xl border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] space-y-2">
                        <span className="text-[11px] font-bold uppercase tracking-wider text-[#1B4332] dark:text-[#C9A84C] block">
                          {t.benefitLabel}
                        </span>
                        <p className="text-sm font-semibold text-[#1A1A1A] dark:text-white leading-relaxed">
                          {detailData.benefit_summary}
                        </p>
                        {detailData.benefit_amount_yearly && (
                          <div className="pt-2 text-xs text-[#5C5C5C] dark:text-slate-400">
                            <span>{lang === "hi" ? "वार्षिक वित्तीय लाभ: " : "Annual Financial Benefit: "}</span>
                            <span className="font-bold text-[#1B4332] dark:text-[#C9A84C]">
                              ₹{detailData.benefit_amount_yearly.toLocaleString("en-IN")} / year
                            </span>
                          </div>
                        )}
                      </div>

                      {detailData.source_url && detailData.source_url.trim() && (
                        <div>
                          <a
                            href={detailData.source_url}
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
                  )}

                  {/* Tab 1: Eligibility & Stepper */}
                  {activeTab === "eligibility" && (
                    <div className="space-y-4 pt-1">
                      {/* Official Eligibility Criteria Checklist */}
                      {Array.isArray(detailData.eligibility_summary) && detailData.eligibility_summary.length > 0 ? (
                        <div className="space-y-3">
                          <h4 className="text-[11px] font-bold uppercase tracking-wider text-ink-muted">
                            {t.eligibilityCriteria}
                          </h4>
                          <ul className="space-y-2 text-xs">
                            {detailData.eligibility_summary.map((item, i) => (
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
                          {detailData.source_url && detailData.source_url.trim() && (
                            <div>
                              <a
                                href={detailData.source_url}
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
                      ) : typeof detailData.eligibility_summary === "string" && detailData.eligibility_summary.trim() ? (
                        <div className="space-y-3">
                          <h4 className="text-[11px] font-bold uppercase tracking-wider text-ink-muted">
                            {t.eligibilityCriteria}
                          </h4>
                          <p className="text-xs text-ink dark:text-slate-200">{detailData.eligibility_summary}</p>
                          <p className="text-[11px] text-ink-muted italic pt-1">
                            {t.eligibilityDisclaimer}
                          </p>
                          {detailData.source_url && detailData.source_url.trim() && (
                            <div>
                              <a
                                href={detailData.source_url}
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
                          {detailData.source_url && (
                            <div>
                              <a
                                href={detailData.source_url}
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

                      {/* Criteria Checklist & Stepper if approved criteria exist */}
                      {detailData.criteria && detailData.criteria.length > 0 && (
                        <div className="space-y-3 pt-3 border-t border-offwhite-border dark:border-offwhite-darkBorder">

                          {/* "Am I eligible?" Stepper */}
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

                            {/* Interactive questions from checkResult */}
                            {checkResult?.questions && checkResult.questions.length > stepperIndex && (
                              <div className="space-y-2 pt-2 border-t border-offwhite-border dark:border-offwhite-darkBorder">
                                {(() => {
                                  const q = checkResult.questions[stepperIndex];
                                  return (
                                    <div className="space-y-2">
                                      <p className="text-xs font-bold text-ink dark:text-white">
                                        {q.label}
                                      </p>
                                      <div className="flex flex-wrap gap-2">
                                        {q.options?.map((opt) => (
                                          <button
                                            key={opt}
                                            disabled={stepperLoading}
                                            onClick={() => handleAnswerStep(q.profile_field || "", opt)}
                                            className="px-3 py-1.5 rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder bg-white dark:bg-offwhite-darkSurface text-xs font-medium hover:border-amber-warm"
                                          >
                                            {opt}
                                          </button>
                                        ))}
                                        {q.input_type === "yes_no" && (
                                          <>
                                            <button
                                              disabled={stepperLoading}
                                              onClick={() => handleAnswerStep(q.profile_field || "", true)}
                                              className="px-4 py-1.5 rounded-lg border border-offwhite-border bg-white dark:bg-offwhite-darkSurface text-xs font-bold text-teal-deep hover:border-teal-deep"
                                            >
                                              {t.yes}
                                            </button>
                                            <button
                                              disabled={stepperLoading}
                                              onClick={() => handleAnswerStep(q.profile_field || "", false)}
                                              className="px-4 py-1.5 rounded-lg border border-offwhite-border bg-white dark:bg-offwhite-darkSurface text-xs font-bold text-coral hover:border-coral"
                                            >
                                              {t.no}
                                            </button>
                                          </>
                                        )}
                                        <button
                                          disabled={stepperLoading}
                                          onClick={() => handleAnswerStep(q.profile_field || "", null, true)}
                                          className="px-3 py-1.5 rounded-lg border border-dashed border-offwhite-border text-xs text-ink-muted hover:bg-offwhite"
                                        >
                                          {t.dontKnowBtn}
                                        </button>
                                      </div>
                                    </div>
                                  );
                                })()}
                              </div>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Tab 2: Documents */}
                  {activeTab === "documents" && (
                    <div className="space-y-4 pt-1">
                      <h4 className="text-[11px] font-bold uppercase tracking-wider text-ink-muted">
                        {t.documentsTitle}
                      </h4>
                      {detailData.documents.length === 0 ? (
                        <div className="p-4 rounded-xl border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/40 dark:bg-offwhite-dark/30 space-y-2 text-xs">
                          <p className="text-ink-light dark:text-slate-300">
                            {lang === "hi"
                              ? "अभी कोई दस्तावेज़ सूचीबद्ध नहीं हैं। आधिकारिक स्रोत देखें।"
                              : "No documents listed yet. Check the official source."}
                          </p>
                          {detailData.source_url && detailData.source_url.trim() && (
                            <div>
                              <a
                                href={detailData.source_url}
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
                        <div className="space-y-4">
                          <div className="space-y-2">
                            {detailData.documents.map((doc) => (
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

                          <p className="text-[11px] text-ink-muted italic pt-1">
                            {t.documentsOriginalsNotice}
                          </p>

                          <div className="pt-2 flex items-center gap-3 flex-wrap border-t border-offwhite-border dark:border-offwhite-darkBorder">
                            {detailData.apply_url && detailData.apply_url.trim() && (
                              <div className="flex items-center gap-2">
                                <a
                                  href={detailData.apply_url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="py-2.5 px-4 rounded-xl bg-teal-deep text-white font-bold text-xs inline-flex items-center gap-1.5 hover:bg-teal-800 transition-all"
                                >
                                  <span>{t.officialApplicationPortal}</span>
                                  <ExternalLink className="w-3.5 h-3.5" />
                                </a>
                                {detailData.apply_url.trim().toLowerCase().endsWith(".pdf") && (
                                  <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-200 dark:border-amber-800">
                                    {t.opensPdfWarning}
                                  </span>
                                )}
                              </div>
                            )}
                            {detailData.source_url && detailData.source_url.trim() && (
                              <a
                                href={detailData.source_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-xs font-semibold text-teal-deep dark:text-amber-warm hover:underline inline-flex items-center gap-1"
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
                    <div className="space-y-4 pt-1">
                      <div className="space-y-2.5 text-xs text-[#1A1A1A] dark:text-slate-300">
                        <h4 className="text-[11px] font-bold uppercase tracking-wider text-[#5C5C5C] dark:text-slate-400">
                          {t.howToApply}
                        </h4>
                        <div className="p-3 rounded-lg border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] flex items-start gap-2.5">
                          <span className="w-5 h-5 rounded-full bg-[#1B4332] text-white flex items-center justify-center font-bold text-xs shrink-0">1</span>
                          <p>Review eligibility criteria and ensure mandatory documents are prepared.</p>
                        </div>
                        <div className="p-3 rounded-lg border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] flex items-start gap-2.5">
                          <span className="w-5 h-5 rounded-full bg-[#1B4332] text-white flex items-center justify-center font-bold text-xs shrink-0">2</span>
                          <p>Click the official government portal link below to submit your application.</p>
                        </div>
                        <div className="p-3 rounded-lg border border-[#E8E0D0] dark:border-[#2A3F35] bg-[#FDFBF7] dark:bg-[#0E1A14] flex items-start gap-2.5">
                          <span className="w-5 h-5 rounded-full bg-[#1B4332] text-white flex items-center justify-center font-bold text-xs shrink-0">3</span>
                          <p>Submit the scheme application and note down the registration/acknowledgment number.</p>
                        </div>
                      </div>

                      {detailData.apply_url && detailData.apply_url.trim() && (
                        <div className="pt-2 flex items-center gap-2 flex-wrap">
                          <a
                            href={detailData.apply_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="w-full py-3.5 px-4 rounded-xl bg-[#1B4332] text-white font-extrabold text-xs flex items-center justify-center gap-2 hover:bg-[#122e22] shadow-sm transition-all"
                          >
                            <span>{lang === "hi" ? "आधिकारिक पोर्टल पर आवेदन करें" : "Apply on Official Portal"}</span>
                            <ExternalLink className="w-4 h-4 text-[#C9A84C]" />
                          </a>
                          {detailData.apply_url.trim().toLowerCase().endsWith(".pdf") && (
                            <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-200 dark:border-amber-800">
                              {t.opensPdfWarning}
                            </span>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </main>

        <Footer t={t} />
      </div>

      {/* MOBILE FULL-SCREEN DETAIL SHEET */}
      {mobileSheetOpen && detailData && (
        <div className="lg:hidden fixed inset-0 z-50 bg-offwhite dark:bg-offwhite-dark overflow-y-auto p-4 space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-offwhite-border">
            <span className="text-xs font-bold uppercase text-teal-deep dark:text-amber-warm">
              Scheme Detail
            </span>
            <button
              onClick={() => setMobileSheetOpen(false)}
              className="p-1 rounded-md text-ink hover:text-coral"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <div className="space-y-3">
            <h2 className="text-base font-black text-ink dark:text-white font-heading">
              {detailData.name}
            </h2>
            <p className="text-xs text-ink-muted">
              {detailData.benefit_summary}
            </p>

            {detailData.apply_url && detailData.apply_url.trim() && (
              <div className="pt-2 flex items-center gap-2 flex-wrap">
                <a
                  href={detailData.apply_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex-1 py-2.5 px-3 rounded-lg bg-teal-deep text-white text-xs font-bold text-center flex items-center justify-center gap-1.5"
                >
                  <span>{t.applyNow}</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
                {detailData.apply_url.trim().toLowerCase().endsWith(".pdf") && (
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-200 dark:border-amber-800">
                    {t.opensPdfWarning}
                  </span>
                )}
              </div>
            )}
            {detailData.source_url && detailData.source_url.trim() && (
              <div className="pt-1">
                <a
                  href={detailData.source_url}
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
    </div>
  );
}

export default function SchemesDirectoryPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-offwhite dark:bg-offwhite-dark flex items-center justify-center text-xs font-bold text-ink-muted">
          Loading Directory...
        </div>
      }
    >
      <SchemesDirectoryContent />
    </Suspense>
  );
}
