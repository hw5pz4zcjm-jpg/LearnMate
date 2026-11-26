import { AISettings } from "@/components/ai-settings";
import { Shell, StatusPanel } from "@/components/shell";
import { getApi, type Identity } from "@/lib/api";
import type { components } from "@/lib/api-schema";
import { getLocale, getMessages } from "@/lib/i18n";

export default async function AISettingsPage() {
  const messages = getMessages(await getLocale());
  const [user, settings] = await Promise.all([
    getApi<Identity>("/api/auth/me"),
    getApi<components["schemas"]["AISettingsView"]>("/api/ai-settings"),
  ]);
  return <Shell user={user.data} section={messages.aiSettings.title}>
    {settings.data
      ? <AISettings initial={settings.data} messages={messages.aiSettings} />
      : <StatusPanel message={user.data ? messages.unavailable : messages.aiSettings.signIn}
          retry={messages.home} href="/" />}
  </Shell>;
}
