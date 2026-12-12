"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { ArrowLeft, ExternalLink, RefreshCw } from "lucide-react";
import { Button, Card, Disclaimer, EmptyState, ErrorNote, Skeleton } from "@/components/ui";
import { useToast } from "@/components/Toast";
import { api, getToken } from "@/lib/api";
import { fmtDate } from "@/lib/date";
import { CATEGORIES, LANGUAGES, type DocumentDetail, type ExplainResponse } from "@/types";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function DocumentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const toast = useToast();
  const [doc, setDoc] = useState<DocumentDetail | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [lang, setLang] = useState("en");
  const [explain, setExplain] = useState<ExplainResponse | null>(null);
  const [explaining, setExplaining] = useState(false);

  const load = useCallback(() => {
    api<DocumentDetail>(`/documents/${id}`).then(setDoc).catch((e) => setError(e.message));
  }, [id]);
  useEffect(load, [load]);

  async function reprocess() {
    setBusy(true);
    try {
      setDoc(await api<DocumentDetail>(`/documents/${id}/reprocess`, { method: "POST" }));
      toast("Document processed again");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not process", "err");
    } finally {
      setBusy(false);
    }
  }

  async function explainReport() {
    setExplaining(true);
    try {
      setExplain(await api<ExplainResponse>("/ai/explain-report", { method: "POST", json: { document_id: id, language: lang } }));
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not explain this report", "err");
    } finally {
      setExplaining(false);
    }
  }

  async function openOriginal() {
    try {
      const res = await fetch(`${API}/api/documents/${id}/file`, { headers: { Authorization: `Bearer ${getToken()}` } });
      if (!res.ok) throw new Error("Could not open the original file");
      window.open(URL.createObjectURL(await res.blob()), "_blank");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not open file", "err");
    }
  }

  if (error) return <ErrorNote message={error} />;
  if (!doc) return <Skeleton className="h-64" />;

  const category = CATEGORIES.find(([k]) => k === doc.category)?.[1] ?? doc.category;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <Link href="/documents" className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-white">
        <ArrowLeft size={16} /> All documents
      </Link>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h1 className="truncate text-2xl font-bold">{doc.filename}</h1>
          <p className="text-sm text-slate-400">
            {category} · uploaded {fmtDate(doc.created_at)} · {(doc.size_bytes / 1024).toFixed(0)} KB
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="ghost" onClick={openOriginal}><ExternalLink size={16} /> Open original</Button>
          <Button variant="ghost" onClick={reprocess} disabled={busy}><RefreshCw size={16} /> {busy ? "Reading..." : "Read again"}</Button>
        </div>
      </div>

      <Card>
        <dl className="grid gap-4 text-sm md:grid-cols-3">
          <div><dt className="text-slate-400">Status</dt><dd className="mt-1 font-medium capitalize">{doc.status}</dd></div>
          <div>
            <dt className="text-slate-400">Possible document type</dt>
            <dd className="mt-1 font-medium">{doc.doc_type ?? "Not identified"}</dd>
          </div>
          <div>
            <dt className="text-slate-400">Dates found in the text</dt>
            <dd className="mt-1 font-medium">{doc.dates.length ? doc.dates.join(", ") : "None found"}</dd>
          </div>
        </dl>
        {doc.status_note && <p className="mt-4 rounded-xl bg-amber-400/10 px-4 py-3 text-sm text-amber-200">{doc.status_note}</p>}
        <p className="mt-4 text-xs text-slate-500">The document type is a keyword-based guess and may be wrong. Check it against the original.</p>
      </Card>

      <Card>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-semibold">Plain-language explanation</h2>
          <div className="flex items-center gap-2">
            <select value={lang} onChange={(e) => setLang(e.target.value)} aria-label="Explanation language" className="!w-auto">
              {LANGUAGES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
            <Button onClick={explainReport} disabled={explaining || doc.status !== "processed"}>{explaining ? "Explaining..." : "Explain this report"}</Button>
          </div>
        </div>
        {!explain ? (
          <p className="text-sm text-slate-400">Creates a simple summary using only what this document says. It never diagnoses or suggests treatment.</p>
        ) : (
          <div className="space-y-4">
            {explain.is_demo && <span className="inline-block rounded-full bg-amber-400/15 px-3 py-1 text-xs font-semibold text-amber-200">DEMO response</span>}
            <pre className="whitespace-pre-wrap rounded-xl bg-navy-950 p-4 font-sans text-sm leading-relaxed text-slate-200">{explain.content}</pre>
            <p className="text-xs text-slate-500">{explain.disclaimer}</p>
          </div>
        )}
      </Card>

      <Card>
        <h2 className="mb-3 font-semibold">Reported values</h2>
        {doc.records.length === 0 ? (
          <EmptyState title="No test values were found" hint="Values are only listed when the text clearly shows a name with a number and a unit or range." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-slate-400">
                <tr><th className="py-2 pr-4">Test</th><th className="pr-4">Value</th><th className="pr-4">Unit</th><th className="pr-4">Reference range</th><th>Page</th></tr>
              </thead>
              <tbody>
                {doc.records.map((r) => (
                  <tr key={r.id} className="border-t border-white/10">
                    <td className="py-2 pr-4 font-medium">{r.test_name}</td>
                    <td className="pr-4">{r.value ?? "-"}</td>
                    <td className="pr-4">{r.unit ?? "not stated"}</td>
                    <td className="pr-4">{r.reference_range ?? "not stated"}</td>
                    <td>{r.page ?? "-"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="mt-3 text-xs text-slate-500">Shown exactly as written in the document. Missing items are marked "not stated", never guessed.</p>
      </Card>

      <Card>
        <h2 className="mb-3 font-semibold">Extracted text</h2>
        {doc.pages.length === 0 ? <EmptyState title="No text available" /> : (
          <div className="space-y-4">
            {doc.pages.map((text, i) => (
              <div key={i}>
                <p className="mb-1 text-xs uppercase tracking-wide text-slate-500">Page {i + 1}</p>
                <pre className="whitespace-pre-wrap rounded-xl bg-navy-950 p-4 text-sm text-slate-200">{text || "(no text on this page)"}</pre>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Disclaimer />
    </div>
  );
}
