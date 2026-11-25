import { redirect } from "next/navigation";
import Link from "next/link";
import { Shell, StatusPanel } from "@/components/shell";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function Teacher() {
  const locale = await getLocale();
  const [user, overview] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<components["schemas"]["LearningOverview"]>("/api/teacher/learning-overview"),
  ]);
  if (user.status === 401) redirect("/");
  const messages = getMessages(locale);
  const number = new Intl.NumberFormat(locale, { maximumFractionDigits: 1 });
  const dates = new Intl.DateTimeFormat(locale === "zh" ? "zh-CN" : "en", {
    dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Shanghai",
  });
  const names: Record<string, string> = {
    "student-a": messages.studentA, "student-b": messages.studentB,
  };

  return (
    <Shell user={user.data} section={messages.teacherDashboard}>
      <header className="grid gap-2">
        <h1 className="text-3xl font-semibold tracking-tight">{messages.teacherDashboard}</h1>
        <p className="text-sm text-muted-foreground">{messages.teacherSummaryIntro}</p>
      </header>
      {overview.data ? (
        <>

          <section className="grid gap-4 enter">
            <h2 className="section-heading">{messages.studentSummary}</h2>
            <ul className="grid gap-3 sm:grid-cols-2">
              {overview.data.students.map((student) => (
                <li className="surface grid gap-3 p-5" key={student.handle}>
                  <h3 className="font-semibold">{names[student.handle] ?? student.handle}</h3>
                  <dl className="grid grid-cols-2 gap-3">
                    <div><dt className="text-xs text-muted-foreground">{messages.attemptCount}</dt>
                      <dd className="mt-1 text-xl font-semibold">{student.attempts}</dd></div>
                    <div><dt className="text-xs text-muted-foreground">{messages.averageScore}</dt>
                      <dd className="mt-1 text-xl font-semibold">
                        {student.average_score === null ? "—" : number.format(student.average_score) + "%"}
                      </dd></div>
                  </dl>
                  <p className="text-xs text-muted-foreground">{messages.lastActivity} · {
                    student.last_activity ? dates.format(new Date(student.last_activity)) : messages.noAttempts
                  }</p>
                  <Link aria-label={messages.viewStudentProfile} className="text-sm text-primary underline" href={"/teacher/students/" + encodeURIComponent(student.handle)}>{messages.viewStudentProfile} <span aria-hidden="true">↗</span></Link>
                </li>
              ))}
            </ul>
          </section>
          <section className="grid gap-4 enter">
            <h2 className="section-heading">{messages.topicSummary}</h2>
            {overview.data.topics.length === 0 ? <p className="text-sm text-muted-foreground">{messages.noAttempts}</p>
              : <ul className="grid gap-3">
                  {overview.data.topics.map((item) => (
                    <li className="surface flex flex-wrap items-center justify-between gap-4 p-4"
                      key={item.topic + ":" + item.kind + ":" + item.is_test}>
                      <div className="grid gap-1">
                        <h3 className="text-sm font-semibold">
                          {messages[item.topic]} · {item.kind ? messages[item.kind] : messages.legacyPractice}
                        </h3>
                        <p className="text-xs text-muted-foreground">{item.is_test ? messages.testPractice : messages.savedPractice}</p>
                      </div>
                      <p className="text-sm">{messages.attemptCount} {item.attempts} · {messages.averageScore} {number.format(item.average_score)}%</p>
                    </li>
                  ))}
                </ul>}
          </section>
        </>
      ) : <StatusPanel message={overview.status === 403 ? messages.forbidden : messages.unavailable} retry={messages.retry} href="/teacher" />}
    </Shell>
  );
}
