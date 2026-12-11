"use client";

import { useRouter } from "next/navigation";
import { ReactNode, useEffect } from "react";
import { Sidebar } from "@/components/Sidebar";
import { Skeleton } from "@/components/ui";
import { useAuth } from "@/lib/auth";

export default function AppLayout({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [loading, user, router]);

  if (loading || !user) {
    return <div className="p-8"><Skeleton className="h-40 w-full" /></div>;
  }
  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <Sidebar />
      <main className="flex-1 p-5 md:p-8">{children}</main>
    </div>
  );
}
