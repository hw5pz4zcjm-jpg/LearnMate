import Link from "next/link";
import { redirect } from "next/navigation";
import { QuestionReview } from "@/components/question-review";
import { Shell, StatusPanel } from "@/components/shell";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function ReviewPage() {
  const locale = await getLocale();
  const messages = getMessages(locale);
  const [user, draft] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<components["schemas"]["ReviewWorkspace"]>("/api/teacher/question-review"),
  ]);
  if (user.status === 401) redirect("/");

  return (
    <Shell user={user.data} section={messages.reviewTitle}>
      <header className="grid gap-2 enter">
        <Link href="/teacher/questions" className="w-fit text-sm text-primary underline">{messages.questions}</Link>
        <h1 className="text-4xl font-semibold tracking-tight">{messages.reviewTitle}</h1>
      </header>
      {draft.data ? <QuestionReview initial={draft.data} locale={locale} messages={messages} />
        : <StatusPanel message={draft.status === 403 ? messages.forbidden : messages.unavailable} />}
    </Shell>
  );
}
