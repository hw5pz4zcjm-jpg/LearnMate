"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import type { components } from "@/lib/api-schema";
import type { Locale, Messages } from "@/lib/i18n";
import { Button } from "./ui/button";
import { LessonMarkdown } from "./lesson-markdown";
import type { Report } from "./practice-report";

type Plan = components["schemas"]["SavedPlan"];

export function PersonalizedPlan({ report, locale, messages }: { report: Report; locale: Locale; messages: Messages }) {
  const router = useRouter();
  const first = report.items.find((item) => !item.result.correct) ?? report.items[0];
  const [anchor, setAnchor] = useState(first?.question_id ?? "");
  const [reason, setReason] = useState("");
  const [plan, setPlan] = useState<Plan | null>(null);
  const [pending, setPending] = useState(false);
  const [loading, setLoading] = useState(true);
  const [executing, setExecuting] = useState(false);
  const [error, setError] = useState(false);
  const reasonInput = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/sessions/" + report.id + "/learning-plan", { signal: controller.signal, cache: "no-store" })
      .then((response) => response.ok ? response.json() : null)
      .then((saved: Plan | null) => {
        if (saved) { setPlan(saved); setAnchor(saved.question_id); setReason(saved.run.context.student_reason); }
      }).catch(() => {}).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [report.id]);
  async function generate(retryModel = false) {
    if (pending || !anchor) return;
    setPending(true); setError(false);
    try {
      const response = await fetch("/api/sessions/" + report.id + "/learning-plan", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question_id: anchor, student_reason: reason, locale, retry_model: retryModel }),
        signal: AbortSignal.timeout(45000),
      });
      if (!response.ok) throw new Error();
      setPlan(await response.json());
    } catch { setError(true); }
    finally { setPending(false); }
  }
  async function execute() {
    if (!plan || executing) return;
    if (plan.run.decision.action === "clarify") { reasonInput.current?.focus(); return; }
    setExecuting(true); setError(false);
    try {
      const response = await fetch("/api/learning-plans/" + plan.id + "/execute", { method: "POST" });
      if (!response.ok) throw new Error();
      const result: components["schemas"]["Execution"] = await response.json();
      if (result.url) router.push(result.url);
    } catch { setError(true); }
    finally { setExecuting(false); }
  }
  return <section id="personalized-plan" className="surface grid gap-5 border-primary/25 p-5 sm:p-7">
    <div className="flex flex-wrap justify-between gap-3"><h2 className="section-heading">{messages.personalizedNextStep}</h2><Link className="text-sm text-primary underline" href="/learning-profile">{messages.knowledgeTitle}</Link></div>
    <p className="text-sm leading-7 text-muted-foreground">{messages.planIntro}</p>
    <label className="grid gap-2 text-sm">{messages.planAnchor}
      <select className="min-w-0 w-full rounded-xl border border-border bg-background p-3" value={anchor} disabled={pending || loading} onChange={(e) => { setAnchor(e.target.value); setPlan(null); setReason(""); }}>
        {report.items.map((item, i) => <option key={item.question_id} value={item.question_id}>{i + 1}. {item.prompt[locale].slice(0, 70)}</option>)}
      </select>
    </label>
    <label className="grid gap-2 text-sm">{messages.studentReason}
      <textarea ref={reasonInput} className="min-h-24 rounded-xl border border-border bg-background p-3 leading-7" maxLength={400} value={reason} disabled={pending || loading} onChange={(e) => setReason(e.target.value)} />
    </label>
    <Button disabled={pending || loading || !anchor} onClick={() => generate()}>{pending ? messages.planningLocally : messages.generateLearningPlan}</Button>
    {pending && <p role="status" className="text-xs text-muted-foreground">{messages.planWaitNote}</p>}
    {plan && <div className="grid gap-4 rounded-xl border border-border p-4" data-testid="saved-learning-plan">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="text-xl font-semibold" data-testid="plan-action">{messages.teachingActivities[plan.run.decision.action]}</h3>
        <span className="module-badge" data-testid="plan-source">{plan.run.decision_source === "local_model" ? messages.localModelAdvice : messages.explicitRuleFallback}</span>
      </div>
      <p className="text-sm leading-7">{plan.run.decision.reason[locale]}</p>
      <div className="rounded-xl bg-muted/20 p-3 text-sm leading-7">
        <strong>{messages.possibleLearningIssue}</strong><p>{plan.run.decision.hypothesis[locale]}</p>
      </div>
      <div className="grid gap-2 text-xs leading-6 text-muted-foreground">
        <p>{messages.planEvidenceSnapshot} · {plan.run.context.student.independent_correct}/{plan.run.context.student.independent_count} · {messages.estimatedMastery} {(plan.run.context.student.mastery * 100).toFixed(1)}%</p>
        <p>{messages.learningGoals[plan.run.context.preferences.goal]} · {plan.run.context.preferences.minutes} {messages.minutesUnit}</p>
      </div>
      {plan.target && <div className="grid gap-2">
        <p className="text-xs text-muted-foreground">{messages.nextPlannedQuestion} · {messages[plan.target.difficulty]} · {plan.target.language === "en" ? messages.englishOriginal : messages.bilingualQuestion}</p>
        <LessonMarkdown content={plan.target.prompt} />
      </div>}
      <Button disabled={executing} onClick={execute}>{executing ? messages.practiceLoading : plan.run.decision.action === "clarify" ? messages.clarifyAndReplan : messages.executeLearningPlan}</Button>
      {plan.run.degraded && !plan.retry_requested && <Button variant="outline" disabled={pending} onClick={() => generate(true)}>{messages.retryLocalPlan}</Button>}
      <details className="text-xs leading-6">
        <summary className="cursor-pointer text-muted-foreground">{messages.planDecisionRecord}</summary>
        <div className="mt-3 grid gap-3">
          <p>{plan.run.decision_source === "local_model" ? plan.run.model_name : messages.explicitRuleFallback} · {plan.run.model_mode}</p>
          <p className="break-all text-muted-foreground">{plan.run.model_revision}</p>
          <p>{messages.knowledgeAssumptions}</p>
          <ol className="grid gap-1">{plan.run.trace.map((step) => <li key={step}>{(messages.planSteps as Record<string, string>)[step] ?? step}</li>)}</ol>
          {plan.run.retrieval.evidence.filter((e) => (plan.run.decision.evidence_ids ?? []).includes(e.id)).map((evidence) => <div key={evidence.id} className="grid gap-2 border-t border-border pt-3">
            <p className="whitespace-pre-wrap text-muted-foreground">{evidence.body}</p>
            <a className="text-primary underline" href={evidence.source_url} target="_blank" rel="noreferrer noopener">{evidence.title} · {evidence.locale === "en" ? "English" : "中文"} · {evidence.line_start}–{evidence.line_end}</a>
          </div>)}
        </div>
      </details>
    </div>}
    {error && <p role="alert" className="text-sm leading-7 text-primary">{messages.planUnavailable}</p>}
  </section>;
}
