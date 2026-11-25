"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import Link from "next/link";
import type { components } from "@/lib/api-schema";
import type { Locale, Messages } from "@/lib/i18n";
import { Button } from "./ui/button";

type Profile = components["schemas"]["KnowledgeProfile"];

export function KnowledgeProfile({ profile, messages, locale }: { profile: Profile; messages: Messages; locale: Locale }) {
  const router = useRouter();
  const [prefs, setPrefs] = useState(profile.preferences);
  const [pending, setPending] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState(false);
  async function save(event: FormEvent) {
    event.preventDefault();
    setPending(true); setSaved(false); setError(false);
    try {
      const response = await fetch("/api/students/me/preferences", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(prefs),
      });
      if (!response.ok) throw new Error();
      setPrefs(await response.json()); setSaved(true); router.refresh();
    } catch { setError(true); }
    finally { setPending(false); }
  }
  return <div className="grid gap-6">
    <form onSubmit={save} className="surface grid gap-5 p-5 sm:p-7">
      <h2 className="section-heading">{messages.learningPreferences}</h2>
      <div className="grid gap-5 sm:grid-cols-2">
        <div className="grid gap-2 text-sm"><label htmlFor="learning-goal">{messages.learningGoal}</label>
          <select id="learning-goal" value={prefs.goal} onChange={(e) => setPrefs({ ...prefs, goal: e.target.value as typeof prefs.goal })} className="rounded-xl border border-border bg-background p-3">
            {Object.entries(messages.learningGoals).map(([value, title]) => <option key={value} value={value}>{title}</option>)}
          </select>
        </div>
        <label className="grid gap-2 text-sm">{messages.learningMinutes}
          <input className="rounded-xl border border-border bg-background p-3" type="number" min={5} max={60}
            value={prefs.minutes} required onChange={(e) => setPrefs({ ...prefs, minutes: Number(e.target.value) })} />
        </label>
      </div>
      <label className="flex items-center gap-3 text-sm"><input type="checkbox" checked={prefs.allow_english} onChange={(e) => setPrefs({ ...prefs, allow_english: e.target.checked })} />{messages.allowEnglishQuestions}</label>
      <p className="text-xs leading-6 text-muted-foreground">{messages.preferenceScope}</p>
      <Button type="submit" disabled={pending}>{pending ? messages.savingAnswer : messages.saveLearningPreferences}</Button>
      {saved && <p role="status" className="text-sm text-primary">{messages.preferencesSaved}</p>}
      {error && <p role="alert" className="text-sm text-primary">{messages.unavailable}</p>}
    </form>
    <section className="surface grid gap-3 p-5 sm:p-7">
      <h2 className="section-heading">{messages.knowledgeEstimates}</h2>
      <p className="text-sm leading-7 text-muted-foreground">{messages.knowledgeAssumptions}</p>
      <p className="text-xs text-muted-foreground">{profile.parameter_version}</p>
    </section>
    {!profile.states.length ? <div className="surface grid gap-3 p-5">
      <p>{messages.noKnowledgeEvidence}</p><Link className="text-primary underline" href="/learn/preprocessing">{messages.returnToCoreCourse}</Link>
    </div> : <section className="grid gap-4 sm:grid-cols-2">
      {profile.states.map((state) => <article className="surface grid gap-4 p-5" key={state.skill}>
        <div className="flex flex-wrap justify-between gap-3">
          <h3 className="font-semibold">{(messages.openSkillTitles as Record<string, string>)[state.skill] ?? state.skill}</h3>
          <span className="text-xs text-muted-foreground">{messages.estimatedMastery}</span>
        </div>
        <strong className="text-3xl">{(state.mastery * 100).toFixed(1)}%</strong>
        <progress className="practice-progress" max={1} value={state.mastery} aria-label={messages.estimatedMastery} />
        <p className="text-sm leading-7 text-muted-foreground">
          {messages.independentEvidence} · {state.independent_correct}/{state.independent_count}<br />
          {messages.assistedPractice} · {state.assisted_count} · {messages.repeatedPractice} · {state.repeat_count}
        </p>
        <p className="text-xs leading-6 text-muted-foreground">{state.independent_count ? messages.evidenceLimited : messages.priorOnly}</p>
      </article>)}
    </section>}
    <p className="text-xs text-muted-foreground">{locale === "zh" ? "提示作答和重复题保留练习记录，但不计作新的独立掌握证据。" : "Hint-assisted and repeated items remain practice records, rather than new independent mastery evidence."}</p>
  </div>;
}
