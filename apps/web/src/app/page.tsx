import Link from "next/link";
import { Shell, StatusPanel } from "@/components/shell";
import { WorkspaceHero } from "@/components/workspace-hero";
import { getApi, type Identity } from "@/lib/api";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function Home() {
  const messages = getMessages(await getLocale());
  const [health, user] = await Promise.all([
    getApi("/api/health"),
    getApi<Identity>("/api/auth/me"),
  ]);

  return (
    <Shell user={user.data} showAccountControls>
      <WorkspaceHero title={messages.subtitle} description={messages.intro} icon="layers" />
      {user.data && <Link className="w-fit text-sm text-primary underline" href="/ai-settings">{messages.aiSettings.title}</Link>}
      {health.status !== 200 && <StatusPanel message={messages.unavailable} retry={messages.retry} href="/" />}
    </Shell>
  );
}
