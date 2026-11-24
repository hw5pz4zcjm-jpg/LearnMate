import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { PracticeReport, type Report } from "@/components/practice-report";
import { Shell, StatusPanel } from "@/components/shell";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function ResultsPage({ params }: { params: Promise<{ session: string }> }) {
  const { session } = await params;
  const locale = await getLocale();
  const messages = getMessages(locale);
  const [user, report] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<Report>("/api/sessions/" + encodeURIComponent(session) + "/summary?locale=" + locale),
  ]);
  if (user.status === 401) redirect("/");
  if (report.status === 404 || report.status === 422) notFound();
  if (report.status === 409) redirect("/practice/" + encodeURIComponent(session));
  return (
    <Shell user={user.data} section={messages.practiceReport}>
      {report.data && <Link className="w-fit text-sm text-primary underline"
        href={report.data.learning_url ?? ("/learn/" + report.data.topic + "?view=" + (report.data.kind ?? "overview"))}>{report.data.learning_url ? messages.returnToModule : messages.backToCourse}</Link>}
      <h1 className="text-3xl font-semibold tracking-tight">{messages.practiceReport}</h1>
      {report.data ? <PracticeReport report={report.data} locale={locale} messages={messages} />
        : <StatusPanel message={report.status === 403 ? messages.forbidden : messages.unavailable} />}
    </Shell>
  );
}
