import { redirect } from "next/navigation";
import { Shell, StatusPanel } from "@/components/shell";
import { StudyDashboard } from "@/components/study-dashboard";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function Dashboard() {
  const locale = await getLocale();
  const messages = getMessages(locale);
  const [user, home] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<components["schemas"]["StudyHome"]>("/api/students/me/study-home?locale=" + locale),
  ]);
  if (user.status === 401) redirect("/");
  return <Shell user={user.data} section={messages.studentDashboard}>
    <header className="grid gap-2"><p className="eyebrow">LearnMate · NLP</p><h1 className="text-3xl font-semibold tracking-tight">{messages.studentDashboard}</h1><p className="text-sm text-muted-foreground">{messages.studyDashboardIntro}</p></header>
    {home.data ? <StudyDashboard home={home.data} messages={messages} />
      : <StatusPanel message={home.status === 403 ? messages.forbidden : messages.unavailable} retry={messages.retry} href="/dashboard" />}
  </Shell>;
}
