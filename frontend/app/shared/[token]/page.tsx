"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Disclaimer, ErrorNote, Logo, Skeleton } from "@/components/ui";
import { SummaryView } from "@/components/SummaryView";
import { API_BASE } from "@/lib/api";
import { fmtDateTime } from "@/lib/date";

type Shared = { content: string; is_demo: boolean; expires_at: string; disclaimer: string };

export default function SharedSummary() {
  const { token } = useParams<{ token: string }>();
  const [data, setData] = useState<Shared | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch(`${API_BASE}/api/sharing/${encodeURIComponent(token)}`)
      .then(async (res) => {
        if (res.status === 410) throw new Error("This link has expired.");
        if (!res.ok) throw new Error("This link is not valid or was turned off by its owner.");
        setData(await res.json());
      })
      .catch((e) => setError(e.message));
  }, [token]);

  return (
    <main className="mx-auto max-w-3xl space-y-5 px-5 py-10">
      <Logo />
      {error ? <ErrorNote message={error} /> : !data ? <Skeleton className="h-64" /> : (
        <article className="print-area space-y-3 rounded-2xl border border-white/10 bg-navy-900/80 p-6">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
            <span>Shared summary. Link expires {fmtDateTime(data.expires_at)}.</span>
            {data.is_demo && <span className="rounded-full bg-amber-400/15 px-3 py-1 font-semibold text-amber-200">DEMO response</span>}
          </div>
          <SummaryView content={data.content} />
          <p className="pt-3 text-xs text-slate-400">{data.disclaimer}</p>
        </article>
      )}
      <Disclaimer />
    </main>
  );
}
