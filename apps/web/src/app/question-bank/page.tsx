import Link from "next/link";
import { redirect } from "next/navigation";
import { Shell, StatusPanel } from "@/components/shell";
import { SearchableQuestionBank } from "@/components/searchable-question-bank";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";
import { isTopic, type Topic } from "@/lib/topics";

type Directory = components["schemas"]["OpenDirectory"];

export default async function QuestionBank({ searchParams }: { searchParams: Promise<{ q?: string; topic?: string }> }) {
  const locale = await getLocale();
  const messages = getMessages(locale);
  const [user, directory] = await Promise.all([getApi<Identity>("/api/auth/me"), getApi<Directory>("/api/open-bank")]);
  const filters = await searchParams;
  const labels = Object.fromEntries((directory.data?.skills ?? []).map((skill) => [skill.id, {
    en: (getMessages("en").openSkillTitles as Record<string, string>)[skill.id] ?? skill.title,
    zh: (getMessages("zh").openSkillTitles as Record<string, string>)[skill.id] ?? skill.title,
  }]));
  if (user.status === 401) redirect("/");
  return <Shell user={user.data} section={messages.openBankTitle}>
    <div className="page-stack">
      <header className="page-header">
        <p className="eyebrow">{messages.knowledgePractice}</p>
        <h1 className="text-3xl font-semibold">{messages.openBankTitle}</h1>
        <p className="max-w-3xl text-sm leading-7 text-muted-foreground">{messages.openBankIntro}</p>
      </header>
      {!directory.data ? <StatusPanel message={messages.unavailable} /> : <>
        <section className="surface grid gap-3 p-5 sm:p-7">
          <p data-testid="open-bank-count" className="text-3xl font-semibold">{directory.data.total} <span className="text-sm font-normal text-muted-foreground">{messages.knowledgeQuestions}</span></p>
          <div className="flex flex-wrap gap-2"><span className="module-badge">{messages.englishOriginal}</span><span className="module-badge">{directory.data.skills.length} {messages.fineSkills}</span></div>
          <details className="text-xs leading-6 text-muted-foreground"><summary className="cursor-pointer">{messages.bankSourceDetails}</summary><p className="mt-2">{messages.openReviewNote}</p></details>
          <Link className="text-sm text-primary underline" href="/learn/preprocessing">{messages.returnToCoreCourse}</Link>
        </section>
        <SearchableQuestionBank key={locale} directory={directory.data} locale={locale} messages={messages} labels={labels}
          canPractice={user.data?.role === "student"} initialQuery={typeof filters.q === "string" ? filters.q.slice(0, 120) : ""}
          initialTopic={isTopic(filters.topic ?? "") ? filters.topic as Topic : "all"} />
      </>}
    </div>
  </Shell>;
}
