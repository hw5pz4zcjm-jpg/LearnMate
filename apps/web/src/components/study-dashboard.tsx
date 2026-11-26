import Link from "next/link";
import type { components } from "@/lib/api-schema";
import type { Messages } from "@/lib/i18n";
import { topics } from "@/lib/topics";
import { WorkspaceIcon } from "./workspace-icon";

type Home = components["schemas"]["StudyHome"];

export function StudyDashboard({ home, messages }: { home: Home; messages: Messages }) {
  const action = home.primary;
  const title = action.kind === "course_complete" ? messages.allModulesComplete
    : action.title === action.topic && action.topic ? messages[action.topic] : action.title;
  const progress = Math.round(100 * home.completed_modules / Math.max(1, home.total_modules));
  return <div className="grid gap-7">
    <div className="study-top-grid">
      <section className="surface study-focus enter" data-testid="study-primary">
        <p className="eyebrow">{messages.studyNextStep}</p>
        <div className="flex items-start gap-4"><span className="tile-icon"><WorkspaceIcon name={action.kind === "resume_practice" ? "grid" : "book"} size={25} /></span>
          <div className="grid gap-3"><p className="text-sm text-primary">{messages.studyActionLabels[action.kind]}</p><h2 className="text-2xl font-semibold leading-tight tracking-tight sm:text-3xl">{title}</h2></div>
        </div>
        <p className="max-w-xl text-sm leading-7 text-muted-foreground">{messages.studyActionNotes[action.kind]}</p>
        {action.total_questions != null && <div className="grid gap-2"><p className="text-xs text-muted-foreground">{messages.practiceCount} {action.completed_questions}/{action.total_questions}</p><progress className="practice-progress" max={action.total_questions} value={action.completed_questions ?? 0} aria-label={messages.practiceCount} /></div>}
        {action.minutes != null && <p className="text-xs text-muted-foreground">{messages.estimatedMinutes.replace("{count}", String(action.minutes))}</p>}
        <Link className="study-primary-button" href={action.url} data-testid="study-primary-link">{messages.studyActionButtons[action.kind]}<WorkspaceIcon name="arrow" size={18} /></Link>
      </section>
      <section className="surface grid content-between gap-5 p-5 sm:p-6" data-testid="study-course-progress">
        <div className="flex items-center justify-between gap-3"><h2 className="font-semibold">{messages.courseProgress}</h2><span className="text-xs text-muted-foreground">NLP</span></div>
        <div className="grid gap-3"><p><strong className="text-4xl tracking-tight">{home.completed_modules}</strong><span className="text-sm text-muted-foreground"> / {home.total_modules} {messages.modulesCompleted}</span></p><progress className="practice-progress" max={home.total_modules || 1} value={home.completed_modules} aria-label={messages.courseProgress} /><p className="text-xs text-muted-foreground">{progress}% · {messages.completedByReadingAndQuiz}</p></div>
        <dl className="grid grid-cols-2 gap-3 border-t border-border pt-4 text-sm"><div><dt className="text-xs text-muted-foreground">{messages.modulesRead}</dt><dd className="mt-1 text-xl font-semibold">{home.read_modules}</dd></div><div><dt className="text-xs text-muted-foreground">{messages.assessmentsPassed}</dt><dd className="mt-1 text-xl font-semibold">{home.passed_modules}</dd></div></dl>
        <Link href="/learning-profile" className="text-sm text-primary underline">{messages.knowledgeTitle} ↗</Link>
      </section>
    </div>
    <section className="grid gap-4" aria-label={messages.courseTopics}>
      <div className="flex flex-wrap items-end justify-between gap-3"><div className="grid gap-2"><h2 className="section-heading">{messages.learningPathTitle}</h2><p className="text-sm text-muted-foreground">{messages.learningPathNote}</p></div><Link className="text-sm text-primary underline" href="/question-bank">{messages.openBankTitle} ↗</Link></div>
      <div className="study-path-grid">{topics.map((topic, index) => {
        const modules = home.modules.filter((module) => module.topic === topic);
        const complete = modules.filter((module) => module.progress?.complete).length;
        return <article className="surface study-path-card" key={topic}>
          <div className="flex items-center justify-between gap-3"><span className="tile-icon"><WorkspaceIcon name={topic} size={22} /></span><span className="text-xs text-muted-foreground">{messages.pathStage} {index + 1}</span></div>
          <Link className="flex items-center justify-between gap-2 text-lg font-semibold" href={"/learn/" + topic} aria-label={messages[topic]}>{messages[topic]}<WorkspaceIcon name="arrow" size={17} /></Link>
          <div className="grid gap-2"><p className="text-xs text-muted-foreground">{complete}/{modules.length} {messages.modulesCompleted}</p><progress className="practice-progress" value={complete} max={modules.length || 1} aria-label={messages[topic]} /></div>
          <ol className="study-path-list">{modules.map((module) => {
            const state = module.progress;
            const status = state?.complete ? "complete" : state?.active_session_id ? "active" : state?.assessment_score != null && !state.passed ? "review" : state?.reading_done ? "quiz" : state?.passed ? "reading" : "new";
            return <li key={module.id}><Link className={"study-path-row " + (module.id === action.module_id ? "current" : "")} href={module.url} data-testid="study-module-link" aria-current={module.id === action.module_id ? "step" : undefined}><span className={"study-path-dot " + status} aria-hidden="true">{status === "complete" ? "✓" : ""}</span><span className="grid min-w-0 gap-1"><span className="text-sm leading-6">{module.title}</span><span className="text-xs text-muted-foreground">{messages.studyModuleStatuses[status]}</span></span></Link></li>;
          })}</ol>
        </article>;
      })}</div>
    </section>
    {home.latest_plan && <section className="surface grid gap-4 p-5 sm:p-6" aria-label={messages.savedLearningPlan}>
      <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="section-heading">{messages.savedLearningPlan}</h2><span className="module-badge">{home.latest_plan.source === "cloud_model" ? messages.cloudModelAdvice : home.latest_plan.source === "local_model" ? messages.localModelAdvice : messages.explicitRuleFallback}</span></div>
      <div className="grid gap-2"><h3 className="font-semibold">{messages.teachingActivities[home.latest_plan.action]}</h3><p className="text-sm leading-7 text-muted-foreground">{home.latest_plan.reason}</p></div>
      <div className="flex flex-wrap items-center justify-between gap-3"><span className="text-xs text-muted-foreground">{home.latest_plan.executed ? messages.planAlreadyUsed : messages.planReadyToReview}</span><Link href={home.latest_plan.url} className="text-sm text-primary underline">{messages.openSavedPlan} ↗</Link></div>
    </section>}
  </div>;
}
