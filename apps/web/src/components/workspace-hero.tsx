import { WorkspaceIcon, type WorkspaceIconName } from "./workspace-icon";

export function WorkspaceHero({ title, description, icon }: {
  title: string;
  description: string;
  icon: WorkspaceIconName;
}) {
  return (
    <header className="workspace-hero enter">
      <div className="hero-art" aria-hidden="true">
        <span className="hero-orbit hero-orbit-outer" />
        <span className="hero-orbit hero-orbit-inner" />
        <span className="hero-spark hero-spark-top" />
        <span className="hero-spark hero-spark-bottom" />
        <span className="hero-symbol"><WorkspaceIcon name={icon} size={44} /></span>
      </div>
      <div className="hero-copy">
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
    </header>
  );
}
