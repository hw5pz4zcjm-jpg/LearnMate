import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { Shell, StatusPanel } from "@/components/shell";
import { TeacherStudentProfile } from "@/components/teacher-student-profile";
import type { components } from "@/lib/api-schema";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function StudentProfile({ params }: { params: Promise<{ handle: string }> }) {
  const { handle } = await params;
  const locale = await getLocale();
  const messages = getMessages(locale);
  const [user, profile] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<components["schemas"]["TeacherStudentProfile"]>("/api/teacher/students/" + encodeURIComponent(handle) + "/profile"),
  ]);
  if (user.status === 401) redirect("/");
  if (profile.status === 404) notFound();
  const name = handle === "student-a" ? messages.studentA : handle === "student-b" ? messages.studentB : handle;
  return <Shell user={user.data} section={messages.studentLearningProfile}>
    <div className="page-stack">
      <Link href="/teacher" className="text-sm text-primary underline">{messages.teacherDashboard}</Link>
      <header className="grid gap-2">
        <h1 className="text-3xl font-semibold">{name} · {messages.studentLearningProfile}</h1>
        <p className="text-sm text-muted-foreground">{messages.teacherProfileIntro}</p>
      </header>
      {profile.data ? <TeacherStudentProfile key={handle + locale} profile={profile.data} locale={locale} messages={messages} />
        : <StatusPanel message={profile.status === 403 ? messages.forbidden : messages.unavailable} />}
    </div>
  </Shell>;
}
