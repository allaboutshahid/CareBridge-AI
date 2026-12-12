"use client";

import Link from "next/link";
import { FormEvent, useEffect, useRef, useState } from "react";
import { Send } from "lucide-react";
import { Button, Card, Disclaimer } from "@/components/ui";
import { useToast } from "@/components/Toast";
import { api } from "@/lib/api";
import { LANGUAGES, type ChatResponse, type Source } from "@/types";

type Message = { role: "user" | "assistant"; text: string; sources?: Source[]; demo?: boolean };

const SUGGESTIONS = [
  "Summarize my uploaded documents",
  "What tests are mentioned in my reports?",
  "Compare these two reports",
  "What does hemoglobin mean?",
  "Explain my latest report in simple English",
];

export default function ChatPage() {
  const toast = useToast();
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [lang, setLang] = useState("en");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  async function send(text: string) {
    const message = text.trim();
    if (!message || busy) return;
    setMessages((m) => [...m, { role: "user", text: message }]);
    setInput("");
    setBusy(true);
    try {
      const res = await api<ChatResponse>("/ai/chat", {
        method: "POST",
        json: { message, language: lang, session_id: sessionId },
      });
      setSessionId(res.session_id);
      setMessages((m) => [...m, { role: "assistant", text: res.answer, sources: res.sources, demo: res.is_demo }]);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not get an answer", "err");
    } finally {
      setBusy(false);
    }
  }

  function submit(e: FormEvent) {
    e.preventDefault();
    send(input);
  }

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Document chat</h1>
          <p className="text-sm text-slate-400">Ask questions about your own uploaded documents.</p>
        </div>
        <select value={lang} onChange={(e) => setLang(e.target.value)} aria-label="Answer language" className="!w-auto">
          {LANGUAGES.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </div>

      <Card className="min-h-[360px] space-y-4">
        {messages.length === 0 && (
          <div>
            <p className="mb-3 text-sm text-slate-400">Try one of these:</p>
            <div className="flex flex-wrap gap-2">
              {SUGGESTIONS.map((s) => (
                <button key={s} onClick={() => send(s)} className="rounded-full border border-white/15 px-3 py-1.5 text-sm text-slate-200 hover:bg-white/5">{s}</button>
              ))}
            </div>
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={m.role === "user" ? "flex justify-end" : "flex justify-start"}>
            <div className={`max-w-[90%] rounded-2xl px-4 py-3 text-sm ${m.role === "user" ? "bg-teal-400/20 text-teal-50" : "bg-navy-800 text-slate-100"}`}>
              {m.demo && m.role === "assistant" && (
                <span className="mb-2 inline-block rounded-full bg-amber-400/15 px-2.5 py-0.5 text-xs font-semibold text-amber-200">DEMO response</span>
              )}
              <p className="whitespace-pre-wrap leading-relaxed">{m.text}</p>
              {m.sources && m.sources.length > 0 && (
                <div className="mt-3 space-y-1 border-t border-white/10 pt-3">
                  <p className="text-xs uppercase tracking-wide text-slate-500">Sources</p>
                  {m.sources.map((s) => (
                    <Link key={s.n} href={`/documents/${s.document_id}`} className="block text-xs text-teal-200 hover:underline">
                      [S{s.n}] {s.filename}{s.page ? `, page ${s.page}` : ""}
                    </Link>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
        {busy && <p className="text-sm text-slate-400">Looking through your documents...</p>}
        <div ref={bottom} />
      </Card>

      <form onSubmit={submit} className="flex gap-2">
        <input value={input} maxLength={1000} onChange={(e) => setInput(e.target.value)} placeholder="Ask about your documents" aria-label="Your question" />
        <Button type="submit" disabled={busy || !input.trim()}><Send size={16} /> Send</Button>
      </form>
      <Disclaimer />
    </div>
  );
}
