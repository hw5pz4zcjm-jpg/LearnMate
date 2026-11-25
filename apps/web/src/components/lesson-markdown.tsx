import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";

export function LessonMarkdown({ content }: { content: string }) {
  return (
    <div className="lesson-prose">
      <Markdown skipHtml remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[[rehypeKatex, { trust: false, strict: "ignore" }]]} components={{
        h1: ({ children }) => <h3>{children}</h3>,
        h2: ({ children }) => <h3>{children}</h3>,
        h3: ({ children }) => <h4>{children}</h4>,
        a: ({ href, children }) => <a href={href} target={href?.startsWith("http") ? "_blank" : undefined}
          rel={href?.startsWith("http") ? "noreferrer noopener" : undefined}>{children}</a>,
        table: ({ children }) => <div className="lesson-table"><table>{children}</table></div>,
        img: ({ src, alt }) => typeof src === "string" ? <a href={src} target="_blank" rel="noreferrer noopener">{alt || "Illustration"}</a> : null,
      }}>{content}</Markdown>
    </div>
  );
}
