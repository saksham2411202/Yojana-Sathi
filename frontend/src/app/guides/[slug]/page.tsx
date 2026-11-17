"use client";

export const dynamic = "force-dynamic";

import React, { useEffect, useState, useRef } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowUpRight,
  Building2,
  Calendar,
  Check,
  CheckCircle2,
  ChevronDown,
  Copy,
  ExternalLink,
  FileCheck,
  FileCheck2,
  FileText,
  Printer,
  RotateCcw,
  Sparkles,
  Users,
} from "lucide-react";
import { fetchGuideBySlug, GuideDetailData } from "@/lib/api";
import { Language, STRINGS } from "@/lib/strings";
import { NavigationRail } from "@/components/NavigationRail";
import { Footer } from "@/components/Footer";

const SECTION_IDS = [
  "overview",
  "benefits",
  "eligibility",
  "documents",
  "steps",
  "rejections",
  "faqs",
] as const;

type SectionId = (typeof SECTION_IDS)[number];

export default function GuideDetailPage() {
  const params = useParams();
  const slug = String(params?.slug || "");

  const [lang, setLang] = useState<Language>("en");
  const t = STRINGS[lang];

  const [guide, setGuide] = useState<GuideDetailData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Scroll spy active section
  const [activeSection, setActiveSection] = useState<SectionId>("overview");

  // Tickable checklist in localStorage
  const [checkedDocs, setCheckedDocs] = useState<Record<string, boolean>>({});

  // Copy steps state
  const [copiedSteps, setCopiedSteps] = useState(false);

  // Expandable FAQ state
  const [expandedFaqs, setExpandedFaqs] = useState<Record<number, boolean>>({});

  const observerRef = useRef<IntersectionObserver | null>(null);

  useEffect(() => {
    const saved = sessionStorage.getItem("yojana_lang") as Language | null;
    if (saved) setLang(saved);
  }, []);

  const handleLanguageToggle = () => {
    const next: Language = lang === "en" ? "hi" : "en";
    setLang(next);
    sessionStorage.setItem("yojana_lang", next);
  };

  const loadData = () => {
    if (!slug) return;
    setLoading(true);
    setError(null);
    fetchGuideBySlug(slug, lang)
      .then((data) => {
        setGuide(data);
        // Load checklist state from localStorage
        try {
          const raw = localStorage.getItem(`yojana_guide_docs_${data.slug}`);
          if (raw) {
            setCheckedDocs(JSON.parse(raw));
          } else {
            setCheckedDocs({});
          }
        } catch {
          setCheckedDocs({});
        }
      })
      .catch((err) => {
        console.error("Guide detail load error:", err);
        setError(err instanceof Error ? err.message : "Guide not found.");
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [slug, lang]);

  // Set up scroll-spy observer
  useEffect(() => {
    if (!guide) return;

    observerRef.current?.disconnect();

    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.find((e) => e.isIntersecting);
        if (visible && visible.target.id) {
          setActiveSection(visible.target.id as SectionId);
        }
      },
      {
        rootMargin: "-20% 0px -60% 0px",
        threshold: 0,
      }
    );

    SECTION_IDS.forEach((id) => {
      const el = document.getElementById(id);
      if (el) observer.observe(el);
    });

    observerRef.current = observer;
    return () => observer.disconnect();
  }, [guide]);

  // Toggle document checklist
  const toggleDoc = (docName: string) => {
    setCheckedDocs((prev) => {
      const updated = { ...prev, [docName]: !prev[docName] };
      if (guide) {
        try {
          localStorage.setItem(`yojana_guide_docs_${guide.slug}`, JSON.stringify(updated));
        } catch {
          // ignore localStorage error
        }
      }
      return updated;
    });
  };

  // Copy steps formatted text
  const handleCopySteps = async () => {
    if (!guide) return;
    const stepsText = guide.steps
      .map((s) => `${s.step_number}. ${s.title}\n   ${s.description}`)
      .join("\n\n");
    const fullText = `${guide.title}\n${guide.summary}\n\nProcedure Steps:\n${stepsText}`;
    try {
      await navigator.clipboard.writeText(fullText);
      setCopiedSteps(true);
      setTimeout(() => setCopiedSteps(false), 2500);
    } catch (err) {
      console.error("Failed to copy steps:", err);
    }
  };

  // Print client-side
  const handlePrint = () => {
    window.print();
  };

  // Toggle FAQ accordion
  const toggleFaq = (faqId: number) => {
    setExpandedFaqs((prev) => ({ ...prev, [faqId]: !prev[faqId] }));
  };

  const totalDocs = guide?.documents.length || 0;
  const readyDocs = guide?.documents.filter((d) => checkedDocs[d.name]).length || 0;
  const readyPercentage = totalDocs > 0 ? Math.round((readyDocs / totalDocs) * 100) : 0;

  const sectionLabels: Record<SectionId, string> = {
    overview: t.sectionOverview || "Overview",
    benefits: t.sectionBenefits || "Benefits",
    eligibility: t.sectionEligibility || "Eligibility",
    documents: t.sectionDocuments || "Documents",
    steps: t.sectionSteps || "Steps",
    rejections: t.sectionRejections || "Why applications get rejected",
    faqs: t.sectionFaqs || "Related questions",
  };

  return (
    <div className="min-h-screen flex flex-col bg-offwhite dark:bg-offwhite-dark text-ink dark:text-slate-100 dot-grid transition-colors">
      <div className="print:hidden">
        <NavigationRail lang={lang} onLanguageToggle={handleLanguageToggle} t={t} />
      </div>

      <div className="w-full flex-1 flex flex-col justify-between print:pl-0">
        <main className="max-w-7xl w-full mx-auto px-4 sm:px-6 py-8 space-y-8">
          {/* Back button */}
          <div className="print:hidden">
            <Link
              href="/guides"
              className="inline-flex items-center gap-1.5 text-xs font-bold text-ink-muted hover:text-ink bg-offwhite-surface dark:bg-offwhite-darkSurface border border-offwhite-border dark:border-offwhite-darkBorder px-3 py-1.5 rounded-lg transition-all"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>{t.guidesTitle}</span>
            </Link>
          </div>

          {/* Loading State */}
          {loading && (
            <div className="py-24 text-center text-xs text-ink-muted font-medium print:hidden">
              {t.loading}
            </div>
          )}

          {/* Error State */}
          {error && (
            <div className="p-4 rounded-card border border-coral/30 bg-coral-50 text-coral text-xs flex items-center justify-between print:hidden">
              <span>{error}</span>
              <button
                onClick={loadData}
                className="flex items-center gap-1 font-bold underline"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>{t.errorRetry}</span>
              </button>
            </div>
          )}

          {/* Guide Content */}
          {!loading && guide && (
            <div className="space-y-8">
              {/* Header Box */}
              <header className="p-6 sm:p-8 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface space-y-5">
                {/* Meta row: Badges, Dates, Department, Tags */}
                <div className="flex flex-wrap items-center gap-2">
                  {guide.is_sample && (
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded-md bg-amber-500/10 text-amber-700 dark:text-amber-400 border border-amber-warm/30 uppercase tracking-wider">
                      SAMPLE
                    </span>
                  )}
                  {guide.department && (
                    <span className="text-[11px] font-medium px-2.5 py-0.5 rounded-md bg-teal-deep/5 dark:bg-teal-900/30 text-teal-deep dark:text-teal-300 border border-teal-deep/20 flex items-center gap-1.5">
                      <Building2 className="w-3 h-3 text-teal-deep dark:text-teal-400" />
                      <span>{guide.department}</span>
                    </span>
                  )}
                  {guide.audience_tags &&
                    guide.audience_tags.map((tag, idx) => (
                      <span
                        key={idx}
                        className="text-[11px] font-medium px-2 py-0.5 rounded-md bg-offwhite dark:bg-offwhite-dark border border-offwhite-border dark:border-offwhite-darkBorder text-ink-muted dark:text-slate-300 flex items-center gap-1"
                      >
                        <Users className="w-2.5 h-2.5" />
                        <span>{tag}</span>
                      </span>
                    ))}
                  {guide.last_verified && (
                    <span className="text-[11px] text-ink-muted dark:text-slate-400 flex items-center gap-1 ml-auto">
                      <Calendar className="w-3 h-3" />
                      <span>{t.lastVerified}: {guide.last_verified}</span>
                    </span>
                  )}
                </div>

                <div className="space-y-2">
                  <h1 className="text-2xl sm:text-4xl font-black text-ink dark:text-white font-heading tracking-tight">
                    {guide.title}
                  </h1>
                  <p className="text-xs sm:text-sm text-ink-muted dark:text-slate-300 leading-relaxed max-w-3xl">
                    {guide.summary}
                  </p>
                </div>

                {/* Primary & Secondary Action Buttons */}
                <div className="pt-2 flex flex-wrap items-center gap-3 print:hidden">
                  {guide.official_url && (
                    <a
                      href={guide.official_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="px-5 py-2.5 rounded-xl bg-teal-deep text-white font-bold text-xs flex items-center gap-2 hover:bg-teal-800 shadow-xs transition-all"
                    >
                      <span>{t.goToOfficialSite || "Go to official site"}</span>
                      <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  )}

                  <a
                    href="#documents"
                    className="px-4 py-2.5 rounded-xl border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/50 dark:bg-offwhite-darkSurface hover:border-amber-warm text-ink dark:text-slate-200 font-bold text-xs flex items-center gap-2 transition-all"
                  >
                    <FileCheck2 className="w-3.5 h-3.5 text-amber-warm" />
                    <span>{t.jumpToDocuments || "Jump to documents"}</span>
                  </a>

                  <button
                    onClick={handlePrint}
                    className="px-3.5 py-2.5 rounded-xl border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/50 dark:bg-offwhite-darkSurface hover:text-teal-deep dark:hover:text-amber-warm text-ink-muted text-xs font-semibold flex items-center gap-1.5 transition-all ml-auto"
                    title={t.printChecklist || "Print"}
                  >
                    <Printer className="w-3.5 h-3.5" />
                    <span>{t.printChecklist || "Print"}</span>
                  </button>
                </div>
              </header>

              {/* Mobile Sticky Horizontal Section Chips */}
              <div className="lg:hidden sticky top-2 z-30 py-2 overflow-x-auto no-scrollbar flex items-center gap-2 bg-offwhite/90 dark:bg-offwhite-dark/90 backdrop-blur-md print:hidden">
                {SECTION_IDS.map((id) => (
                  <a
                    key={id}
                    href={`#${id}`}
                    className={`px-3 py-1.5 rounded-full text-xs font-bold whitespace-nowrap transition-all border ${
                      activeSection === id
                        ? "bg-teal-deep text-white border-teal-deep"
                        : "bg-offwhite-surface dark:bg-offwhite-darkSurface text-ink-muted border-offwhite-border dark:border-offwhite-darkBorder"
                    }`}
                  >
                    {sectionLabels[id]}
                  </a>
                ))}
              </div>

              {/* Main Content Grid: Sticky Rail Index on Desktop + Detailed Sections */}
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
                {/* Desktop Left Sticky Navigation Index */}
                <aside className="hidden lg:block lg:col-span-3 sticky top-6 space-y-3 print:hidden">
                  <div className="p-4 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface space-y-1 text-xs">
                    <p className="px-3 py-1 text-[10px] font-black uppercase tracking-wider text-ink-muted dark:text-slate-400 font-heading">
                      {lang === "hi" ? "विषय सूची" : "Table of Sections"}
                    </p>
                    <nav className="space-y-0.5">
                      {SECTION_IDS.map((id) => {
                        const isActive = activeSection === id;
                        return (
                          <a
                            key={id}
                            href={`#${id}`}
                            className={`flex items-center gap-2 px-3 py-2 rounded-lg font-bold transition-all ${
                              isActive
                                ? "bg-teal-deep text-white shadow-xs"
                                : "text-ink-muted hover:text-ink dark:hover:text-white hover:bg-offwhite/60 dark:hover:bg-offwhite-dark/50"
                            }`}
                          >
                            <span
                              className={`w-1.5 h-1.5 rounded-full ${
                                isActive ? "bg-amber-warm" : "bg-ink-muted/30"
                              }`}
                            />
                            <span>{sectionLabels[id]}</span>
                          </a>
                        );
                      })}
                    </nav>
                  </div>

                  {/* Document Readiness Summary Mini-Card */}
                  <div className="p-4 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface space-y-2">
                    <div className="flex items-center justify-between text-xs font-bold text-ink dark:text-white">
                      <span className="flex items-center gap-1.5">
                        <FileCheck className="w-3.5 h-3.5 text-teal-deep dark:text-teal-400" />
                        <span>{t.documentsTitle}</span>
                      </span>
                      <span className="font-heading text-teal-deep dark:text-amber-warm">
                        {readyDocs}/{totalDocs}
                      </span>
                    </div>
                    <div className="w-full h-1.5 bg-offwhite dark:bg-offwhite-dark rounded-full overflow-hidden">
                      <div
                        className="h-full bg-teal-deep dark:bg-amber-warm transition-all duration-300"
                        style={{ width: `${readyPercentage}%` }}
                      />
                    </div>
                    <p className="text-[10px] text-ink-muted">
                      {readyDocs === totalDocs && totalDocs > 0
                        ? t.allDocsReady || "All required documents collected"
                        : `${readyDocs} ${t.docsReadyCount || "ready"}`}
                    </p>
                  </div>
                </aside>

                {/* Right Column: All Detailed Sections */}
                <div className="lg:col-span-9 space-y-8">
                  {/* 1. OVERVIEW SECTION */}
                  <section
                    id="overview"
                    className="p-6 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface space-y-3 scroll-mt-20"
                  >
                    <div className="flex items-center gap-2 pb-2 border-b border-offwhite-border dark:border-offwhite-darkBorder">
                      <Sparkles className="w-4 h-4 text-teal-deep dark:text-teal-400" />
                      <h2 className="text-xs font-bold uppercase tracking-wider text-ink dark:text-white font-heading">
                        {sectionLabels.overview}
                      </h2>
                    </div>
                    <p className="text-xs sm:text-sm text-ink-light dark:text-slate-300 leading-relaxed">
                      {guide.summary}
                    </p>
                    {guide.department && (
                      <div className="pt-2 text-xs text-ink-muted flex items-center gap-2">
                        <span className="font-semibold text-ink dark:text-white">
                          {lang === "hi" ? "नोडल प्राधिकरण:" : "Issuing Authority:"}
                        </span>
                        <span>{guide.department}</span>
                      </div>
                    )}
                  </section>

                  {/* 2. BENEFITS SECTION */}
                  {guide.benefits && guide.benefits.length > 0 && (
                    <section
                      id="benefits"
                      className="p-6 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface space-y-4 scroll-mt-20"
                    >
                      <div className="flex items-center gap-2 pb-2 border-b border-offwhite-border dark:border-offwhite-darkBorder">
                        <CheckCircle2 className="w-4 h-4 text-teal-deep dark:text-teal-400" />
                        <h2 className="text-xs font-bold uppercase tracking-wider text-ink dark:text-white font-heading">
                          {sectionLabels.benefits}
                        </h2>
                      </div>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        {guide.benefits.map((benefit, idx) => (
                          <div
                            key={idx}
                            className="p-3.5 rounded-lg border border-teal-deep/15 bg-teal-50/50 dark:bg-teal-950/20 text-xs text-ink dark:text-slate-200 flex items-start gap-2.5"
                          >
                            <CheckCircle2 className="w-4 h-4 text-teal-deep dark:text-teal-400 shrink-0 mt-0.5" />
                            <span className="leading-relaxed font-medium">{benefit}</span>
                          </div>
                        ))}
                      </div>
                    </section>
                  )}

                  {/* 3. ELIGIBILITY SECTION */}
                  {guide.eligibility && guide.eligibility.length > 0 && (
                    <section
                      id="eligibility"
                      className="p-6 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface space-y-4 scroll-mt-20"
                    >
                      <div className="flex items-center gap-2 pb-2 border-b border-offwhite-border dark:border-offwhite-darkBorder">
                        <FileCheck className="w-4 h-4 text-amber-warm" />
                        <h2 className="text-xs font-bold uppercase tracking-wider text-ink dark:text-white font-heading">
                          {sectionLabels.eligibility}
                        </h2>
                      </div>
                      <ul className="space-y-2.5">
                        {guide.eligibility.map((crit, idx) => (
                          <li
                            key={idx}
                            className="p-3 rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/40 dark:bg-offwhite-dark/30 text-xs text-ink dark:text-slate-200 flex items-start gap-3"
                          >
                            <span className="w-5 h-5 rounded-md bg-teal-deep/10 text-teal-deep dark:text-amber-warm flex items-center justify-center font-bold text-[11px] shrink-0 mt-0.5">
                              {idx + 1}
                            </span>
                            <span className="leading-relaxed">{crit}</span>
                          </li>
                        ))}
                      </ul>
                    </section>
                  )}

                  {/* 4. DOCUMENTS CHECKLIST SECTION */}
                  <section
                    id="documents"
                    className="p-6 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface space-y-4 scroll-mt-20"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-offwhite-border dark:border-offwhite-darkBorder">
                      <div className="flex items-center gap-2">
                        <FileCheck2 className="w-4 h-4 text-amber-warm" />
                        <h2 className="text-xs font-bold uppercase tracking-wider text-ink dark:text-white font-heading">
                          {sectionLabels.documents}
                        </h2>
                      </div>

                      {/* Print / Download buttons */}
                      <div className="flex items-center gap-2 print:hidden">
                        <button
                          onClick={handlePrint}
                          className="px-3 py-1.5 rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/50 dark:bg-offwhite-dark text-xs font-semibold text-ink-muted hover:text-ink flex items-center gap-1.5 transition-all"
                        >
                          <Printer className="w-3.5 h-3.5" />
                          <span>{t.downloadChecklistPdf || "Download checklist PDF"}</span>
                        </button>
                      </div>
                    </div>

                    {/* Progress Bar */}
                    <div className="p-3.5 rounded-lg border border-teal-deep/15 bg-teal-50/40 dark:bg-teal-950/20 space-y-2">
                      <div className="flex items-center justify-between text-xs font-bold text-ink dark:text-white">
                        <span>
                          {readyDocs} {t.of || "of"} {totalDocs} {t.docsReadyCount || "ready"}
                        </span>
                        <span className="font-heading text-teal-deep dark:text-amber-warm">
                          {readyPercentage}%
                        </span>
                      </div>
                      <div className="w-full h-2 bg-offwhite dark:bg-offwhite-dark rounded-full overflow-hidden">
                        <div
                          className="h-full bg-teal-deep dark:bg-amber-warm transition-all duration-300"
                          style={{ width: `${readyPercentage}%` }}
                        />
                      </div>
                    </div>

                    {/* Tickable Documents List */}
                    <div className="space-y-2.5">
                      {guide.documents.length === 0 ? (
                        <p className="text-xs text-ink-muted">No specific documents specified.</p>
                      ) : (
                        guide.documents.map((doc, idx) => {
                          const isChecked = !!checkedDocs[doc.name];
                          return (
                            <label
                              key={idx}
                              onClick={() => toggleDoc(doc.name)}
                              className={`flex items-start gap-3 p-3.5 rounded-lg border cursor-pointer select-none transition-all ${
                                isChecked
                                  ? "border-teal-deep/30 bg-teal-50/30 dark:bg-teal-950/20"
                                  : "border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/50 dark:bg-offwhite-dark/40 hover:border-amber-warm"
                              }`}
                            >
                              <div
                                className={`w-5 h-5 rounded-md border flex items-center justify-center shrink-0 mt-0.5 transition-colors ${
                                  isChecked
                                    ? "bg-teal-deep border-teal-deep text-white"
                                    : "border-offwhite-border dark:border-offwhite-darkBorder bg-white dark:bg-offwhite-darkSurface"
                                }`}
                              >
                                {isChecked && <Check className="w-3.5 h-3.5 stroke-[3]" />}
                              </div>

                              <div className="flex-1 space-y-1">
                                <div className="flex items-center justify-between gap-2">
                                  <span
                                    className={`text-xs font-bold flex items-center gap-1.5 ${
                                      isChecked
                                        ? "text-teal-deep dark:text-teal-300 line-through opacity-80"
                                        : "text-ink dark:text-white"
                                    }`}
                                  >
                                    <FileText className="w-3.5 h-3.5 text-amber-warm shrink-0" />
                                    <span>{doc.name}</span>
                                  </span>
                                  <span
                                    className={`text-[9px] font-bold px-1.5 py-0.5 rounded-sm uppercase shrink-0 ${
                                      doc.is_mandatory
                                        ? "bg-teal-50 text-teal-deep dark:bg-teal-900/40 dark:text-amber-warm"
                                        : "text-ink-muted"
                                    }`}
                                  >
                                    {doc.is_mandatory ? t.mandatory : t.optional}
                                  </span>
                                </div>
                                {doc.description && (
                                  <p className="text-[11px] text-ink-muted dark:text-slate-400">
                                    {doc.description}
                                  </p>
                                )}
                              </div>
                            </label>
                          );
                        })
                      )}
                    </div>
                  </section>

                  {/* 5. STEPS TIMELINE SECTION */}
                  <section
                    id="steps"
                    className="p-6 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface space-y-5 scroll-mt-20"
                  >
                    <div className="flex items-center justify-between pb-3 border-b border-offwhite-border dark:border-offwhite-darkBorder">
                      <h2 className="text-xs font-bold uppercase tracking-wider text-ink dark:text-white font-heading">
                        {sectionLabels.steps}
                      </h2>
                      <button
                        onClick={handleCopySteps}
                        className="px-3 py-1.5 rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/50 dark:bg-offwhite-dark text-xs font-semibold text-ink dark:text-slate-200 hover:text-teal-deep dark:hover:text-amber-warm flex items-center gap-1.5 transition-all print:hidden"
                      >
                        {copiedSteps ? (
                          <>
                            <Check className="w-3.5 h-3.5 text-teal-deep dark:text-amber-warm" />
                            <span>{t.stepsCopied || "Steps copied"}</span>
                          </>
                        ) : (
                          <>
                            <Copy className="w-3.5 h-3.5" />
                            <span>{t.copySteps || "Copy steps"}</span>
                          </>
                        )}
                      </button>
                    </div>

                    <div className="relative pl-4 space-y-6 before:absolute before:left-[1.85rem] before:top-3 before:bottom-3 before:w-0.5 before:bg-offwhite-border dark:before:bg-offwhite-darkBorder">
                      {guide.steps.map((st) => (
                        <div key={st.step_number} className="relative flex items-start gap-4">
                          <div className="w-8 h-8 rounded-full bg-teal-deep text-amber-warm flex items-center justify-center font-black text-xs shrink-0 font-heading ring-4 ring-offwhite-surface dark:ring-offwhite-darkSurface z-10">
                            {String(st.step_number).padStart(2, "0")}
                          </div>
                          <div className="p-4 rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/40 dark:bg-offwhite-dark/30 flex-1 space-y-1.5">
                            <h3 className="text-sm font-bold text-ink dark:text-white font-heading">
                              {st.title}
                            </h3>
                            <p className="text-xs text-ink-light dark:text-slate-300 leading-relaxed">
                              {st.description}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </section>

                  {/* 6. WHY APPLICATIONS GET REJECTED SECTION */}
                  {guide.rejection_reasons && guide.rejection_reasons.length > 0 && (
                    <section
                      id="rejections"
                      className="p-6 rounded-card border border-amber-warm/30 bg-amber-50/30 dark:bg-amber-950/15 space-y-4 scroll-mt-20"
                    >
                      <div className="flex items-center gap-2 pb-2 border-b border-amber-warm/20">
                        <AlertTriangle className="w-4 h-4 text-amber-warm" />
                        <h2 className="text-xs font-bold uppercase tracking-wider text-ink dark:text-white font-heading">
                          {sectionLabels.rejections}
                        </h2>
                      </div>
                      <div className="space-y-3">
                        {guide.rejection_reasons.map((reason, idx) => (
                          <div
                            key={idx}
                            className="p-3.5 rounded-lg border border-amber-warm/30 bg-white/70 dark:bg-offwhite-darkSurface/70 text-xs text-ink dark:text-amber-100 flex items-start gap-3 shadow-xs"
                          >
                            <AlertTriangle className="w-4 h-4 text-amber-warm shrink-0 mt-0.5" />
                            <div className="leading-relaxed font-medium">{reason}</div>
                          </div>
                        ))}
                      </div>
                    </section>
                  )}

                  {/* 7. RELATED QUESTIONS (FAQS) SECTION */}
                  {guide.related_faqs && guide.related_faqs.length > 0 && (
                    <section
                      id="faqs"
                      className="p-6 rounded-card border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite-surface dark:bg-offwhite-darkSurface space-y-4 scroll-mt-20"
                    >
                      <div className="flex items-center gap-2 pb-2 border-b border-offwhite-border dark:border-offwhite-darkBorder">
                        <FileText className="w-4 h-4 text-teal-deep dark:text-teal-400" />
                        <h2 className="text-xs font-bold uppercase tracking-wider text-ink dark:text-white font-heading">
                          {sectionLabels.faqs}
                        </h2>
                      </div>

                      <div className="space-y-2.5">
                        {guide.related_faqs.map((faq) => {
                          const isExpanded = !!expandedFaqs[faq.id];
                          return (
                            <div
                              key={faq.id}
                              className="rounded-lg border border-offwhite-border dark:border-offwhite-darkBorder bg-offwhite/40 dark:bg-offwhite-dark/30 overflow-hidden"
                            >
                              <button
                                onClick={() => toggleFaq(faq.id)}
                                className="w-full p-3.5 text-left text-xs font-bold text-ink dark:text-white flex items-center justify-between gap-3 hover:text-teal-deep transition-colors"
                              >
                                <span>{faq.question}</span>
                                <ChevronDown
                                  className={`w-4 h-4 text-ink-muted shrink-0 transition-transform ${
                                    isExpanded ? "rotate-180 text-teal-deep" : ""
                                  }`}
                                />
                              </button>
                              {isExpanded && (
                                <div className="px-3.5 pb-3.5 pt-1 text-xs text-ink-muted dark:text-slate-300 leading-relaxed border-t border-offwhite-border/50 dark:border-offwhite-darkBorder/50">
                                  {faq.answer}
                                </div>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    </section>
                  )}

                  {/* External Portal Footer Banner */}
                  {guide.official_url && (
                    <div className="p-5 rounded-card bg-teal-deep text-white flex flex-col sm:flex-row items-center justify-between gap-4 print:hidden">
                      <div className="space-y-1 text-center sm:text-left">
                        <h4 className="text-sm font-bold font-heading">
                          {lang === "hi" ? "आधिकारिक पोर्टल पर प्रक्रिया पूर्ण करें" : "Complete procedure on the government site"}
                        </h4>
                        <p className="text-xs text-teal-100 max-w-lg">
                          {lang === "hi"
                            ? "आवेदन केवल अधिकृत सरकारी वेब पते (.gov.in / .nic.in) पर ही प्रस्तुत किए जाने चाहिए।"
                            : "Official applications must only be submitted through validated government domains (.gov.in / .nic.in)."}
                        </p>
                      </div>
                      <a
                        href={guide.official_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="px-5 py-2.5 rounded-xl bg-amber-warm text-ink font-black text-xs flex items-center gap-1.5 hover:bg-amber-400 shrink-0 transition-all shadow-xs"
                      >
                        <span>{t.goToOfficialSite || "Go to official site"}</span>
                        <ArrowUpRight className="w-3.5 h-3.5" />
                      </a>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </main>

        <div className="print:hidden">
          <Footer t={t} />
        </div>
      </div>
    </div>
  );
}
