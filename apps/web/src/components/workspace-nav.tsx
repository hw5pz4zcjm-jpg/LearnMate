"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { WorkspaceIcon, type WorkspaceIconName } from "./workspace-icon";

export type WorkspaceLink = { href: string; label: string; icon: WorkspaceIconName };

export function WorkspaceNav({ label, items }: { label: string; items: WorkspaceLink[] }) {
  const pathname = usePathname();

  return (
    <nav aria-label={label} className="workspace-nav">
      {items.map((item) => (
        <Link key={item.href} href={item.href} aria-current={pathname === item.href ? "page" : undefined}>
          <WorkspaceIcon name={item.icon} />
          <span>{item.label}</span>
        </Link>
      ))}
    </nav>
  );
}
