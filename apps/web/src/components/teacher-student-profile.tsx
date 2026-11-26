"use client";

import Link from "next/link";
import { useState } from "react";
import type { components } from "@/lib/api-schema";
import type { Locale, Messages } from "@/lib/i18n";
import { Button } from "./ui/button";
import { LessonMarkdown } from "./lesson-markdown";

type Profile = components["schemas"]["TeacherStudentProfile"];
type Insight = components["schemas"]["TeacherInsight"];

export function TeacherStudentProfile({ profile, locale, messages }: { profile: Profile; locale: Locale; messages: Messages }) {
  const [insight, setInsight] = useState<Insight | null>(profile.insight ?? null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState(false);
  const focus = profile.skills.filter((item) => item.needs_attention);
  const independent = profile.skills.reduce((n, item) => n + item.state.independent_count, 0);
  const title = (skill: string) => (messages.openSkillTitles as Record<string, string>)[skill] ?? skill;
  const visibleEvidence = new Set(profile.skills.flatMap((item) => item.evidence.map((entry) => entry.id)));
  async function generate() {
    setPending(true); setError(false);
    try {
      const response = await fetch("/api/teacher/students/" + encodeURIComponent(profile.handle) + "/insight", {
        method: "POST", signal: AbortSignal.timeout(process.env.NEXT_PUBLIC_LEARNMATE_RELEASE === "1" ? 145000 : 45000),
      });
      if (!response.ok) throw new Error();
      setInsight(await response.json());
    } catch { setError(true); }
    finally { setPending(false); }
  }
  return <div className="grid gap-6">
    <section className="surface grid gap-4 p-5 sm:p-7" aria-label={messages.learningPreferences}>
      <div className="flex flex-wrap gap-3 text-sm">
        <span className="module-badge">{messages.learningGoals[profile.preferences.goal]}</span>
        <span className="module-badge">{profile.preferences.minutes} {messages.minutesUnit}</span>
        <span className="module-badge">{profile.preferences.allow_english ? messages.allowEnglishQuestions : messages.bilingualOnly}</span>
      </div>
      <div className="grid grid-cols-2 gap-5">
        <p className="grid gap-1"><span className="text-xs text-muted-foreground">{messages.independentAttempts}</span><strong className="text-3xl">{independent}</strong></p>
        <p className="grid gap-1"><span className="text-xs text-muted-foreground">{messages.prioritySkills}</span><strong className="text-3xl">{focus.length}</strong></p>
      </div>
    </section>

    <section className="surface grid gap-4 p-5 sm:p-7" aria-label={messages.prioritySkills}>
      <h2 className="section-heading">{messages.prioritySkills}</h2>
      {!independent ? <p className="text-sm leading-7 text-muted-foreground">{messages.teacherNoEvidence}</p>
        : !focus.length ? <p className="text-sm leading-7 text-muted-foreground">{messages.teacherNoConcerns}</p>
        : <div className="grid gap-3 sm:grid-cols-2">{focus.map((item) => <a href={"#skill-" + item.state.skill} key={item.state.skill} className="rounded-xl border border-primary/20 p-4 transition-colors hover:bg-primary/5">
          <strong className="text-sm">{title(item.state.skill)}</strong>
          <p className="mt-2 text-xs leading-6 text-muted-foreground">{messages.recentIndependent} · {item.recent_correct}/{item.recent_total} {messages.questionsCorrect}</p>
          <p className="text-xs text-primary">{item.mistakes.length ? messages.recentMistakesFound : messages.needsMorePractice} ↗</p>
        </a>)}</div>}
    </section>

    <section className="surface grid gap-4 p-5 sm:p-7" aria-label={messages.teachingGuidance}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="section-heading">{messages.teachingGuidance}</h2>
        {insight && <span className="module-badge" data-testid="teacher-insight-source">{insight.source === "cloud_model" ? messages.cloudModelAdvice : insight.source === "local_model" ? messages.localModelAdvice : messages.recordBasedSummary}</span>}
      </div>
      <p className="text-sm leading-7 text-muted-foreground">{messages.teacherGuidanceIntro}</p>
      {insight?.stale && <p role="status" className="text-sm text-primary">{messages.teacherInsightStale}</p>}
      <Button disabled={pending || !focus.length} onClick={generate}>{pending ? messages.generatingTeacherGuidance : insight?.stale ? messages.updateTeacherGuidance : messages.generateTeacherGuidance}</Button>
      {error && <p role="alert" className="text-sm text-primary">{messages.teacherGuidanceUnavailable}</p>}
      {insight?.cloud_failure && <p className="text-sm text-muted-foreground">{messages.aiSettings.results[insight.cloud_failure]}</p>}
      {insight && <div className="grid gap-4" data-testid="teacher-insight">
        <p className="text-sm leading-7">{insight.advice.summary[locale]}</p>
        {insight.advice.recommendations.map((item) => <article key={item.skill} className="grid gap-3 rounded-xl border border-border p-4">
          <h3 className="font-semibold">{title(item.skill)}</h3>
          <p className="text-sm leading-7 text-muted-foreground">{item.reason[locale]}</p>
          <ol className="list-decimal space-y-2 pl-5 text-sm leading-7">{item.steps.map((step, i) => <li key={i}>{step[locale]}</li>)}</ol>
          <div className="flex flex-wrap gap-3">{item.evidence_ids.map((id, i) => <a key={id + i} className="text-sm text-primary underline"
            href={visibleEvidence.has(id) ? "#evidence-" + id : "#skill-" + item.skill}
            onClick={() => { const target = document.getElementById("evidence-" + id); if (target instanceof HTMLDetailsElement) target.open = true; }}>
            {messages.viewLearningEvidence} {i + 1} ↗</a>)}</div>
        </article>)}
        <details className="text-xs leading-6 text-muted-foreground"><summary className="cursor-pointer">{messages.guidanceDetails}</summary>
          <p className="mt-2">{insight.model_name} · {new Date(insight.created_at).toLocaleString(locale === "zh" ? "zh-CN" : "en", { timeZone: "Asia/Shanghai" })}</p>
          <p className="break-all">{insight.model_revision}</p>
          <p>{messages.teacherGuidanceMethod}</p>
        </details>
      </div>}
    </section>

    <section className="grid gap-4" aria-label={messages.studentKnowledgeDetails}>
      <h2 className="section-heading">{messages.studentKnowledgeDetails}</h2>
      {profile.skills.map((item) => <article className="surface scroll-mt-6 grid gap-4 p-5 sm:p-7" key={item.state.skill} id={"skill-" + item.state.skill}>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="font-semibold">{title(item.state.skill)}</h3>
          <span className="text-sm text-muted-foreground">{messages.estimatedMastery} · {(item.state.mastery * 100).toFixed(1)}%</span>
        </div>
        <progress className="practice-progress" max={1} value={item.state.mastery} aria-label={title(item.state.skill)} />
        <p className="text-xs leading-6 text-muted-foreground">{messages.independentEvidence} · {item.state.independent_correct}/{item.state.independent_count}<br />{messages.assistedPractice} · {item.state.assisted_count} · {messages.repeatedPractice} · {item.state.repeat_count}</p>
        {item.evidence.map((mistake) => <details key={mistake.id} id={"evidence-" + mistake.id} className="rounded-xl border border-border p-4">
          <summary className="cursor-pointer text-sm leading-7">{mistake.correct ? messages.correctRecordedAnswer : messages.recentMistake} · {mistake.prompt[locale].slice(0, 160)}{mistake.prompt[locale].length > 160 ? "…" : ""}</summary>
          <div className="mt-3 grid gap-3 text-sm leading-7"><LessonMarkdown content={mistake.prompt[locale]} /><p>{messages.yourAnswer} · {mistake.answer[locale]}</p>
            {mistake.correct_explanation && <div className="grid gap-2"><p className="font-medium">{messages.answerExplanation}</p><LessonMarkdown content={mistake.correct_explanation[locale]} /></div>}
            {!mistake.correct && mistake.explanation && <div className="grid gap-2"><p className="text-xs text-muted-foreground">{messages.selectedOptionExplanation}</p><LessonMarkdown content={mistake.explanation[locale]} /></div>}
          </div>
        </details>)}
        {item.lesson_url && <Link className="text-sm text-primary underline" href={item.lesson_url}>{messages.reviewLearningSection} · {item.lesson_title?.[locale]}</Link>}
      </article>)}
      <details className="text-xs leading-6 text-muted-foreground"><summary className="cursor-pointer">{messages.knowledgeMethod}</summary><p className="mt-2">{messages.teacherProfileMethod}</p><p>{messages.knowledgeAssumptions}</p></details>
    </section>
  </div>;
}
