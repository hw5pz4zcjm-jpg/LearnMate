import type { components } from "@/lib/api-schema";
import type { Locale, Messages } from "@/lib/i18n";
import { WorkspaceIcon } from "./workspace-icon";

export type Attempt = components["schemas"]["AttemptResult"];

export function PracticeFeedback({ result, messages, locale }: { result: Attempt; messages: Messages; locale: Locale }) {
  return (
    <div className="grid gap-5">
      <div className="flex flex-wrap items-center gap-3">
        <span className="mode-pill">{result.is_test ? messages.testPractice : result.mode}</span>
        <strong>{messages.diagnosis[result.error_label]} · {result.score}%</strong>
      </div>
      {result.degraded && <p className="text-sm text-muted-foreground">{messages.modelFallback}</p>}
      <p className="text-sm text-muted-foreground">
        {messages.nextStep} · {messages.actions[result.next_action]}
      </p>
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
      <section className="grid gap-2">
        <h3 className="font-semibold">{messages.evidenceResults}</h3>
        {!result.evidence.length ? <p className="text-sm text-muted-foreground">{messages.noEvidence}</p> : (
          <ul className="grid gap-2">
            {result.evidence.map((item) => (
              <li key={item.id} className="surface evidence-card">
                <p>{item.body}</p>
                <a href={item.source_url} target="_blank" rel="noreferrer">
                  <WorkspaceIcon name="external" size={16} />{item.title} · {item.line_start}–{item.line_end}
                </a>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
