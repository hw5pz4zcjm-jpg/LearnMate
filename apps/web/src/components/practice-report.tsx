"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { components } from "@/lib/api-schema";
import type { Locale, Messages } from "@/lib/i18n";
import { PersonalizedPlan } from "./personalized-plan";
import { RemediationCard } from "./remediation-card";
import { PracticeFeedback } from "./practice-feedback";
import { Button } from "./ui/button";

export type Report = components["schemas"]["SessionReview"];

export function PracticeReport({ report, messages, locale }: { report: Report; messages: Messages; locale: Locale }) {
  const router = useRouter();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState(false);
  const missed = report.review_question_ids.length;
  const summary = missed === 0 ? (report.hints ? messages.reportHelped : messages.reportIndependent)
    : report.correct === 0 ? messages.reportFoundation : messages.reportMixed;

  async function practice() {
    setPending(true);
    setError(false);
    try {
      const response = await fetch("/api/sessions/" + report.id + "/retry", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ locale }),
      });
      if (!response.ok) throw new Error();
      const session: components["schemas"]["PracticeSession"] = await response.json();
      router.push("/practice/" + session.id);
    } catch {
      setError(true);
      setPending(false);
    }
  }

  return (
    <div className="practice-report grid gap-6">
      <section className="surface report-hero enter">
        <div className="grid gap-3">
          <p className="text-xs font-medium tracking-widest text-primary">{messages.roundCompleted}</p>
          {report.module_title && <p className="text-sm font-medium">{report.module_title[locale]}</p>}
          <h2 className="text-2xl font-semibold tracking-tight">{summary}</h2>
          <p className="max-w-2xl text-sm leading-7 text-muted-foreground">{messages.reportScope}</p>
          {report.is_test && <p className="mode-pill w-fit">{messages.testPractice}</p>}
          {report.source === "public_course" && <p className="text-xs leading-6 text-muted-foreground">{messages.publicPracticeNote}</p>}
        </div>
        <div className="report-metrics">
          <div className="report-metric" data-testid="report-accuracy">
            <span>{messages.correctRate}</span><strong>{report.accuracy}%</strong>
            <small>{report.correct} / {report.total} {messages.questionsCorrect}</small>
          </div>
          <div className="report-metric"><span>{messages.averageScore}</span><strong>{report.average_score}</strong><small>/ 100</small></div>
          <div className="report-metric"><span>{messages.hintsUsed}</span><strong>{report.hints}</strong><small>{messages.hintsUnit}</small></div>
        </div>
      </section>

      <PersonalizedPlan report={report} locale={locale} messages={messages} />

      <section className="surface recommendation-card grid gap-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="grid gap-2">
            <h2 className="section-heading">{messages.recommendedPractice}</h2>
            <p className="max-w-xl text-sm leading-7 text-muted-foreground">
              {missed ? messages.targetedReviewNote : messages.repeatRoundNote}
            </p>
          </div>
          <Button variant="default" disabled={pending} onClick={practice}>
            {pending ? messages.practiceLoading : missed
              ? messages.practiceMissed.replace("{count}", String(missed)) : messages.practiceNewRound}
          </Button>
        </div>
        {missed > 0 && <ul className="grid gap-2 text-sm leading-6">
          {report.items.filter((item) => !item.result.correct).map((item) => (
            <li key={item.question_id} className="flex gap-2"><span className="text-primary">↗</span>{item.prompt[locale]}</li>
          ))}
        </ul>}
        {error && <p role="alert" className="text-sm text-primary">{messages.practiceUnavailable}</p>}
      </section>

      {report.items.some((item) => item.recommendation) && <section className="surface grid gap-4 p-5 sm:p-7">
        <h2 className="section-heading">{messages.ruleRecommendations}</h2>
        {report.items.filter((item) => item.recommendation).map((item) => <div className="grid gap-3" key={item.question_id}>
          <p className="text-xs leading-6 text-muted-foreground">{messages.basedOnMistake} · {item.prompt[locale]}</p>
          <RemediationCard recommendation={item.recommendation!} sessionId={report.id} questionId={item.question_id} locale={locale} messages={messages} />
        </div>)}
      </section>}

      <section className="surface p-5 sm:p-7">
        <h2 className="section-heading mb-5">{messages.conceptPerformance}</h2>
        <div className="grid gap-5">
          {report.concepts.map((concept) => (
            <div className="grid gap-2" key={concept.concept_id}>
              <div className="flex flex-wrap justify-between gap-2 text-sm">
                <span>{concept.label[locale]}</span><span className="text-muted-foreground">{concept.correct}/{concept.total} · {concept.average_score}/100</span>
              </div>
              <progress className="practice-progress" aria-label={concept.label[locale]} max={100} value={concept.average_score} />
            </div>
          ))}
        </div>
      </section>

      <section className="grid gap-3" aria-label={messages.questionReview}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="section-heading">{messages.questionReview}</h2>
          <span className="text-xs text-muted-foreground">{messages.expandReview}</span>
        </div>
        {report.items.map((item, index) => (
          <details className="surface question-review" data-testid="question-review" data-question-id={item.question_id} key={item.question_id}>
            <summary className="review-summary">
              <span className={item.result.correct ? "review-marker correct" : "review-marker"} aria-hidden="true">
                {item.result.correct ? "✓" : "!"}
              </span>
              <span className="min-w-0 flex-1">
                <span className="mb-1 block text-xs text-muted-foreground">{messages.questionNumber} {index + 1} · {item.result.score}/100</span>
                <span className="block text-sm font-medium leading-6">{item.prompt[locale]}</span>
              </span>
            </summary>
            <div className="review-body grid gap-4">
              <p className="text-sm leading-7"><span className="text-muted-foreground">{messages.yourAnswer} · </span>{item.answer[locale]}</p>
              {item.correct_answer && <p className="review-answer text-sm leading-7">
                <span className="font-medium">{messages.correctAnswer} · </span>{item.correct_answer[locale]}
              </p>}
              <PracticeFeedback result={item.result} messages={messages} locale={locale} />
              {item.learning_url && <Link className="text-sm text-primary underline" href={item.learning_url}>{messages.reviewLearningSection}</Link>}
            </div>
          </details>
        ))}
      </section>
      {report.next_module && report.next_module.id !== report.module_id && <Link className="surface p-5 text-sm text-primary" href={report.next_module.url}>
        {messages.nextLearningModule} · {report.next_module.title} ↗
      </Link>}
      <div className="flex flex-wrap gap-5 text-sm text-primary">
        <Link className="underline" href={report.learning_url ?? ("/learn/" + report.topic + "?view=" + (report.kind ?? "overview"))}>{report.learning_url ? messages.returnToModule : messages.backToCourse}</Link>
        <Link className="underline" href="/history">{messages.history}</Link>
      </div>
    </div>
  );
}
