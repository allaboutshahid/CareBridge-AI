import Link from "next/link";
import { FileSearch, Languages, Lock, Stethoscope, Upload, Sparkles, Clock } from "lucide-react";
import { Disclaimer, Logo } from "@/components/ui";

const FEATURES = [
  { icon: Upload, title: "Organize documents", text: "Keep PDFs and report images in one private place, sorted by category." },
  { icon: FileSearch, title: "Understand reports", text: "Plain-language explanations that stay tied to what your document actually says." },
  { icon: Stethoscope, title: "VisitReady AI", text: "Prepare for a consultation with a summary and questions to ask your doctor." },
  { icon: Clock, title: "Health timeline", text: "See reports, appointments and notes in one chronological view." },
  { icon: Languages, title: "Multilingual", text: "English, Hindi and Assamese, with the original medical term always kept." },
  { icon: Lock, title: "Privacy first", text: "Your documents are only visible to you. Sharing is opt-in and expires." },
];

const STEPS = ["Upload your medical documents", "Review extracted information and explanations", "Ask questions and prepare for your visit"];

export default function Landing() {
  return (
    <main className="min-h-screen bg-gradient-to-b from-navy-950 via-navy-900 to-navy-950">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <Logo />
        <nav className="flex items-center gap-3 text-sm">
          <Link href="/login" className="text-slate-300 hover:text-white">Log in</Link>
          <Link href="/register" className="rounded-xl bg-white/10 px-4 py-2 font-medium hover:bg-white/15">Register</Link>
        </nav>
      </header>

      <section className="mx-auto max-w-4xl px-6 py-20 text-center">
        <p className="mx-auto mb-5 inline-flex items-center gap-2 rounded-full border border-teal-300/30 bg-teal-300/10 px-4 py-1.5 text-xs text-teal-200">
          <Sparkles size={14} /> AI-powered healthcare companion
        </p>
        <h1 className="text-4xl font-bold tracking-tight md:text-6xl">
          Your Health Information, <span className="bg-gradient-to-r from-teal-300 to-cyan-300 bg-clip-text text-transparent">Organized and Understood.</span>
        </h1>
        <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-300">
          CareBridge AI helps you organize medical documents, understand medical terms, keep a personal health timeline and
          prepare for doctor consultations.
        </p>
        <div className="mt-9 flex justify-center gap-3">
          <Link href="/register" className="rounded-xl bg-gradient-to-r from-teal-400 to-cyan-400 px-6 py-3 font-semibold text-navy-950 hover:brightness-110">
            Get started
          </Link>
          <Link href="/login" className="rounded-xl border border-white/15 px-6 py-3 font-semibold hover:bg-white/5">Log in</Link>
        </div>
      </section>

      <section className="mx-auto grid max-w-6xl gap-4 px-6 pb-20 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map(({ icon: Icon, title, text }) => (
          <div key={title} className="rounded-2xl border border-white/10 bg-navy-900/80 p-6 shadow-soft">
            <Icon className="mb-4 text-teal-300" size={24} />
            <h3 className="font-semibold">{title}</h3>
            <p className="mt-2 text-sm text-slate-400">{text}</p>
          </div>
        ))}
      </section>

      <section className="mx-auto max-w-4xl px-6 pb-20">
        <h2 className="mb-8 text-center text-2xl font-bold">How it works</h2>
        <ol className="grid gap-4 md:grid-cols-3">
          {STEPS.map((s, i) => (
            <li key={s} className="rounded-2xl border border-white/10 bg-navy-900/60 p-5">
              <span className="mb-3 grid h-8 w-8 place-items-center rounded-full bg-teal-400 text-sm font-bold text-navy-950">{i + 1}</span>
              <p className="text-slate-200">{s}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="mx-auto max-w-4xl px-6 pb-16 text-center">
        <h2 className="text-2xl font-bold">Privacy and security</h2>
        <p className="mx-auto mt-3 max-w-2xl text-slate-400">
          Passwords are hashed, every document belongs to one account, uploads are validated, and shared links need your
          explicit consent and expire automatically. CareBridge AI is not HIPAA- or ABDM-certified.
        </p>
      </section>

      <footer className="border-t border-white/10 px-6 py-8 text-center">
        <div className="mx-auto max-w-2xl"><Disclaimer /></div>
      </footer>
    </main>
  );
}
