import type { CSSProperties } from "react";
import type { SequenceFrame, WorshipSong } from "./worship-data";

interface PresentationSurfaceProps {
  song: WorshipSong;
  frame: SequenceFrame;
  blackout?: boolean;
  fontScale?: number;
  preview?: boolean;
}

export function PresentationSurface({
  song,
  frame,
  blackout = false,
  fontScale = 1,
  preview = false,
}: PresentationSurfaceProps) {
  const { slide } = frame;
  const longestPrimaryLine = Math.max(...slide.lines.map((line) => line.length), 0);
  const fittedFontCqw = Math.min(7.6, 130 / Math.max(longestPrimaryLine, 12));
  const style = {
    "--font-scale": fontScale,
    "--title-font-scale": Math.min(fontScale, 1.16),
    "--fit-font-cqw": `${fittedFontCqw}cqw`,
  } as CSSProperties;
  const lyricDensity =
    longestPrimaryLine > 31 ? "lyrics-long" : longestPrimaryLine > 23 ? "lyrics-medium" : "lyrics-short";

  return (
    <div
      className={`presentation-surface theme-${song.theme} ${preview ? "is-preview" : ""} ${
        blackout ? "is-blackout" : ""
      } ${frame.isClimax ? "is-climax" : ""}`}
      style={style}
    >
      {!blackout && frame.isClimax && <div className="climax-backdrop" />}
      <div className="aurora aurora-one" />
      <div className="aurora aurora-two" />
      <div className="ambient-grain" />

      {!blackout && slide.kind === "title" && (
        <div className="title-frame">
          <p className="title-eyebrow">WORSHIP NIGHT</p>
          <div className="gold-rule" />
          <h1>{song.title}</h1>
          <p>{song.subtitle}</p>
        </div>
      )}

      {!blackout && slide.kind === "lyrics" && (
        <div className={`lyrics-frame lines-${slide.lines.length} ${lyricDensity}`}>
          {slide.lines.map((line, index) => (
            <p key={`${line}-${index}`}>{line}</p>
          ))}
        </div>
      )}

      {!blackout && slide.kind === "bilingual" && (
        <div className="bilingual-frame">
          <div className="primary-lyrics">
            {slide.lines.map((line, index) => (
              <p key={`${line}-${index}`}>{line}</p>
            ))}
          </div>
          <div className="translation-rule" />
          <div className="secondary-lyrics">
            {slide.secondaryLines?.map((line, index) => (
              <p key={`${line}-${index}`}>{line}</p>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
