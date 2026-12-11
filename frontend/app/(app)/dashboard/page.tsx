"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { CalendarDays, Clock, FileText, Upload } from "lucide-react";
import { Card, Disclaimer, EmptyState, ErrorNote, Skeleton } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Appointment, DocumentItem, TimelineEvent } from "@/types";

const fmt = (iso: string) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

export default function Dashboard() {
  const { user } = useAuth();
  const [docs, setDocs] = useState<DocumentItem[] | null>(null);
  const [appts, setAppts] = useState<Appointment[] | null>(null);
  const [events, setEvents] = useState<TimelineEvent[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      api<DocumentItem[]>("/documents"),
      api<Appointment[]>("/appointments?upcoming=true"),
      api<TimelineEvent[]>("/timeline"),
    ])
      .then(([d, a, t]) => {
        setDocs(d);
        setAppts(a);
        setEvents(t);
      })
      .catch((e) => setError(e.message));
  }, []);

  const loading = !docs || !appts || !events;

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Welcome, {user?.full_name}</h1>
        <p className="text-slate-400">Here is an overview of your health information.</p>
      </div>
      {error && <ErrorNote message={error} />}
      {loading && !error ? (
        <div className="grid gap-4 md:grid-cols-3"><Skeleton className="h-28" /><Skeleton className="h-28" /><Skeleton className="h-28" /></div>
      ) : (
        docs && appts && events && (
          <>
            <div className="grid gap-4 md:grid-cols-3">
              <Card><FileText className="mb-3 text-teal-300" /><p className="text-3xl font-bold">{docs.length}</p><p className="text-sm text-slate-400">Documents uploaded</p></Card>
              <Card><CalendarDays className="mb-3 text-teal-300" /><p className="text-3xl font-bold">{appts.length}</p><p className="text-sm text-slate-400">Upcoming appointments</p></Card>
              <Card><Clock className="mb-3 text-teal-300" /><p className="text-3xl font-bold">{events.length}</p><p className="text-sm text-slate-400">Timeline events</p></Card>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <Card>
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="font-semibold">Recent reports</h2>
                  <Link href="/documents" className="flex items-center gap-1 text-sm text-teal-300"><Upload size={14} /> Upload</Link>
                </div>
                {docs.length === 0 ? <EmptyState title="No documents yet" hint="Upload your first report." /> : (
                  <ul className="space-y-2">
                    {docs.slice(0, 4).map((d) => (
                      <li key={d.id} className="flex justify-between rounded-xl bg-white/5 px-3 py-2 text-sm">
                        <span className="truncate">{d.filename}</span><span className="text-slate-400">{fmt(d.created_at)}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </Card>
              <Card>
                <h2 className="mb-3 font-semibold">Upcoming appointments</h2>
                {appts.length === 0 ? <EmptyState title="Nothing scheduled" /> : (
                  <ul className="space-y-2">
                    {appts.slice(0, 4).map((a) => (
                      <li key={a.id} className="rounded-xl bg-white/5 px-3 py-2 text-sm">
                        <p className="font-medium">{a.doctor_name}</p>
                        <p className="text-slate-400">{a.clinic} · {fmt(a.scheduled_at)}</p>
                      </li>
                    ))}
                  </ul>
                )}
              </Card>
            </div>

            <Card>
              <h2 className="mb-3 font-semibold">Health timeline preview</h2>
              {events.length === 0 ? <EmptyState title="No events yet" /> : (
                <ul className="space-y-3 border-l border-white/10 pl-4">
                  {events.slice(0, 5).map((e) => (
                    <li key={e.id} className="text-sm">
                      <p className="text-slate-400">{fmt(e.event_date)} · {e.event_type}</p>
                      <p>{e.title}</p>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </>
        )
      )}
      <Disclaimer />
    </div>
  );
}
