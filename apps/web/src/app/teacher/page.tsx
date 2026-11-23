import { redirect } from "next/navigation";
import { Shell, StatusPanel } from "@/components/shell";
import { WorkspaceHero } from "@/components/workspace-hero";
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
    <Shell user={user.data} section={messages.teacherDashboard}>
      <WorkspaceHero title={messages.teacherDashboard} description={access.data ? messages.teacherIntro : ""} icon="grid" />
      {access.status === 403 ? <StatusPanel message={messages.forbidden} />
        : !access.data ? <StatusPanel message={messages.unavailable} retry={messages.retry} href="/teacher" />
        : null}
    </Shell>
  );
}
