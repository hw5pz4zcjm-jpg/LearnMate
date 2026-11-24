import Link from "next/link";
import { redirect } from "next/navigation";
import { PracticeFeedback } from "@/components/practice-feedback";
import { Shell, StatusPanel } from "@/components/shell";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function History() {
  const locale = await getLocale();
  const messages = getMessages(locale);
  const [user, records] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<components["schemas"]["HistoryItem"][]>("/api/students/me/practice-history?locale=" + locale),
  ]);
  if (user.status === 401) redirect("/");
  const dates = new Intl.DateTimeFormat(locale === "zh" ? "zh-CN" : "en", {
    dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Shanghai",
  });

  return (
    <Shell user={user.data} section={messages.history}>
      <h1 className="text-3xl font-semibold tracking-tight">{messages.history}</h1>
      {!records.data ? <StatusPanel message={records.status === 403 ? messages.forbidden : messages.unavailable} />
        : !records.data.length ? <p className="surface status-panel">{messages.noAttempts}</p>
        : <ul className="grid gap-3 enter">
            {records.data.map((item) => (
              <li className="surface p-4" key={item.id}>
                <details>
                  <summary className="cursor-pointer font-semibold">
                    {messages[item.topic]} · {dates.format(new Date(item.created_at))} · {item.result.score}%
                  </summary>
                  <div className="mt-4 grid gap-4">
                    {item.result.question_prompt && <p className="font-medium">{item.result.question_prompt[locale]}</p>}
                    <p className="wrap-anywhere text-sm">
                      {messages.yourAnswer} · {item.result.submitted_option?.[locale] ?? item.answer}
                    </p>
                    <PracticeFeedback result={item.result} locale={locale} messages={messages} />
                    <Link className="text-primary underline" href={"/practice/" + item.session_id + "/results"}>{messages.viewRoundReport}</Link>
                  </div>
                </details>
              </li>
            ))}
          </ul>}
    </Shell>
  );
}
