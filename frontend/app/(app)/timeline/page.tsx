"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { Trash2 } from "lucide-react";
import { Button, Card, Disclaimer, EmptyState, ErrorNote, Skeleton } from "@/components/ui";
import { useToast } from "@/components/Toast";
import { api } from "@/lib/api";
import { fmtDate } from "@/lib/date";
import { CATEGORIES, type TimelineEvent } from "@/types";

const TYPES = [["report", "Report"], ["consultation", "Consultation"], ["appointment", "Appointment"], ["custom", "Other"]] as const;

export default function TimelinePage() {
  const toast = useToast();
  const [events, setEvents] = useState<TimelineEvent[] | null>(null);
  const [error, setError] = useState("");
  const [type, setType] = useState("");
  const [category, setCategory] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [form, setForm] = useState({ event_type: "custom", title: "", description: "", event_date: "" });

  const load = useCallback(() => {
    const q = new URLSearchParams();
    if (type) q.set("event_type", type);
    if (category) q.set("category", category);
    if (from) q.set("date_from", `${from}T00:00:00Z`);
    if (to) q.set("date_to", `${to}T23:59:59Z`);
    api<TimelineEvent[]>(`/timeline?${q}`).then(setEvents).catch((e) => setError(e.message));
  }, [type, category, from, to]);
  useEffect(load, [load]);

  async function add(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      await api("/timeline", {
        method: "POST",
        json: {
          event_type: form.event_type,
          title: form.title,
          description: form.description || null,
          event_date: new Date(`${form.event_date}T12:00:00`).toISOString(),
        },
      });
      toast("Event added");
      setForm({ event_type: "custom", title: "", description: "", event_date: "" });
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add event");
    }
  }

  async function remove(ev: TimelineEvent) {
    if (!window.confirm(`Remove "${ev.title}" from your timeline? Any linked document is kept.`)) return;
    try {
      await api(`/timeline/${ev.id}`, { method: "DELETE" });
      toast("Event removed");
      load();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Delete failed", "err");
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <h1 className="text-2xl font-bold">Health timeline</h1>
      <Card>
        <form onSubmit={add} className="grid gap-3 md:grid-cols-2">
          <h2 className="font-semibold md:col-span-2">Add a health event</h2>
          <select value={form.event_type} onChange={(e) => setForm({ ...form, event_type: e.target.value })}>
            <option value="custom">Other</option>
            <option value="consultation">Consultation</option>
            <option value="appointment">Appointment</option>
          </select>
          <input required type="date" value={form.event_date} onChange={(e) => setForm({ ...form, event_date: e.target.value })} />
          <input required placeholder="Title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          <input placeholder="Description (optional)" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <div className="md:col-span-2"><Button type="submit">Add event</Button></div>
        </form>
      </Card>

      <Card>
        <h2 className="mb-3 font-semibold">Filters</h2>
        <div className="grid gap-3 md:grid-cols-4">
          <select value={type} onChange={(e) => setType(e.target.value)} aria-label="Event type">
            <option value="">All event types</option>
            {TYPES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <select value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Document category">
            <option value="">All categories</option>
            {CATEGORIES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} aria-label="From date" />
          <input type="date" value={to} onChange={(e) => setTo(e.target.value)} aria-label="To date" />
        </div>
      </Card>

      {error && <ErrorNote message={error} />}
      {!events ? <Skeleton className="h-32" /> : events.length === 0 ? (
        <EmptyState title="No events match" hint="Change the filters or add an event." />
      ) : (
        <ul className="space-y-4 border-l border-white/10 pl-5">
          {events.map((ev) => (
            <li key={ev.id} className="relative">
              <span className="absolute -left-[26px] top-2 h-2.5 w-2.5 rounded-full bg-teal-300" />
              <Card className="flex items-start justify-between gap-4">
                <div className="min-w-0">
                  <p className="text-sm text-slate-400">{fmtDate(ev.event_date)} · {ev.event_type}{ev.category ? ` · ${ev.category.replace("_", " ")}` : ""}</p>
                  <p className="font-medium">{ev.title}</p>
                  {ev.description && <p className="mt-1 text-sm text-slate-300">{ev.description}</p>}
                </div>
                <Button variant="danger" onClick={() => remove(ev)} aria-label={`Remove ${ev.title}`}><Trash2 size={16} /></Button>
              </Card>
            </li>
          ))}
        </ul>
      )}
      <Disclaimer />
    </div>
  );
}
