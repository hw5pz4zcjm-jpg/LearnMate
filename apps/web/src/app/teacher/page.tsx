import { redirect } from "next/navigation";
import { Shell, StatusPanel } from "@/components/shell";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function Teacher() {
  const [user, access] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<Identity>("/api/teacher/me"),
  ]);
  if (user.status === 401) redirect("/");
  const messages = getMessages(await getLocale());

  return (
    <Shell user={user.data}>
      <h1 className="text-3xl font-semibold tracking-tight">{messages.teacherDashboard}</h1>
      {access.status === 403 ? <StatusPanel message={messages.forbidden} />
        : !access.data ? <StatusPanel message={messages.unavailable} retry={messages.retry} href="/teacher" />
        : <p className="rounded-lg border border-border p-5">{messages.teacherIntro}</p>}
    </Shell>
  );
}
