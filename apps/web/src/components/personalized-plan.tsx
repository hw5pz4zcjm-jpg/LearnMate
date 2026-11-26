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
type PlanState = components["schemas"]["PlanState"];
type PlanModel = PlanState["next_model"];

async function readPlanState(url: string, signal?: AbortSignal): Promise<PlanState> {
  const response = await fetch(url + "/state", { signal, cache: "no-store" });
  if (!response.ok) throw new Error();
  return response.json();
}

export function PersonalizedPlan({ report, locale, messages }: { report: Report; locale: Locale; messages: Messages }) {
  const router = useRouter();
  const first = report.items.find((item) => !item.result.correct) ?? report.items[0];
  const [anchor, setAnchor] = useState(first?.question_id ?? "");
  const [reason, setReason] = useState("");
  const [plan, setPlan] = useState<Plan | null>(null);
  const [nextModel, setNextModel] = useState<PlanModel | null>(null);
  const [modeChanged, setModeChanged] = useState(false);
  const [pending, setPending] = useState(false);
  const [loading, setLoading] = useState(true);
  const [executing, setExecuting] = useState(false);
  const [error, setError] = useState(false);
  const [supplementOpen, setSupplementOpen] = useState(false);
  const [contextDismissed, setContextDismissed] = useState(false);
  const supplementInput = useRef<HTMLTextAreaElement>(null);
  const planUrl = "/api/sessions/" + report.id + "/learning-plan";
  useEffect(() => {
    const controller = new AbortController();
    readPlanState(planUrl, controller.signal)
      .then(({ next_model, saved_plan: saved }) => {
        setNextModel(next_model);
        if (saved) {
          const legacyClarification = saved.run.decision.action === "clarify" && !saved.run.recommendation_assessment;
          setPlan(legacyClarification ? null : saved); setAnchor(saved.question_id); setReason(saved.run.context.student_reason);
        }
      }).catch(() => { if (!controller.signal.aborted) setError(true); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [planUrl]);
  async function generate(retryModel = false) {
    if (pending || !anchor || !nextModel) return;
    setPending(true); setError(false); setModeChanged(false);
    try {
      const response = await fetch(planUrl, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question_id: anchor, student_reason: reason, locale, retry_model: retryModel, expected_model: nextModel }),
        signal: AbortSignal.timeout(process.env.NEXT_PUBLIC_LEARNMATE_RELEASE === "1" ? 145000 : 45000),
      });
      if (response.status === 409 && (await response.json()).detail === "PLAN_MODEL_CHANGED") {
        setNextModel((await readPlanState(planUrl, AbortSignal.timeout(8000))).next_model);
        setModeChanged(true);
        return;
      }
      if (!response.ok) throw new Error();
      setPlan(await response.json());
      setSupplementOpen(false); setContextDismissed(false);
    } catch { setError(true); }
    finally { setPending(false); }
  }
  async function execute() {
    if (!plan || executing) return;
    if (plan.run.decision.action === "clarify") { await generate(); return; }
    setExecuting(true); setError(false);
    try {
      const response = await fetch("/api/learning-plans/" + plan.id + "/execute", { method: "POST" });
      if (!response.ok) throw new Error();
      const result: components["schemas"]["Execution"] = await response.json();
      if (result.url) {
        const destination = new URL(result.url, window.location.origin);
        if (destination.pathname === window.location.pathname && destination.hash) {
          const target = document.getElementById(decodeURIComponent(destination.hash.slice(1)));
          if (target instanceof HTMLDetailsElement) target.open = true;
          window.location.hash = destination.hash;
          target?.scrollIntoView({ block: "start" });
        } else router.push(result.url);
      }
    } catch { setError(true); }
    finally { setExecuting(false); }
  }
  return <section id="personalized-plan" className="surface grid gap-5 border-primary/25 p-5 sm:p-7">
    <div className="flex flex-wrap justify-between gap-3"><h2 className="section-heading">{messages.personalizedNextStep}</h2><Link className="text-sm text-primary underline" href="/learning-profile">{messages.knowledgeTitle}</Link></div>
    <p className="text-sm leading-7 text-muted-foreground">{messages.planIntro}</p>
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
      <span className="break-all" data-testid="next-plan-mode">
        {messages.nextPlanMode} · {nextModel ? messages.planModes[nextModel.mode] : messages.planModeUnknown}
        {nextModel?.model && " · " + nextModel.model}
      </span>
      <Link className="text-primary underline" href={"/ai-settings?from=" + encodeURIComponent("/practice/" + report.id + "/results")}>{messages.aiSettings.title}</Link>
    </div>
    <label className="grid gap-2 text-sm">{messages.planAnchor}
      <select className="min-w-0 w-full rounded-xl border border-border bg-background p-3" value={anchor} disabled={pending || loading} onChange={(e) => { setAnchor(e.target.value); setPlan(null); setReason(""); setSupplementOpen(false); setContextDismissed(false); }}>
        {report.items.map((item, i) => <option key={item.question_id} value={item.question_id}>{i + 1}. {item.prompt[locale].slice(0, 70)}</option>)}
      </select>
    </label>
    <label className="grid gap-2 text-sm">{messages.studentReason}
      <textarea className="min-h-24 rounded-xl border border-border bg-background p-3 leading-7" maxLength={400} value={reason} disabled={pending || loading} onChange={(e) => setReason(e.target.value)} />
    </label>
    <Button disabled={pending || loading || !anchor || !nextModel} onClick={() => generate()}>{pending && nextModel ? messages.planGenerating[nextModel.mode] : messages.generateLearningPlan}</Button>
    {pending && <p role="status" className="text-xs text-muted-foreground">{messages.planWaitNote}</p>}
    {modeChanged && <p role="status" className="text-sm text-muted-foreground">{messages.planModeChanged}</p>}
    {plan && <div className="grid gap-4 rounded-xl border border-border p-4" data-testid="saved-learning-plan">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="text-xl font-semibold" data-testid="plan-action">{plan.run.decision.action === "review" && !plan.run.retrieval.lesson_url && plan.run.retrieval.answer_review_url ? messages.reviewCurrentExplanation : messages.teachingActivities[plan.run.decision.action]}</h3>
        <span className="module-badge" data-testid="plan-source">{plan.run.decision_source === "cloud_model" ? messages.cloudModelAdvice : plan.run.decision_source === "local_model" ? messages.localModelAdvice : messages.explicitRuleFallback}</span>
      </div>
      {nextModel && plan.run.model_mode !== nextModel.mode &&
        <p className="text-xs text-muted-foreground" data-testid="plan-prior-mode">{messages.planPriorMode}</p>}
      {plan.run.cloud_failure && <p className="text-sm text-muted-foreground" data-testid="plan-cloud-failure">
        {messages.aiSettings.results[plan.run.cloud_failure]}
      </p>}
      <p className="text-sm leading-7">{plan.run.decision.reason[locale]}</p>
      <div className="rounded-xl bg-muted/20 p-3 text-sm leading-7">
        <strong>{messages.possibleLearningIssue}</strong><p>{plan.run.decision.hypothesis[locale]}</p>
      </div>
      <div className="grid gap-2 text-xs leading-6 text-muted-foreground">
        <p>{messages.planCurrentScore} · {plan.run.context.score}/100 · {messages.hintsUsed} {plan.run.context.hints_used}</p>
        <p>{messages.planEvidenceSnapshot} · {plan.run.context.student.independent_correct}/{plan.run.context.student.independent_count}</p>
        <p>{messages.learningGoals[plan.run.context.preferences.goal]} · {plan.run.context.preferences.minutes} {messages.minutesUnit}</p>
      </div>
      {plan.target && <div className="grid gap-2">
        <p className="text-xs text-muted-foreground">{messages.nextPlannedQuestion} · {messages[plan.target.difficulty]} · {plan.target.language === "en" ? messages.englishOriginal : messages.bilingualQuestion}</p>
        <LessonMarkdown content={plan.target.prompt} />
      </div>}
      {plan.run.recommendation_assessment && <div className="grid gap-2 rounded-xl border border-border p-3 text-sm leading-7" data-testid="recommendation-assessment">
        <div className="flex flex-wrap justify-between gap-2"><strong>{messages.recommendationConfidence}</strong><span className="text-xs text-muted-foreground">{messages.recommendationLevels[plan.run.recommendation_assessment.confidence]}</span></div>
        <p className="text-sm text-muted-foreground">{plan.run.recommendation_assessment.reason[locale]}</p>
        <details className="text-xs text-muted-foreground"><summary className="cursor-pointer">{messages.recommendationMethod}</summary><p className="mt-2">{messages.recommendationProbabilityLimit}</p></details>
      </div>}
      <Button disabled={executing || pending} onClick={execute}>{executing ? messages.practiceLoading : plan.run.decision.action === "clarify" ? messages.recommendBeforeClarifying : messages.executeLearningPlan}</Button>
      {plan.run.degraded && !plan.retry_requested && plan.run.model_mode !== "DEMO" && <Button variant="outline" disabled={pending || executing} onClick={() => generate(true)}>{messages.retryLocalPlan}</Button>}
      <details className="text-xs leading-6">
        <summary className="cursor-pointer text-muted-foreground">{messages.planDecisionRecord}</summary>
        <div className="mt-3 grid gap-3">
          <p>{plan.run.decision_source !== "rule_fallback" ? plan.run.model_name : messages.explicitRuleFallback} · {plan.run.model_mode}</p>
          <p className="break-all text-muted-foreground">{plan.run.model_revision}</p>
          <p>{messages.estimatedMastery} · {(plan.run.context.student.mastery * 100).toFixed(1)}%</p>
          <p>{messages.knowledgeAssumptions}</p>
          <ol className="grid gap-1">{plan.run.trace.map((step) => <li key={step}>{(messages.planSteps as Record<string, string>)[step] ?? step}</li>)}</ol>
          {plan.run.retrieval.evidence.filter((e) => (plan.run.decision.evidence_ids ?? []).includes(e.id)).map((evidence) => <div key={evidence.id} className="grid gap-2 border-t border-border pt-3">
            <p className="whitespace-pre-wrap text-muted-foreground">{evidence.body}</p>
            <a className="text-primary underline" href={evidence.source_url} target="_blank" rel="noreferrer noopener">{evidence.title} · {evidence.locale === "en" ? "English" : "中文"} · {evidence.line_start}–{evidence.line_end}</a>
          </div>)}
        </div>
      </details>
      {plan.run.recommendation_assessment?.invite_more_context && !contextDismissed && <div className="grid gap-3 border-t border-border pt-4" data-testid="optional-plan-context">
        <p className="text-sm leading-7 text-muted-foreground">{messages.optionalContextNote}</p>
        {!supplementOpen ? <div className="flex flex-wrap gap-3"><Button variant="outline" disabled={pending || executing} onClick={() => { setSupplementOpen(true); setTimeout(() => supplementInput.current?.focus(), 0); }}>{messages.addOptionalContext}</Button><button className="text-xs text-muted-foreground underline" onClick={() => setContextDismissed(true)}>{messages.skipExtraContext}</button></div>
          : <div className="grid gap-3"><label htmlFor="plan-extra-reason" className="text-sm">{messages.extraStudentReason}</label><textarea id="plan-extra-reason" ref={supplementInput} className="min-h-24 rounded-xl border border-border bg-background p-3 text-sm leading-7" maxLength={400} value={reason} disabled={pending || executing} onChange={(e) => setReason(e.target.value)} /><Button variant="outline" disabled={pending || executing || !reason.trim() || reason === plan.run.context.student_reason} onClick={() => generate()}>{messages.replanWithExtraContext}</Button></div>}
      </div>}
    </div>}
    {error && <p role="alert" className="text-sm leading-7 text-primary">{messages.planUnavailable}</p>}
  </section>;
}
