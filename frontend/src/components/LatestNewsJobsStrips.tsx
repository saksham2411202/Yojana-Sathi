"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Briefcase, Calendar, Clock, ExternalLink, Newspaper } from "lucide-react";
import { fetchJobs, fetchNews, JobItemData, NewsItemData } from "@/lib/newsJobsApi";
import { NEWS_JOBS_STRINGS } from "@/lib/newsJobsStrings";

function formatShortDate(iso: string | null, dateOnly = false): string | null {
  if (!iso) return null;
  const d = new Date(dateOnly ? `${iso}T00:00:00` : iso);
  if (Number.isNaN(d.getTime())) return null;
  return d.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function LatestNewsJobsStrips() {
  const [newsItems, setNewsItems] = useState<NewsItemData[]>([]);
  const [jobItems, setJobItems] = useState<JobItemData[]>([]);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.allSettled([
      fetchNews({ limit: 3, offset: 0 }),
      fetchJobs({ limit: 3, offset: 0 }),
    ]).then(([newsRes, jobsRes]) => {
      if (!active) return;
      if (newsRes.status === "fulfilled") {
        setNewsItems(newsRes.value.items.slice(0, 3));
      }
      if (jobsRes.status === "fulfilled") {
        setJobItems(jobsRes.value.items.slice(0, 3));
      }
      setLoaded(true);
    });
    return () => {
      active = false;
    };
  }, []);

  if (!loaded || (newsItems.length === 0 && jobItems.length === 0)) {
    return null;
  }

  return (
    <section className="w-full py-14 px-4 sm:px-6 bg-white/60 dark:bg-[#162820]/40 border-t border-[#E8E0D0] dark:border-[#2A3F35]">
      <div className="max-w-7xl mx-auto space-y-12">
        {/* Latest news strip */}
        {newsItems.length > 0 && (
          <div className="space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
              <div className="space-y-1">
                <span className="text-xs font-bold uppercase tracking-wider text-[#E07B39]">
                  {NEWS_JOBS_STRINGS.news.latestStripBadge}
                </span>
                <h2 className="text-2xl sm:text-3xl font-black font-heading text-[#1A1A1A] dark:text-white flex items-center gap-2">
                  <Newspaper className="w-6 h-6 text-[#1B4332] dark:text-[#C9A84C]" />
                  <span>{NEWS_JOBS_STRINGS.news.latestStripTitle}</span>
                </h2>
              </div>
              <Link
                href="/news"
                className="text-sm font-bold text-[#1B4332] dark:text-[#C9A84C] hover:underline inline-flex items-center gap-1"
              >
                <span>{NEWS_JOBS_STRINGS.news.latestStripViewAll}</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {newsItems.map((item) => {
                const pubDate = formatShortDate(item.published_at, false);
                return (
                  <div
                    key={item.id}
                    className="yojana-card p-5 rounded-xl bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] flex flex-col justify-between gap-3"
                  >
                    <div className="space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-[#1B4332]/10 text-[#1B4332] dark:bg-[#1B4332]/40 dark:text-[#C9A84C]">
                          {item.category}
                        </span>
                        {pubDate && (
                          <span className="inline-flex items-center gap-1 text-[11px] text-[#5C5C5C] dark:text-slate-400">
                            <Calendar className="w-3 h-3" />
                            <span>{pubDate}</span>
                          </span>
                        )}
                      </div>
                      <h3 className="text-sm font-bold font-heading text-[#1A1A1A] dark:text-white line-clamp-2 leading-snug">
                        {item.title}
                      </h3>
                    </div>

                    <div className="pt-3 border-t border-[#E8E0D0] dark:border-[#2A3F35] flex items-center justify-between gap-2">
                      <span className="text-[11px] text-[#5C5C5C] dark:text-slate-400 truncate">
                        {item.source_name}
                      </span>
                      <a
                        href={item.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-xs font-bold text-[#1B4332] dark:text-[#C9A84C] hover:underline shrink-0"
                      >
                        <span>{NEWS_JOBS_STRINGS.news.officialSource}</span>
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Latest jobs strip */}
        {jobItems.length > 0 && (
          <div className="space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
              <div className="space-y-1">
                <span className="text-xs font-bold uppercase tracking-wider text-[#E07B39]">
                  {NEWS_JOBS_STRINGS.jobs.latestStripBadge}
                </span>
                <h2 className="text-2xl sm:text-3xl font-black font-heading text-[#1A1A1A] dark:text-white flex items-center gap-2">
                  <Briefcase className="w-6 h-6 text-[#1B4332] dark:text-[#C9A84C]" />
                  <span>{NEWS_JOBS_STRINGS.jobs.latestStripTitle}</span>
                </h2>
              </div>
              <Link
                href="/jobs"
                className="text-sm font-bold text-[#1B4332] dark:text-[#C9A84C] hover:underline inline-flex items-center gap-1"
              >
                <span>{NEWS_JOBS_STRINGS.jobs.latestStripViewAll}</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {jobItems.map((job) => {
                const lastDate = formatShortDate(job.last_date, true);
                const isCentral = job.jurisdiction.toLowerCase() === "central";
                return (
                  <div
                    key={job.id}
                    className="yojana-card p-5 rounded-xl bg-white dark:bg-[#162820] border border-[#E8E0D0] dark:border-[#2A3F35] flex flex-col justify-between gap-3"
                  >
                    <div className="space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-[#1B4332]/10 text-[#1B4332] dark:bg-[#1B4332]/40 dark:text-[#C9A84C]">
                          {job.category}
                        </span>
                        <span
                          className={`text-[11px] font-bold px-2 py-0.5 rounded-full ${
                            isCentral
                              ? "bg-[#1B4332]/10 text-[#1B4332] dark:bg-[#1B4332]/40 dark:text-[#C9A84C]"
                              : "bg-[#E07B39]/10 text-[#E07B39]"
                          }`}
                        >
                          {isCentral ? NEWS_JOBS_STRINGS.jobs.centralLabel : NEWS_JOBS_STRINGS.jobs.upLabel}
                        </span>
                      </div>
                      <h3 className="text-sm font-bold font-heading text-[#1A1A1A] dark:text-white line-clamp-2 leading-snug">
                        {job.title}
                      </h3>
                      <p className="text-[11px] text-[#5C5C5C] dark:text-slate-400 truncate">
                        {job.organisation}
                      </p>
                    </div>

                    <div className="pt-3 border-t border-[#E8E0D0] dark:border-[#2A3F35] flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#E07B39]">
                        <Clock className="w-3 h-3" />
                        <span>
                          {lastDate
                            ? `${NEWS_JOBS_STRINGS.jobs.lastDatePrefix} ${lastDate}`
                            : NEWS_JOBS_STRINGS.jobs.noLastDate}
                        </span>
                      </span>
                      <a
                        href={job.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-xs font-bold text-[#1B4332] dark:text-[#C9A84C] hover:underline shrink-0"
                      >
                        <span>{NEWS_JOBS_STRINGS.jobs.officialSource}</span>
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
