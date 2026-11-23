const paths = {
  home: "m3 10 9-7 9 7v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z M9 21v-7h6v7",
  grid: "M4 4h6v6H4z M14 4h6v6h-6z M4 14h6v6H4z M14 14h6v6h-6z",
  book: "M12 7c-3-3-6-3-9-2v14c3-1 6-1 9 2 3-3 6-3 9-2V5c-3-1-6-1-9 2z M12 7v14",
  layers: "m12 3 9 5-9 5-9-5z M3 12l9 5 9-5 M3 16l9 5 9-5",
  search: "M20 20l-4-4 M17 11a6 6 0 1 1-12 0 6 6 0 0 1 12 0z",
  arrow: "M5 12h14 M12 5l7 7-7 7",
  external: "M8 16 17 7 M8 7h9v9",
  preprocessing: "M5 7h14 M5 12h8 M5 17h6 M17 13v6 M14 16h6",
  classification: "M12 5v5 M6 15v-3h12v3 M4 15h4v4H4z M16 15h4v4h-4z M10 3h4v4h-4z",
  evaluation: "M4 19h16 M7 16v-4 M12 16V9 M17 16V5",
} as const;

export type WorkspaceIconName = keyof typeof paths;

export function WorkspaceIcon({ name, size = 18 }: { name: WorkspaceIconName; size?: number }) {
  return (
    <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24"
      fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
      <path d={paths[name]} />
    </svg>
  );
}
