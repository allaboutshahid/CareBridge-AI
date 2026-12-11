"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Trash2, Upload } from "lucide-react";
import { Button, Card, Disclaimer, EmptyState, ErrorNote, Skeleton } from "@/components/ui";
import { useToast } from "@/components/Toast";
import { api } from "@/lib/api";
import { fmtDate } from "@/lib/date";
import { CATEGORIES, type DocumentItem } from "@/types";

const label = (v: string) => CATEGORIES.find(([k]) => k === v)?.[1] ?? v;

export default function DocumentsPage() {
  const toast = useToast();
  const [docs, setDocs] = useState<DocumentItem[] | null>(null);
  const [category, setCategory] = useState("lab_report");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const load = useCallback(() => {
    api<DocumentItem[]>("/documents").then(setDocs).catch((e) => setError(e.message));
  }, []);
  useEffect(load, [load]);

  async function upload(e: FormEvent) {
    e.preventDefault();
    const file = fileRef.current?.files?.[0];
    if (!file) return setError("Choose a PDF, PNG or JPG file first.");
    setError("");
    setBusy(true);
    const form = new FormData();
    form.append("file", file);
    form.append("category", category);
    try {
      const doc = await api<DocumentItem>("/documents/upload", { method: "POST", body: form });
      if (fileRef.current) fileRef.current.value = "";
      if (doc.status === "failed") toast(doc.status_note ?? "The file was saved but could not be read", "err");
      else toast("Document uploaded and read");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  async function remove(d: DocumentItem) {
    if (!window.confirm(`Delete "${d.filename}"? This cannot be undone.`)) return;
    try {
      await api(`/documents/${d.id}`, { method: "DELETE" });
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed");
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <h1 className="text-2xl font-bold">Medical documents</h1>
      <Card>
        <form onSubmit={upload} className="grid gap-3 md:grid-cols-[1fr_200px_auto]">
          <input ref={fileRef} type="file" accept=".pdf,.png,.jpg,.jpeg" />
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            {CATEGORIES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <Button type="submit" disabled={busy}><Upload size={16} /> {busy ? "Uploading..." : "Upload"}</Button>
        </form>
        <p className="mt-2 text-xs text-slate-500">PDF, PNG, JPG or JPEG, up to 10 MB.</p>
      </Card>
      {error && <ErrorNote message={error} />}
      {!docs ? <Skeleton className="h-32" /> : docs.length === 0 ? (
        <EmptyState title="No documents yet" hint="Upload a report to get started." />
      ) : (
        <ul className="space-y-3">
          {docs.map((d) => (
            <li key={d.id}>
              <Card className="flex items-center justify-between gap-4">
                <div className="min-w-0">
                  <Link href={`/documents/${d.id}`} className="block truncate font-medium text-teal-200 hover:underline">{d.filename}</Link>
                  <p className="text-sm text-slate-400">
                    {label(d.category)} · {fmtDate(d.created_at)} · {(d.size_bytes / 1024).toFixed(0)} KB
                  </p>
                </div>
                <span className={`rounded-full px-3 py-1 text-xs capitalize ${d.status === "failed" ? "bg-red-500/20 text-red-200" : "bg-white/10"}`} title={d.status_note ?? undefined}>{d.status}</span>
                <Button variant="danger" onClick={() => remove(d)} aria-label={`Delete ${d.filename}`}><Trash2 size={16} /></Button>
              </Card>
            </li>
          ))}
        </ul>
      )}
      <Disclaimer />
    </div>
  );
}
