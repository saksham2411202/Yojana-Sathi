const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api").replace(/\/+$/, "");

export interface NewsItemData {
  id: number;
  title: string;
  summary: string | null;
  source_name: string;
  source_url: string;
  published_at: string | null;
  category: string;
  fetched_at: string;
}

export interface NewsListResponse {
  items: NewsItemData[];
  total: number;
  limit: number;
  offset: number;
  last_updated: string | null;
}

export interface JobItemData {
  id: number;
  title: string;
  organisation: string;
  source_url: string;
  apply_url: string | null;
  last_date: string | null;
  posted_at: string | null;
  jurisdiction: string;
  category: string;
  fetched_at: string;
}

export interface JobListResponse {
  items: JobItemData[];
  total: number;
  limit: number;
  offset: number;
  last_updated: string | null;
}

async function requestNewsJobs<T>(endpoint: string): Promise<T> {
  const cleanEndpoint = endpoint.startsWith("/") ? endpoint : `/${endpoint}`;
  const url = `${API_BASE}${cleanEndpoint}`;
  try {
    const res = await fetch(url, {
      headers: {
        "Content-Type": "application/json",
      },
    });
    if (!res.ok) {
      const errorText = await res.text();
      throw new Error(`API error ${res.status}: ${errorText || res.statusText}`);
    }
    return (await res.json()) as T;
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : String(err);
    if (
      msg.includes("Failed to fetch") ||
      msg.includes("fetch failed") ||
      msg.includes("NetworkError") ||
      err instanceof TypeError
    ) {
      throw new Error("Cannot reach the server. Is the backend running?");
    }
    throw err;
  }
}

export async function fetchNews(params?: {
  category?: string;
  limit?: number;
  offset?: number;
}): Promise<NewsListResponse> {
  const query = new URLSearchParams();
  if (params?.category && params.category !== "All") query.set("category", params.category);
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  if (params?.offset !== undefined) query.set("offset", String(params.offset));
  const qs = query.toString();
  return requestNewsJobs<NewsListResponse>(qs ? `/news?${qs}` : "/news");
}

export async function fetchJobs(params?: {
  jurisdiction?: string;
  category?: string;
  limit?: number;
  offset?: number;
}): Promise<JobListResponse> {
  const query = new URLSearchParams();
  if (params?.jurisdiction) query.set("jurisdiction", params.jurisdiction);
  if (params?.category && params.category !== "All") query.set("category", params.category);
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  if (params?.offset !== undefined) query.set("offset", String(params.offset));
  const qs = query.toString();
  return requestNewsJobs<JobListResponse>(qs ? `/jobs?${qs}` : "/jobs");
}
