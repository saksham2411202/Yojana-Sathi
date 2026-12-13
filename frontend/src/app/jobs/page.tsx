"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Briefcase, Building2, Calendar, Clock, ExternalLink, RotateCcw } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { fetchJobs, JobItemData } from "@/lib/newsJobsApi";
import { NEWS_JOBS_STRINGS } from "@/lib/newsJobsStrings";

function formatDateOnly(iso: string | null): string | null {
  if (!iso) return null;
  const d = new Date(`${iso}T00:00:00`);
  if (Number.isNaN(d.getTime())) return null;
  return d.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function formatDateTime(iso: string | null): string | null {
  if (!iso) return null;
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return null;
  return d.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function JobsPage() {
  const s = NEWS_JOBS_STRINGS.jobs;

  const [items, setItems] = useState<JobItemData[]>([]);
  const [total, setTotal] = useState(0);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  const [selectedJurisdiction, setSelectedJurisdiction] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadJobs = useCallback(
    (category: string, jurisdiction: string) => {
      setLoading(true);
      setError(null);
      fetchJobs({ category, jurisdiction, limit: 50, offset: 0 })
        .then((res) => {
          setItems(res.items);
          setTotal(res.total);
          setLastUpdated(res.last_updated);
        })
        .catch((err: unknown) => {
          setError(err instanceof Error ? err.message : s.errorTitle);
        })
        .finally(() => setLoading(false));
    },
    [s.errorTitle]
  );

  useEffect(() => {
    loadJobs(selectedCategory, selectedJurisdiction);
  }, [selectedCategory, selectedJurisdiction, loadJobs]);

  const formattedLastUpdated = formatDateTime(lastUpdated);

  return (
    <div className="min-h-screen flex flex-col bg-[#FDFAF5] dark:bg-[#0F1F18] text-[#1A1A1A] dark:text-[#F5F0E8] dot-grid transition-colors">
      <Navbar />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-8 sm:py-10 space-y-7">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 pb-6 border-b border-[#E8E0D0] dark:border-[#2A3F35]">
          <div className="space-y-2">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-black uppercase tracking-widest text-[#1B4332] dark:text-[#C9A84C] bg-[#1B4332]/10 dark:bg-[#1B4332]/40 px-2.5 py-1 rounded-md border border-[#1B4332]/20 dark:border-[#C9A84C]/30">
              <Briefcase className="w-3.5 h-3.5" />
              <span>{s.badge}</span>
            </span>
            <h1 className="text-2xl sm:text-4xl font-black font-heading text-[#1A1A1A] dark:text-white">
              {s.title}
            </h1>
            <p className="text-sm text-[#5C5C5C] dark:text-slate-400 max-w-2xl">
              {s.subtitle}
            </p>
          </div>

          <div className="inline-flex items-center gap-2 text-xs font-medium text-[#5C5C5C] dark:text-slate-300 bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] px-3.5 py-2 rounded-xl shrink-0">
            <Clock className="w-3.5 h-3.5 text-[#E07B39]" />
            <span>
              {s.lastUpdatedPrefix} {formattedLastUpdated ?? s.notYetUpdated}
            </span>
          </div>
        </div>

        {/* Filters */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          {/* Category Pills */}
          <div className="flex flex-wrap items-center gap-2">
            {s.categories.map((cat) => {
              const active = selectedCategory === cat;
              return (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setSelectedCategory(cat)}
                  className={`px-4 py-2 rounded-xl text-xs font-bold transition-all ${
                    active
                      ? "bg-[#1B4332] text-white shadow-xs"
                      : "bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] text-[#5C5C5C] dark:text-slate-300 hover:border-[#C9A84C] hover:text-[#1B4332] dark:hover:text-[#C9A84C]"
                  }`}
                >
                  {cat}
                </button>
              );
            })}
          </div>

          {/* Jurisdiction Filter + Count */}
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-1.5 bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] rounded-xl p-1">
              {s.jurisdictions.map((jur) => {
                const active = selectedJurisdiction === jur.value;
                return (
                  <button
                    key={jur.label}
                    type="button"
                    onClick={() => setSelectedJurisdiction(jur.value)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${
                      active
                        ? "bg-[#E07B39] text-white"
                        : "text-[#5C5C5C] dark:text-slate-300 hover:text-[#1A1A1A] dark:hover:text-white"
                    }`}
                  >
                    {jur.label}
                  </button>
                );
              })}
            </div>
            {!loading && !error && (
              <span className="text-xs font-semibold text-[#5C5C5C] dark:text-slate-400 shrink-0">
                {total} {total === 1 ? "notice" : "notices"}
              </span>
            )}
          </div>
        </div>

        {/* Content States */}
        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {Array.from({ length: 6 }).map((_, idx) => (
              <div
                key={idx}
                className="p-6 rounded-2xl bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] space-y-4 animate-pulse"
              >
                <div className="h-4 w-28 rounded bg-[#E8E0D0] dark:bg-[#2A3F35]" />
                <div className="h-5 w-full rounded bg-[#E8E0D0] dark:bg-[#2A3F35]" />
                <div className="h-4 w-2/3 rounded bg-[#E8E0D0] dark:bg-[#2A3F35]" />
                <div className="h-9 w-full rounded bg-[#E8E0D0] dark:bg-[#2A3F35]" />
              </div>
            ))}
            <span className="sr-only">{s.loading}</span>
          </div>
        ) : error ? (
          <div className="p-8 rounded-2xl bg-white dark:bg-[#162820] border border-[#E07B39]/40 text-center space-y-4">
            <h2 className="text-lg font-bold font-heading text-[#1A1A1A] dark:text-white">
              {s.errorTitle}
            </h2>
            <p className="text-sm text-[#5C5C5C] dark:text-slate-400">{error}</p>
            <button
              type="button"
              onClick={() => loadJobs(selectedCategory, selectedJurisdiction)}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#1B4332] text-white text-xs font-bold hover:opacity-90 transition-opacity"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>{s.retry}</span>
            </button>
          </div>
        ) : items.length === 0 ? (
          <div className="p-10 rounded-2xl bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] text-center space-y-2">
            <Briefcase className="w-8 h-8 mx-auto text-[#C9A84C]" />
            <h2 className="text-lg font-bold font-heading text-[#1A1A1A] dark:text-white">
              {s.empty}
            </h2>
            <p className="text-sm text-[#5C5C5C] dark:text-slate-400">{s.emptyHint}</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {items.map((job) => {
              const postedDate = formatDateOnly(job.posted_at);
              const lastDate = formatDateOnly(job.last_date);
              const isCentral = job.jurisdiction.toLowerCase() === "central";

              return (
                <article
                  key={job.id}
                  className="yojana-card p-6 rounded-2xl bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] flex flex-col justify-between hover:shadow-lg transition-all duration-200"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between gap-2 flex-wrap">
                      <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-[#1B4332]/10 text-[#1B4332] dark:bg-[#1B4332]/40 dark:text-[#C9A84C]">
                        {job.category}
                      </span>
                      <span
                        className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full ${
                          isCentral
                            ? "bg-[#1B4332]/10 text-[#1B4332] dark:bg-[#1B4332]/40 dark:text-[#C9A84C]"
                            : "bg-[#E07B39]/10 text-[#E07B39] dark:bg-[#E07B39]/30 dark:text-[#E07B39]"
                        }`}
                      >
                        {isCentral ? s.centralLabel : s.upLabel}
                      </span>
                    </div>

                    <h2 className="text-base font-bold font-heading text-[#1A1A1A] dark:text-white leading-snug">
                      {job.title}
                    </h2>

                    <div className="flex items-start gap-1.5 text-xs font-semibold text-[#5C5C5C] dark:text-slate-300">
                      <Building2 className="w-3.5 h-3.5 shrink-0 mt-0.5 text-[#2D6A4F] dark:text-[#C9A84C]" />
                      <span>{job.organisation}</span>
                    </div>

                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-[#5C5C5C] dark:text-slate-400 pt-1">
                      {postedDate && (
                        <span className="inline-flex items-center gap-1">
                          <Calendar className="w-3.5 h-3.5" />
                          <span>
                            {s.postedPrefix} {postedDate}
                          </span>
                        </span>
                      )}
                      <span className="inline-flex items-center gap-1 font-semibold text-[#E07B39]">
                        <Clock className="w-3.5 h-3.5" />
                        <span>
                          {s.lastDatePrefix} {lastDate ?? s.noLastDate}
                        </span>
                      </span>
                    </div>
                  </div>

                  <div className="pt-4 mt-4 border-t border-[#E8E0D0] dark:border-[#2A3F35] flex flex-wrap items-center gap-2">
                    {job.apply_url && (
                      <a
                        href={job.apply_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#1B4332] text-white text-xs font-bold hover:bg-[#2D6A4F] transition-colors"
                      >
                        <span>{s.applyOfficial}</span>
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    )}
                    <a
                      href={job.source_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-[#E8E0D0] dark:border-[#2A3F35] text-[#1B4332] dark:text-[#C9A84C] text-xs font-bold hover:border-[#C9A84C] transition-colors"
                    >
                      <span>{s.officialSource}</span>
                      <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </main>

      <Footer />
    </div>
  );
}
