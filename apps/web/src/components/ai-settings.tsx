"use client";

import { useState } from "react";
import type { components } from "@/lib/api-schema";
import type { Messages } from "@/lib/i18n";
import { Button } from "./ui/button";

type View = components["schemas"]["AISettingsView"];
type Mode = View["mode"];
type Provider = NonNullable<View["provider"]>;
type Result = components["schemas"]["TestResult"];
const providers = {
  openrouter: { model: "openrouter/free", keys: "https://openrouter.ai/keys" },
  doubao: { model: "doubao-seed-2-0-lite-260428", keys: "https://ark.volcengine.com/region:cn-beijing/apikey" },
} satisfies Record<Provider, { model: string; keys: string }>;
const arkManagement = "https://ark.volcengine.com/region:cn-beijing/openManagement";
const field = "min-w-0 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm";

export function AISettings({ initial, messages }: { initial: View; messages: Messages["aiSettings"] }) {
  const [active, setActive] = useState(initial);
  const [mode, setMode] = useState<Mode>(initial.mode);
  const [provider, setProvider] = useState<Provider>(initial.provider ?? "openrouter");
  const [model, setModel] = useState(initial.mode === "cloud" ? initial.model : providers.openrouter.model);
  const [safeTrial, setSafeTrial] = useState(false);
  const [apiKey, setApiKey] = useState("");
  const [test, setTest] = useState<Result | null>(null);
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState("");
  const activeLabel = active.provider ? messages.providers[active.provider]
    : active.mode === "configured" && !active.local_model ? messages.rules : messages[active.mode];
  const isDoubao = provider === "doubao";

  async function check() {
    setTest(null);
    setNotice("");
    setPending(true);
    try {
      const response = await fetch("/api/ai-settings/test", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          provider, model: model.trim(), api_key: apiKey.trim(), activate: true, safe_trial_confirmed: isDoubao && safeTrial,
        }),
        signal: AbortSignal.timeout(20000),
      });
      if (response.status === 422) {
        if (!isDoubao) { setNotice(messages.invalidInput); return; }
        const { detail } = await response.json();
        switch (detail) {
          case "ARK_INVALID_MODEL_ID": setNotice(messages.invalidArkModel); break;
          case "ARK_TRIAL_REQUIRED": setNotice(messages.arkTrialRequired); break;
          case "ARK_INVALID_KEY": setNotice(messages.invalidArkKey); break;
          default: setNotice(messages.invalidArkInput);
        }
        return;
      }
      if (response.status === 409) { setNotice(messages.testAgain); return; }
      if (!response.ok) throw new Error();
      const result: Result = await response.json();
      setTest(result);
      if (result.status === "ready") {
        setApiKey("");
        const current = await fetch("/api/ai-settings", { cache: "no-store", signal: AbortSignal.timeout(5000) });
        if (!current.ok) throw new Error();
        const applied: View = await current.json();
        setActive(applied);
        if (applied.mode === "cloud" && applied.provider === provider) {
          setModel(applied.model);
          setNotice(messages.cloudApplied);
        } else {
          setNotice(messages.testAgain);
        }
      }
    } catch { setNotice(messages.unavailable); }
    finally { setPending(false); }
  }

  async function apply() {
    setNotice("");
    setPending(true);
    try {
      const response = await fetch("/api/ai-settings", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode }), signal: AbortSignal.timeout(8000),
      });
      if (!response.ok) throw new Error();
      setActive(await response.json());
      setTest(null);
      setApiKey("");
      setNotice(messages.applied);
    } catch { setNotice(messages.unavailable); }
    finally { setPending(false); }
  }

  return <section className="surface grid min-w-0 gap-5 p-5 sm:p-7">
    <div className="grid gap-2">
      <h1 className="text-2xl font-semibold">{messages.title}</h1>
      <p className="text-sm text-muted-foreground">{messages.description}</p>
      <p className="break-all text-sm" data-testid="active-ai-mode">{messages.active} · {activeLabel}{active.model && " · " + active.model}</p>
    </div>
    <label className="grid gap-2 text-sm font-medium">
      {messages.mode}
      <select className={field} value={mode} disabled={pending} onChange={(event) => {
        setMode(event.target.value as Mode); setTest(null); setNotice(""); setApiKey(""); setSafeTrial(false);
      }}>
        <option value="configured">{messages.configured}</option>
        <option value="rules">{messages.rules}</option>
        <option value="cloud">{messages.cloud}</option>
      </select>
    </label>
    {mode === "configured" && !active.local_model && <p className="text-sm text-muted-foreground">{messages.noLocal}</p>}
    {mode === "cloud" && <div className="grid gap-4">
      <label className="grid gap-2 text-sm">
        {messages.provider}
        <select className={field} value={provider} disabled={pending} onChange={(event) => {
          const next = event.target.value as Provider;
          setProvider(next); setModel(providers[next].model); setApiKey(""); setSafeTrial(false); setTest(null); setNotice("");
        }}>
          <option value="openrouter">{messages.providers.openrouter}</option>
          <option value="doubao">{messages.providers.doubao}</option>
        </select>
      </label>
      <div className="flex flex-wrap gap-x-4 gap-y-2 text-sm">
        <a className="text-primary underline" href={providers[provider].keys} target="_blank" rel="noreferrer">{messages.getKey}</a>
        {isDoubao && <a className="text-primary underline" href={arkManagement} target="_blank" rel="noreferrer">{messages.arkManagement}</a>}
      </div>
      <label className="grid gap-2 text-sm">
        {messages.model}
        <input className={field} list={isDoubao ? "ark-text-models" : undefined} maxLength={160} value={model} disabled={pending}
          onChange={(event) => { setModel(event.target.value); setSafeTrial(false); setTest(null); setNotice(""); }} />
      </label>
      {isDoubao && <datalist id="ark-text-models">
        <option value={providers.doubao.model} />
        <option value="doubao-seed-2-1-lite-260915" />
      </datalist>}
      <p className="text-xs text-muted-foreground">{isDoubao ? messages.arkModelHint : messages.modelHint}</p>
      <label className="grid gap-2 text-sm">
        {messages.key}
        <input className={field} type="password" autoComplete="off" spellCheck={false} maxLength={512} value={apiKey}
          disabled={pending} onChange={(event) => { setApiKey(event.target.value); setTest(null); setNotice(""); }} />
      </label>
      {isDoubao && <div className="grid gap-2 rounded-lg border border-border p-3">
        <label className="flex items-start gap-2 text-sm">
          <input className="mt-1 shrink-0 accent-primary" type="checkbox" checked={safeTrial} disabled={pending}
            onChange={(event) => setSafeTrial(event.target.checked)} />
          {messages.arkTrialConfirm}
        </label>
        <p className="text-xs leading-5 text-muted-foreground">{messages.arkTrialHint}</p>
      </div>}
      <p className="text-sm leading-6 text-muted-foreground">{messages.privacy}</p>
    </div>}
    <div className="flex flex-wrap gap-3">
      {mode === "cloud"
        ? <Button type="button" disabled={pending || !apiKey.trim() || !model.trim() || (isDoubao && !safeTrial)} onClick={check}>{messages.test}</Button>
        : <Button type="button" disabled={pending} onClick={apply}>{messages.apply}</Button>}
    </div>
    <p className="break-words text-sm text-muted-foreground" role="status">
      {pending ? messages.working : notice || (test ? messages.results[test.status] + (test.model ? " · " + test.model : "") : "")}
    </p>
  </section>;
}
