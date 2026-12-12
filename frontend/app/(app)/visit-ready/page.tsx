"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Copy, Download, Pencil, Printer, Share2, Sparkles } from "lucide-react";
import { Button, Card, Disclaimer, EmptyState, ErrorNote, Skeleton } from "@/components/ui";
import { SummaryView } from "@/components/SummaryView";
import { useToast } from "@/components/Toast";
import { api, apiBlob } from "@/lib/api";
import { fmtDateTime, parseDate } from "@/lib/date";
import { LANGUAGES, type DocumentItem, type ShareItem, type Summary } from "@/types";

export default function VisitReadyPage() {
  const toast = useToast();
  const [docs, setDocs] = useState<DocumentItem[] | null>(null);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [lang, setLang] = useState("en");
  const [history, setHistory] = useState<Summary[]>([]);
  const [current, setCurrent] = useState<Summary | null>(null);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [shares, setShares] = useState<ShareItem[]>([]);
  const [shareOpen, setShareOpen] = useState(false);
  const [consent, setConsent] = useState(false);
  const [hours, setHours] = useState(24);

  const loadHistory = useCallback(() => {
    api<Summary[]>("/ai/summaries").then(setHistory).catch(() => {});
    api<ShareItem[]>("/sharing").then(setShares).catch(() => {});
  }, []);

  useEffect(() => {
    api<DocumentItem[]>("/documents").then((d) => setDocs(d.filter((x) => x.status === "processed"))).catch((e) => setError(e.message));
    loadHistory();
  }, [loadHistory]);

  const toggle = (id: string) =>
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  async function generate() {
    setBusy(true);
    setError("");
    try {
      const s = await api<Summary>("/ai/visit-ready", { method: "POST", json: { document_ids: [...selected], language: lang } });
      setCurrent(s);
      setEditing(false);
      loadHistory();
      toast("Summary ready");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create the summary");
    } finally {
      setBusy(false);
    }
  }

  async function saveEdit() {
    if (!current) return;
    try {
      const s = await api<Summary>(`/ai/summaries/${current.id}`, { method: "PUT", json: { content: draft } });
      setCurrent(s);
      setEditing(false);
      toast("Changes saved");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not save", "err");
    }
  }

  async function downloadPdf() {
    if (!current) return;
    try {
      const url = URL.createObjectURL(await apiBlob(`/ai/summaries/${current.id}/pdf`));
      const a = document.createElement("a");
      a.href = url;
      a.download = "visitready-summary.pdf";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Download failed", "err");
    }
  }

  async function createShare() {
    if (!current) return;
    try {
      const s = await api<ShareItem>("/sharing", { method: "POST", json: { summary_id: current.id, consent, hours_valid: hours } });
      await navigator.clipboard.writeText(`${window.location.origin}/shared/${s.token}`).catch(() => {});
      toast("Link created and copied");
      setConsent(false);
      loadHistory();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not create link", "err");
    }
  }

  async function revoke(id: string) {
    try {
      await api(`/sharing/${id}`, { method: "DELETE" });
      toast("Link turned off");
      loadHistory();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not turn off link", "err");
    }
  }

  const activeShares = shares.filter((s) => current && s.summary_id === current.id && !s.revoked && parseDate(s.expires_at).getTime() > Date.now());

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="no-print">
        <h1 className="text-2xl font-bold">VisitReady AI</h1>
        <p className="text-slate-400">Prepare for a doctor visit. Choose documents and get an organized summary with questions to ask.</p>
      </div>

      <Card className="no-print space-y-4">
        <h2 className="font-semibold">1. Choose documents</h2>
        {!docs ? <Skeleton className="h-20" /> : docs.length === 0 ? (
          <EmptyState title="No readable documents yet" hint="Upload a report on the Documents page first." />
        ) : (
          <>
            <ul className="space-y-2">
              {docs.map((d) => (
                <li key={d.id}>
                  <label className="flex cursor-pointer items-center gap-3 rounded-xl bg-white/5 px-3 py-2 text-sm">
                    <input type="checkbox" className="!w-auto" checked={selected.has(d.id)} onChange={() => toggle(d.id)} />
                    <span className="truncate">{d.filename}</span>
                    <span className="ml-auto text-slate-400">{d.doc_type ?? d.category.replace("_", " ")}</span>
                  </label>
                </li>
              ))}
            </ul>
            <div className="flex flex-wrap items-center gap-3">
              <select value={lang} onChange={(e) => setLang(e.target.value)} aria-label="Summary language" className="!w-auto">
                {LANGUAGES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
              <Button onClick={() => setSelected(new Set(docs.map((d) => d.id)))} variant="ghost">Select all</Button>
              <Button onClick={generate} disabled={busy || selected.size === 0}><Sparkles size={16} /> {busy ? "Preparing..." : "Create summary"}</Button>
            </div>
          </>
        )}
      </Card>
      {error && <ErrorNote message={error} />}

      {current && (
        <Card className="print-area space-y-4">
          <div className="no-print flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <h2 className="font-semibold">Your summary</h2>
              {current.is_demo && <span className="rounded-full bg-amber-400/15 px-3 py-1 text-xs font-semibold text-amber-200">DEMO response</span>}
            </div>
            <div className="flex flex-wrap gap-2">
              <Button variant="ghost" onClick={() => { setDraft(current.content); setEditing(!editing); }}><Pencil size={16} /> {editing ? "Cancel" : "Edit"}</Button>
              <Button variant="ghost" onClick={downloadPdf}><Download size={16} /> PDF</Button>
              <Button variant="ghost" onClick={() => window.print()}><Printer size={16} /> Print</Button>
              <Button variant="ghost" onClick={() => setShareOpen(!shareOpen)}><Share2 size={16} /> Share</Button>
            </div>
          </div>

          {editing ? (
            <div className="no-print space-y-3">
              <textarea value={draft} onChange={(e) => setDraft(e.target.value)} rows={18}
                className="w-full rounded-xl border border-white/10 bg-navy-800 p-4 font-mono text-sm text-white outline-none focus:border-teal-300" />
              <p className="text-xs text-slate-500">Use "## " for headings and "- " for bullet points.</p>
              <Button onClick={saveEdit} disabled={!draft.trim()}>Save changes</Button>
            </div>
          ) : (
            <div className="space-y-2"><SummaryView content={current.content} /></div>
          )}

          {shareOpen && (
            <div className="no-print space-y-3 rounded-xl border border-white/10 bg-navy-950 p-4">
              <h3 className="font-semibold">Share with a temporary link</h3>
              <p className="text-sm text-slate-400">Anyone who has the link can read this summary until it expires or you turn it off. They do not need an account. Only share it with people you trust.</p>
              <label className="flex items-start gap-3 text-sm">
                <input type="checkbox" className="!w-auto mt-1" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
                I understand and agree to share this summary, including any health information in it.
              </label>
              <div className="flex flex-wrap items-center gap-3">
                <select value={hours} onChange={(e) => setHours(Number(e.target.value))} aria-label="Link valid for" className="!w-auto">
                  <option value={1}>Valid for 1 hour</option>
                  <option value={24}>Valid for 24 hours</option>
                  <option value={72}>Valid for 3 days</option>
                  <option value={168}>Valid for 7 days</option>
                </select>
                <Button onClick={createShare} disabled={!consent}>Create link</Button>
                <Link href="/settings" className="text-sm text-teal-300 hover:underline">Sharing is off? Turn it on in Settings</Link>
              </div>
              {activeShares.length > 0 && (
                <ul className="space-y-2">
                  {activeShares.map((s) => {
                    const url = `${typeof window !== "undefined" ? window.location.origin : ""}/shared/${s.token}`;
                    return (
                      <li key={s.id} className="flex flex-wrap items-center gap-2 rounded-xl bg-white/5 px-3 py-2 text-xs">
                        <span className="min-w-0 flex-1 truncate">{url}</span>
                        <span className="text-slate-400">expires {fmtDateTime(s.expires_at)}</span>
                        <button onClick={() => { navigator.clipboard.writeText(url); toast("Link copied"); }} aria-label="Copy link"><Copy size={14} /></button>
                        <Button variant="danger" onClick={() => revoke(s.id)} className="!px-2 !py-1 !text-xs">Turn off</Button>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          )}
          <p className="pt-2 text-xs text-slate-400">CareBridge AI is an educational and organizational tool. It does not diagnose, prescribe, or replace professional medical advice.</p>
        </Card>
      )}

      {history.length > 0 && (
        <Card className="no-print">
          <h2 className="mb-3 font-semibold">Earlier summaries</h2>
          <ul className="space-y-2">
            {history.map((h) => (
              <li key={h.id}>
                <button onClick={() => { setCurrent(h); setEditing(false); setShareOpen(false); window.scrollTo({ top: 0, behavior: "smooth" }); }}
                  className="flex w-full justify-between rounded-xl bg-white/5 px-3 py-2 text-left text-sm hover:bg-white/10">
                  <span>{h.document_ids.length} document{h.document_ids.length === 1 ? "" : "s"}</span>
                  <span className="text-slate-400">{fmtDateTime(h.created_at)}</span>
                </button>
              </li>
            ))}
          </ul>
        </Card>
      )}
      <div className="no-print"><Disclaimer /></div>
    </div>
  );
}
