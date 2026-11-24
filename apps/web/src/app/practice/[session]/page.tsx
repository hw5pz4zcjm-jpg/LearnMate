import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { PracticePanel, type Practice } from "@/components/practice-panel";
import { Shell, StatusPanel } from "@/components/shell";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function PracticePage({ params }: { params: Promise<{ session: string }> }) {
  const { session } = await params;
  const locale = await getLocale();
  const messages = getMessages(locale);
  const [user, practice] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<Practice>("/api/sessions/" + encodeURIComponent(session) + "?locale=" + locale),
  ]);
  if (user.status === 401) redirect("/");
  if (practice.status === 404 || practice.status === 422) notFound();

  if (practice.data && !practice.data.question) redirect("/practice/" + encodeURIComponent(session) + "/results");

  return (
    <Shell user={user.data} section={messages.practice}>
      {practice.data && <Link className="w-fit text-sm text-primary underline" href={practice.data.module_id
        ? "/learn/" + practice.data.topic + "/modules/" + practice.data.module_id + "?curriculum=" + practice.data.curriculum_version
        : "/learn/" + practice.data.topic + "?view=" + (practice.data.kind ?? "overview")
      }>{practice.data.module_id ? messages.returnToModule : messages[practice.data.topic]}</Link>}
      <h1 className="text-3xl font-semibold tracking-tight">
        {practice.data ? (practice.data.module_title?.[locale] ?? messages[practice.data.topic]) + " · " + (practice.data.kind ? messages[practice.data.kind] : messages.legacyPractice) : messages.practice}
      </h1>
      {practice.data ? <PracticePanel key={locale + practice.data.id} session={practice.data} locale={locale} messages={messages} />
        : <StatusPanel message={practice.status === 403 ? messages.forbidden : messages.unavailable} />}
    </Shell>
  );
}
