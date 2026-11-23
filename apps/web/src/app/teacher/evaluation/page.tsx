import { redirect } from "next/navigation";
import { EvaluationCenter } from "@/components/evaluation-center";
import { Shell, StatusPanel } from "@/components/shell";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function EvaluationPage() {
  const locale = await getLocale();
  const messages = getMessages(locale);
  const [user, overview] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<components["schemas"]["Overview"]>("/api/teacher/evaluations"),
  ]);
  if (user.status === 401) redirect("/");

  return (
    <Shell user={user.data} section={messages.evaluationTitle}>
      <header className="grid gap-2 enter">
        <h1 className="text-4xl font-semibold tracking-tight">{messages.evaluationTitle}</h1>
        <p className="text-sm text-muted-foreground">{messages.evaluationIntro}</p>
      </header>
      {overview.data
        ? <EvaluationCenter overview={overview.data} locale={locale} messages={messages} />
        : <StatusPanel message={overview.status === 403 ? messages.forbidden : messages.unavailable} />}
    </Shell>
  );
}
