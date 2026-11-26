"use client";

import { useState } from "react";
import type { components } from "@/lib/api-schema";
import type { Messages } from "@/lib/i18n";
import { Button } from "./ui/button";

type View = components["schemas"]["AISettingsView"];
type Mode = View["mode"];
type Result = components["schemas"]["TestResult"];
const freeRouter = "openrouter/free";
const field = "min-w-0 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm";

export function AISettings({ initial, messages }: { initial: View; messages: Messages["aiSettings"] }) {
  const [active, setActive] = useState(initial);
  const [mode, setMode] = useState<Mode>(initial.mode);
  const [model, setModel] = useState(initial.mode === "cloud" ? initial.model : freeRouter);
  const [apiKey, setApiKey] = useState("");
  const [test, setTest] = useState<Result | null>(null);
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState("");
  const activeLabel = active.mode === "configured" && !active.local_model ? messages.rules : messages[active.mode];

  async function check() {
    setTest(null);
    setNotice("");
    setPending(true);
    try {
      const response = await fetch("/api/ai-settings/test", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ provider: "openrouter", model: model.trim(), api_key: apiKey.trim(), activate: true }),
        signal: AbortSignal.timeout(20000),
      });
      if (response.status === 422) { setNotice(messages.invalidInput); return; }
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
        if (applied.mode === "cloud") {
          setModel(applied.model);
          setNotice(messages.cloudApplied);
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
        setMode(event.target.value as Mode); setTest(null); setNotice(""); setApiKey("");
      }}>
        <option value="configured">{messages.configured}</option>
        <option value="rules">{messages.rules}</option>
        <option value="cloud">{messages.cloud}</option>
      </select>
    </label>
    {mode === "configured" && !active.local_model && <p className="text-sm text-muted-foreground">{messages.noLocal}</p>}
    {mode === "cloud" && <div className="grid gap-4">
      <p className="text-sm">OpenRouter <a className="text-primary underline" href="https://openrouter.ai/keys" target="_blank" rel="noreferrer">{messages.getKey}</a></p>
      <label className="grid gap-2 text-sm">
        {messages.model}
        <input className={field} maxLength={160} value={model} disabled={pending}
          onChange={(event) => { setModel(event.target.value); setTest(null); setNotice(""); }} />
      </label>
      <p className="text-xs text-muted-foreground">{messages.modelHint}</p>
      <label className="grid gap-2 text-sm">
        {messages.key}
        <input className={field} type="password" autoComplete="off" spellCheck={false} maxLength={512} value={apiKey}
          disabled={pending} onChange={(event) => { setApiKey(event.target.value); setTest(null); setNotice(""); }} />
      </label>
      <p className="text-sm leading-6 text-muted-foreground">{messages.privacy}</p>
    </div>}
    <div className="flex flex-wrap gap-3">
      {mode === "cloud"
        ? <Button type="button" disabled={pending || !apiKey.trim() || !model.trim()} onClick={check}>{messages.test}</Button>
        : <Button type="button" disabled={pending} onClick={apply}>{messages.apply}</Button>}
    </div>
    <p className="break-words text-sm text-muted-foreground" role="status">
      {pending ? messages.working : notice || (test ? messages.results[test.status] + (test.model ? " · " + test.model : "") : "")}
    </p>
  </section>;
}
