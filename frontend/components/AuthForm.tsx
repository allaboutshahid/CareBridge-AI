"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { Button, ErrorNote, Logo } from "@/components/ui";
import { useAuth } from "@/lib/auth";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const { login, register } = useAuth();
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState(mode === "login" ? "demo@carebridge.ai" : "");
  const [password, setPassword] = useState(mode === "login" ? "DemoPass123" : "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "login") await login(email, password);
      else await register(name, email, password);
      router.replace("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="grid min-h-screen place-items-center bg-gradient-to-b from-navy-950 to-navy-900 px-4">
      <form onSubmit={submit} className="w-full max-w-md space-y-4 rounded-2xl border border-white/10 bg-navy-900/80 p-8 shadow-soft">
        <Link href="/"><Logo /></Link>
        <h1 className="pt-2 text-2xl font-bold">{mode === "login" ? "Welcome back" : "Create your account"}</h1>
        {mode === "login" && <p className="text-xs text-slate-400">Demo account is pre-filled (synthetic data).</p>}
        {error && <ErrorNote message={error} />}
        {mode === "register" && (
          <input required placeholder="Full name" value={name} onChange={(e) => setName(e.target.value)} />
        )}
        <input required type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
        <input required type="password" minLength={8} placeholder="Password (min 8 characters)" value={password} onChange={(e) => setPassword(e.target.value)} />
        <Button type="submit" disabled={busy} className="w-full">
          {busy ? "Please wait..." : mode === "login" ? "Log in" : "Register"}
        </Button>
        <p className="text-center text-sm text-slate-400">
          {mode === "login" ? (
            <>No account? <Link href="/register" className="text-teal-300">Register</Link></>
          ) : (
            <>Already registered? <Link href="/login" className="text-teal-300">Log in</Link></>
          )}
        </p>
      </form>
    </main>
  );
}
