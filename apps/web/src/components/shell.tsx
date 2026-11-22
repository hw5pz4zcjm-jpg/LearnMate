import Link from "next/link";
import type { ReactNode } from "react";
import { AccountControls, LocaleControl } from "@/components/account-controls";
import type { Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export async function Shell({ user, children }: { user: Identity | null; children: ReactNode }) {
  const locale = await getLocale();
  const messages = getMessages(locale);

  return (
    <div className="mx-auto grid min-h-screen max-w-6xl md:grid-cols-[15rem_minmax(0,1fr)]">
      <aside className="grid content-start gap-4 border-b border-border p-5 md:border-r md:border-b-0 md:p-7">
        <Link href="/" className="text-xl font-semibold tracking-tight">LearnMate</Link>
        <nav aria-label={messages.home} className="flex flex-wrap gap-x-4 gap-y-2 text-sm md:grid">
          <Link href="/">{messages.home}</Link>
          {user?.role === "student" && <Link href="/dashboard">{messages.studentDashboard}</Link>}
          {user?.role === "teacher" && <><Link href="/teacher">{messages.teacherDashboard}</Link><Link href="/teacher/materials">{messages.materials}</Link><Link href="/teacher/questions">{messages.questions}</Link></>}
        </nav>
        <LocaleControl locale={locale} messages={messages} />
      </aside>
      <main className="grid min-w-0 content-start gap-7 px-5 py-8 md:px-12 md:py-12">
        <p className="text-xs font-medium tracking-wide text-muted-foreground">{messages.mode}</p>
        {children}
        <div className="border-t border-border pt-5"><AccountControls messages={messages} current={user} /></div>
      </main>
    </div>
  );
}

export function StatusPanel({ message, retry, href }: { message: string; retry?: string; href?: string }) {
  return (
    <div role="alert" className="rounded-lg border border-border p-4">
      <p>{message}</p>
      {retry && href && <Link className="mt-2 inline-block underline" href={href}>{retry}</Link>}
    </div>
  );
}
