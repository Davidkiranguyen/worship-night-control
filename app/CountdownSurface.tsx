import type { CSSProperties } from "react";

interface CountdownSurfaceProps {
  remainingSeconds: number;
  running: boolean;
  completed: boolean;
  blackout?: boolean;
  preview?: boolean;
}

export function formatCountdown(seconds: number) {
  const safeSeconds = Math.max(0, Math.round(seconds));
  const hours = Math.floor(safeSeconds / 3600);
  const minutes = Math.floor((safeSeconds % 3600) / 60);
  const secs = safeSeconds % 60;
  if (hours > 0) {
    return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  }
  return `${String(minutes).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

export function CountdownSurface({
  remainingSeconds,
  running,
  completed,
  blackout = false,
  preview = false,
}: CountdownSurfaceProps) {
  const finalTen = running && remainingSeconds > 0 && remainingSeconds <= 10;
  const progressStyle = {
    "--countdown-progress": finalTen ? `${(10 - remainingSeconds) * 10}%` : "0%",
  } as CSSProperties;

  return (
    <div
      className={`countdown-surface${preview ? " is-preview" : ""}${blackout ? " is-blackout" : ""}${finalTen ? " is-final-ten" : ""}${completed ? " is-complete" : ""}${remainingSeconds >= 3600 ? " has-hours" : ""}`}
      style={progressStyle}
    >
      {!blackout && (
        <>
          <div className="countdown-background" />
          <div className="countdown-vignette" />
          <div className="countdown-rays" />
          <div className="countdown-orbit countdown-orbit-one" />
          <div className="countdown-orbit countdown-orbit-two" />
          <div className="countdown-particles" aria-hidden="true">
            {Array.from({ length: 18 }, (_, index) => (
              <i
                key={index}
                style={{
                  "--particle-left": `${2 + index * 5.55}%`,
                  "--particle-delay": `${index * -1.4}s`,
                } as CSSProperties}
              />
            ))}
          </div>
          <div className="countdown-copy">
            <p className="countdown-eyebrow"><span /> WORSHIP NIGHT <span /></p>
            {completed ? (
              <>
                <strong className="countdown-welcome">CHÀO MỪNG</strong>
                <p className="countdown-subtitle">CHÚNG TA CÙNG BẮT ĐẦU</p>
              </>
            ) : (
              <>
                <output className="countdown-time" aria-live="polite">
                  {formatCountdown(remainingSeconds)}
                </output>
                <p className="countdown-subtitle">
                  {running ? "CHƯƠNG TRÌNH SẮP BẮT ĐẦU" : "SẴN SÀNG CHO WORSHIP NIGHT"}
                </p>
              </>
            )}
          </div>
          <div className="countdown-footer">
            <span>EXPECTANT HEARTS</span>
            <i />
            <span>ONE VOICE · ONE NAME</span>
          </div>
        </>
      )}
    </div>
  );
}
