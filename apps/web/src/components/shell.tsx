import Link from "next/link";
import type { ReactNode } from "react";
import { AccountControls, LocaleControl } from "@/components/account-controls";
import { WorkspaceNav, type WorkspaceLink } from "@/components/workspace-nav";
import type { Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export async function Shell({ user, section, children, showAccountControls = false }: { user: Identity | null; section?: string; children: ReactNode; showAccountControls?: boolean }) {
  const locale = await getLocale();
  const messages = getMessages(locale);
  const links: WorkspaceLink[] = [{ href: "/", label: messages.home, icon: "home" }];
  if (user?.role === "student") links.push(
    { href: "/dashboard", label: messages.studentDashboard, icon: "grid" },
    { href: "/history", label: messages.history, icon: "book" },
    { href: "/learning-profile", label: messages.knowledgeTitle, icon: "layers" },
    { href: "/question-bank", label: messages.openBankTitle, icon: "layers" },
  );
  if (user?.role === "teacher") links.push(
    { href: "/teacher", label: messages.teacherDashboard, icon: "grid" },
    { href: "/teacher/materials", label: messages.materials, icon: "book" },
    { href: "/teacher/questions", label: messages.questions, icon: "layers" },
    { href: "/teacher/evaluation", label: messages.evaluationTitle, icon: "evaluation" },
  );

  return (
    <div className="workspace">
      <aside className="workspace-sidebar">
        <Link href="/" className="workspace-brand">
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
          <span>LearnMate</span>
        </Link>
        <WorkspaceNav label={messages.navigation} items={links} />
        <div className="workspace-locale"><LocaleControl locale={locale} messages={messages} /></div>
      </aside>
      <div className="workspace-main">
        <div className="workspace-bar">
          <span className="workspace-context">{section ?? messages.home}</span>
          <span className="mode-pill" title={messages.mode}><span aria-hidden="true" />{user ? messages.identity + (user.handle === "student-a" ? messages.studentA : user.handle === "student-b" ? messages.studentB : user.role === "teacher" ? messages.teacher : user.handle) : messages.mode}</span>
        </div>
        <main className="workspace-content">
          {children}
          {showAccountControls && <div className="account-panel"><AccountControls messages={messages} current={user} /></div>}
        </main>
      </div>
    </div>
  );
}

export function StatusPanel({ message, retry, href }: { message: string; retry?: string; href?: string }) {
  return (
    <div role="alert" className="surface status-panel">
      <p>{message}</p>
      {retry && href && <Link className="mt-2 inline-block underline" href={href}>{retry}</Link>}
    </div>
  );
}
