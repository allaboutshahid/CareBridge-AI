"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { CalendarDays, FileText, LayoutDashboard, LogOut, MessageSquare, Settings, Stethoscope, Clock } from "lucide-react";
import { Logo } from "@/components/ui";
import { useAuth } from "@/lib/auth";

const ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard, ready: true },
  { href: "/documents", label: "Documents", icon: FileText, ready: true },
  { href: "/timeline", label: "Timeline", icon: Clock, ready: true },
  { href: "/appointments", label: "Appointments", icon: CalendarDays, ready: true },
  { href: "/visit-ready", label: "VisitReady AI", icon: Stethoscope, ready: true },
  { href: "/chat", label: "Document chat", icon: MessageSquare, ready: true },
  { href: "/settings", label: "Settings", icon: Settings, ready: true },
];

export function Sidebar() {
  const path = usePathname();
  const router = useRouter();
  const { user, logout } = useAuth();

  return (
    <aside className="no-print flex w-full flex-col border-b border-white/10 bg-navy-950 p-4 md:min-h-screen md:w-64 md:border-b-0 md:border-r">
      <Link href="/dashboard" className="mb-6 px-2">
        <Logo />
      </Link>
      <nav className="flex flex-row gap-1 overflow-x-auto md:flex-col">
        {ITEMS.map(({ href, label, icon: Icon, ready }) =>
          ready ? (
            <Link
              key={href}
              href={href}
              className={`flex items-center gap-3 whitespace-nowrap rounded-xl px-3 py-2.5 text-sm transition ${
                path === href ? "bg-teal-400/15 text-teal-200" : "text-slate-300 hover:bg-white/5"
              }`}
            >
              <Icon size={18} /> {label}
            </Link>
          ) : (
            <span key={href} className="flex cursor-not-allowed items-center gap-3 whitespace-nowrap rounded-xl px-3 py-2.5 text-sm text-slate-500">
              <Icon size={18} /> {label}
              <span className="ml-auto rounded-full bg-white/5 px-2 py-0.5 text-[10px] uppercase tracking-wide">Soon</span>
            </span>
          )
        )}
      </nav>
      <div className="mt-auto hidden pt-6 md:block">
        <p className="truncate px-2 text-sm text-slate-300">{user?.full_name}</p>
        <p className="truncate px-2 text-xs text-slate-500">{user?.email}</p>
        <button
          onClick={() => {
            logout();
            router.replace("/login");
          }}
          className="mt-3 flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm text-slate-300 hover:bg-white/5"
        >
          <LogOut size={18} /> Log out
        </button>
      </div>
    </aside>
  );
}
