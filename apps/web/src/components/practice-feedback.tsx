import type { components } from "@/lib/api-schema";
import type { Locale, Messages } from "@/lib/i18n";
import { WorkspaceIcon } from "./workspace-icon";

export type Attempt = components["schemas"]["AttemptResult"];

export function PracticeFeedback({ result, messages, locale }: { result: Attempt; messages: Messages; locale: Locale }) {
  return (
    <div className="grid gap-5">
      <div className="flex flex-wrap items-center gap-3">
        <span className="mode-pill">{result.is_test ? messages.testPractice
          : result.source === "public_course" ? messages.publicCoursePractice : messages.reviewed}</span>
        <strong>{messages.diagnosis[result.error_label]} · {result.score}%</strong>
      </div>
      <p className="text-xs text-muted-foreground">
        {result.correct_option ? messages.fixedAnswerScoring : result.mode === "DEMO" ? messages.ruleScoring : result.mode}
      </p>
      {result.degraded && <p className="text-sm text-muted-foreground">{messages.modelFallback}</p>}
      {result.explanation ? <section className="grid gap-2">
        <h3 className="font-semibold">{messages.answerExplanation}</h3>
        <p className="text-sm leading-7">{result.explanation[locale]}</p>
        {!result.correct && result.selected_explanation && result.selected_explanation[locale] !== result.explanation[locale] && (
          <div className="practice-hint mt-1">
            <p className="mb-1 text-xs font-medium">{messages.selectedOptionExplanation}</p>
            <p className="text-sm leading-7">{result.selected_explanation[locale]}</p>
          </div>
        )}
      </section> : <p className="text-sm text-muted-foreground">{messages.noSpecificExplanation}</p>}
      {result.criteria.length > 0 && (
        <section className="grid gap-2">
          <h3 className="font-semibold">{messages.rubric}</h3>
          <ul className="grid gap-2 text-sm">
            {result.criteria.map((item, index) => (
              <li key={index}>{item.met ? messages.criterionMet : messages.criterionMissing} · {item.text[locale]}</li>
            ))}
          </ul>
        </section>
      )}
      <details className="grid gap-2">
        <summary className="cursor-pointer text-sm text-muted-foreground">{messages.supportingSources}</summary>
        {!result.evidence.length ? <p className="mt-3 text-sm text-muted-foreground">{messages.noDirectEvidence}</p> : (
          <ul className="mt-3 grid gap-2">
            {result.evidence.map((item) => (
              <li key={item.id} className="surface evidence-card">
                <p>{item.body}</p>
                <a href={item.source_url} target="_blank" rel="noreferrer">
                  <WorkspaceIcon name="external" size={16} />{messages.source} · {item.locale === "en" ? "English" : "中文"} · {item.title} · {item.line_start}–{item.line_end}
                </a>
              </li>
            ))}
          </ul>
        )}
      </details>
    </div>
  );
}
