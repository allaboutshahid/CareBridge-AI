import { Fragment } from "react";

/** Minimal renderer for the summary format: "## Heading", "- bullet", plain lines. */
export function SummaryView({ content }: { content: string }) {
  const blocks: JSX.Element[] = [];
  let bullets: string[] = [];
  const flush = (key: number) => {
    if (bullets.length) {
      blocks.push(
        <ul key={`ul${key}`} className="ml-5 list-disc space-y-1 text-sm leading-relaxed">
          {bullets.map((b, i) => <li key={i}>{b}</li>)}
        </ul>
      );
      bullets = [];
    }
  };
  content.split("\n").forEach((line, i) => {
    if (line.startsWith("## ")) {
      flush(i);
      blocks.push(<h3 key={i} className="mt-5 text-base font-semibold text-teal-300">{line.slice(3)}</h3>);
    } else if (line.startsWith("- ")) {
      bullets.push(line.slice(2));
    } else if (line.trim()) {
      flush(i);
      blocks.push(<p key={i} className="text-sm leading-relaxed">{line}</p>);
    }
  });
  flush(content.length);
  return <Fragment>{blocks}</Fragment>;
}
