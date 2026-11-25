import { redirect } from "next/navigation";
import { KnowledgeProfile } from "@/components/knowledge-profile";
import { Shell, StatusPanel } from "@/components/shell";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function LearningProfile() {
  const locale = await getLocale();
  const messages = getMessages(locale);
  const [user, profile] = await Promise.all([
    getApi<Identity>("/api/auth/me"), getApi<components["schemas"]["KnowledgeProfile"]>("/api/students/me/knowledge"),
  ]);
  if (user.status === 401) redirect("/");
  if (user.data?.role !== "student") redirect("/teacher");
  return <Shell user={user.data} section={messages.knowledgeTitle}>
    <div className="page-stack">
      <header className="page-header"><p className="eyebrow">{messages.learningPreferences}</p><h1 className="text-3xl font-semibold">{messages.knowledgeTitle}</h1><p className="text-sm leading-7 text-muted-foreground">{messages.knowledgeIntro}</p></header>
      {profile.data ? <KnowledgeProfile profile={profile.data} locale={locale} messages={messages} /> : <StatusPanel message={messages.unavailable} />}
    </div>
  </Shell>;
}
