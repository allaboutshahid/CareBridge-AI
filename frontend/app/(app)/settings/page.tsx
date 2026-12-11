"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { Button, Card, Disclaimer, ErrorNote, Skeleton } from "@/components/ui";
import { useToast } from "@/components/Toast";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";

type Profile = { email: string; full_name: string; language: string; date_of_birth: string | null; phone: string | null; allow_sharing: boolean };
type Emergency = { contact_name: string | null; contact_phone: string | null; allergies: string | null; important_info: string | null; notes: string | null; disclaimer: string };

export default function SettingsPage() {
  const toast = useToast();
  const router = useRouter();
  const { refresh, logout } = useAuth();
  const [profile, setProfile] = useState<Profile | null>(null);
  const [emergency, setEmergency] = useState<Emergency | null>(null);
  const [error, setError] = useState("");
  const [pw, setPw] = useState({ current_password: "", new_password: "" });

  useEffect(() => {
    Promise.all([api<Profile>("/profile"), api<Emergency>("/emergency")])
      .then(([p, e]) => { setProfile(p); setEmergency(e); })
      .catch((e) => setError(e.message));
  }, []);

  async function saveProfile(e: FormEvent) {
    e.preventDefault();
    if (!profile) return;
    try {
      await api("/profile", {
        method: "PUT",
        json: {
          full_name: profile.full_name,
          language: profile.language,
          date_of_birth: profile.date_of_birth || null,
          phone: profile.phone || null,
          allow_sharing: profile.allow_sharing,
        },
      });
      await refresh();
      toast("Profile saved");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not save", "err");
    }
  }

  async function saveEmergency(e: FormEvent) {
    e.preventDefault();
    if (!emergency) return;
    const { disclaimer: _ignored, ...body } = emergency;
    try {
      await api("/emergency", { method: "PUT", json: body });
      toast("Emergency card saved");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not save", "err");
    }
  }

  async function changePassword(e: FormEvent) {
    e.preventDefault();
    try {
      await api("/auth/password", { method: "PUT", json: pw });
      setPw({ current_password: "", new_password: "" });
      toast("Password changed");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not change password", "err");
    }
  }

  async function deleteAccount() {
    if (!window.confirm("Permanently delete your account, documents and all data? This cannot be undone.")) return;
    try {
      await api("/auth/me", { method: "DELETE" });
      logout();
      router.replace("/");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not delete account", "err");
    }
  }

  if (error) return <ErrorNote message={error} />;
  if (!profile || !emergency) return <Skeleton className="h-64" />;

  const setP = (k: keyof Profile, v: string | boolean) => setProfile({ ...profile, [k]: v });
  const setE = (k: keyof Emergency, v: string) => setEmergency({ ...emergency, [k]: v });

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <h1 className="text-2xl font-bold">Profile and settings</h1>

      <Card>
        <form onSubmit={saveProfile} className="grid gap-3 md:grid-cols-2">
          <h2 className="font-semibold md:col-span-2">Profile</h2>
          <input required placeholder="Full name" value={profile.full_name} onChange={(e) => setP("full_name", e.target.value)} />
          <input disabled value={profile.email} aria-label="Email" className="opacity-60" />
          <select value={profile.language} onChange={(e) => setP("language", e.target.value)} aria-label="Language preference">
            <option value="en">English</option>
            <option value="hi">Hindi</option>
            <option value="as">Assamese</option>
          </select>
          <input type="date" value={profile.date_of_birth ?? ""} onChange={(e) => setP("date_of_birth", e.target.value)} aria-label="Date of birth" />
          <input placeholder="Phone (optional)" value={profile.phone ?? ""} onChange={(e) => setP("phone", e.target.value)} />
          <label className="flex items-center gap-3 text-sm text-slate-300 md:col-span-2">
            <input type="checkbox" className="!w-auto" checked={profile.allow_sharing} onChange={(e) => setP("allow_sharing", e.target.checked)} />
            Allow me to create temporary share links for my summaries
          </label>
          <p className="text-xs text-slate-500 md:col-span-2">Language preference is saved now; the translated interface arrives in a later part.</p>
          <div className="md:col-span-2"><Button type="submit">Save profile</Button></div>
        </form>
      </Card>

      <Card>
        <form onSubmit={saveEmergency} className="grid gap-3 md:grid-cols-2">
          <h2 className="font-semibold md:col-span-2">Emergency information card</h2>
          <p className="rounded-xl bg-amber-400/10 px-4 py-3 text-sm text-amber-200 md:col-span-2">{emergency.disclaimer}</p>
          <input placeholder="Emergency contact name" value={emergency.contact_name ?? ""} onChange={(e) => setE("contact_name", e.target.value)} />
          <input placeholder="Emergency contact phone" value={emergency.contact_phone ?? ""} onChange={(e) => setE("contact_phone", e.target.value)} />
          <input placeholder="Allergies (as reported by you)" value={emergency.allergies ?? ""} onChange={(e) => setE("allergies", e.target.value)} />
          <input placeholder="Important health information" value={emergency.important_info ?? ""} onChange={(e) => setE("important_info", e.target.value)} />
          <input className="md:col-span-2" placeholder="Emergency notes" value={emergency.notes ?? ""} onChange={(e) => setE("notes", e.target.value)} />
          <div className="md:col-span-2"><Button type="submit">Save emergency card</Button></div>
        </form>
      </Card>

      <Card>
        <form onSubmit={changePassword} className="grid gap-3 md:grid-cols-2">
          <h2 className="font-semibold md:col-span-2">Change password</h2>
          <input required type="password" placeholder="Current password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} />
          <input required type="password" minLength={8} placeholder="New password (min 8 characters)" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} />
          <div className="md:col-span-2"><Button type="submit">Change password</Button></div>
        </form>
      </Card>

      <Card className="border-red-400/30">
        <h2 className="font-semibold text-red-200">Danger zone</h2>
        <p className="my-2 text-sm text-slate-400">Deleting your account removes your profile, documents, timeline and appointments permanently.</p>
        <div className="flex gap-2">
          <Button variant="ghost" onClick={() => { logout(); router.replace("/login"); }}>Log out</Button>
          <Button variant="danger" onClick={deleteAccount}>Delete account</Button>
        </div>
      </Card>
      <Disclaimer />
    </div>
  );
}
