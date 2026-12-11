"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { Pencil, Trash2 } from "lucide-react";
import { Button, Card, Disclaimer, EmptyState, ErrorNote, Skeleton } from "@/components/ui";
import { useToast } from "@/components/Toast";
import { api } from "@/lib/api";
import { fmtDateTime, parseDate, toLocalInput } from "@/lib/date";
import type { Appointment } from "@/types";

const EMPTY = { doctor_name: "", clinic: "", scheduled_at: "", notes: "" };

export default function AppointmentsPage() {
  const toast = useToast();
  const [items, setItems] = useState<Appointment[] | null>(null);
  const [form, setForm] = useState(EMPTY);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api<Appointment[]>("/appointments").then(setItems).catch((e) => setError(e.message));
  }, []);
  useEffect(load, [load]);

  async function save(e: FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    const payload = {
      doctor_name: form.doctor_name,
      clinic: form.clinic || null,
      notes: form.notes || null,
      scheduled_at: new Date(form.scheduled_at).toISOString(),
    };
    try {
      if (editingId) await api(`/appointments/${editingId}`, { method: "PUT", json: payload });
      else await api("/appointments", { method: "POST", json: payload });
      toast(editingId ? "Appointment updated" : "Appointment added");
      setForm(EMPTY);
      setEditingId(null);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save");
    } finally {
      setBusy(false);
    }
  }

  function edit(a: Appointment) {
    setEditingId(a.id);
    setForm({ doctor_name: a.doctor_name, clinic: a.clinic ?? "", scheduled_at: toLocalInput(a.scheduled_at), notes: a.notes ?? "" });
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function remove(a: Appointment) {
    if (!window.confirm(`Delete the appointment with ${a.doctor_name}?`)) return;
    try {
      await api(`/appointments/${a.id}`, { method: "DELETE" });
      toast("Appointment deleted");
      load();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Delete failed", "err");
    }
  }

  const now = Date.now();
  const upcoming = items?.filter((a) => parseDate(a.scheduled_at).getTime() >= now) ?? [];
  const past = items?.filter((a) => parseDate(a.scheduled_at).getTime() < now).reverse() ?? [];

  const row = (a: Appointment) => (
    <li key={a.id}>
      <Card className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="font-medium">{a.doctor_name}</p>
          <p className="text-sm text-slate-400">{[a.clinic, fmtDateTime(a.scheduled_at)].filter(Boolean).join(" · ")}</p>
          {a.notes && <p className="mt-2 text-sm text-slate-300">{a.notes}</p>}
        </div>
        <div className="flex gap-2">
          <Button variant="ghost" onClick={() => edit(a)} aria-label="Edit appointment"><Pencil size={16} /></Button>
          <Button variant="danger" onClick={() => remove(a)} aria-label="Delete appointment"><Trash2 size={16} /></Button>
        </div>
      </Card>
    </li>
  );

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <h1 className="text-2xl font-bold">Appointments</h1>
      <Card>
        <form onSubmit={save} className="grid gap-3 md:grid-cols-2">
          <h2 className="font-semibold md:col-span-2">{editingId ? "Edit appointment" : "Add appointment"}</h2>
          <input required placeholder="Doctor name" value={form.doctor_name} onChange={(e) => setForm({ ...form, doctor_name: e.target.value })} />
          <input placeholder="Clinic or hospital" value={form.clinic} onChange={(e) => setForm({ ...form, clinic: e.target.value })} />
          <input required type="datetime-local" value={form.scheduled_at} onChange={(e) => setForm({ ...form, scheduled_at: e.target.value })} />
          <input placeholder="Personal notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          <div className="flex gap-2 md:col-span-2">
            <Button type="submit" disabled={busy}>{editingId ? "Save changes" : "Add appointment"}</Button>
            {editingId && <Button type="button" variant="ghost" onClick={() => { setEditingId(null); setForm(EMPTY); }}>Cancel</Button>}
          </div>
        </form>
      </Card>
      {error && <ErrorNote message={error} />}
      {!items ? <Skeleton className="h-28" /> : (
        <>
          <section className="space-y-3">
            <h2 className="font-semibold">Upcoming</h2>
            {upcoming.length === 0 ? <EmptyState title="No upcoming appointments" /> : <ul className="space-y-3">{upcoming.map(row)}</ul>}
          </section>
          {past.length > 0 && (
            <section className="space-y-3">
              <h2 className="font-semibold text-slate-300">Past</h2>
              <ul className="space-y-3">{past.map(row)}</ul>
            </section>
          )}
        </>
      )}
      <Disclaimer />
    </div>
  );
}
