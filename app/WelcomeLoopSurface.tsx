import type { CSSProperties } from "react";
import { WELCOME_IMAGE_SECONDS, welcomeVisuals } from "./welcome-loop-data";

interface WelcomeLoopSurfaceProps {
  elapsedSeconds: number;
  playing: boolean;
  blackout?: boolean;
  preview?: boolean;
}

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value));
}

export function WelcomeLoopSurface({
  elapsedSeconds,
  playing,
  blackout = false,
  preview = false,
}: WelcomeLoopSurfaceProps) {
  const visualTime = Math.max(0, elapsedSeconds);
  const rawIndex = Math.floor(visualTime / WELCOME_IMAGE_SECONDS);
  const currentIndex = rawIndex % welcomeVisuals.length;
  const nextIndex = (currentIndex + 1) % welcomeVisuals.length;
  const phase = (visualTime % WELCOME_IMAGE_SECONDS) / WELCOME_IMAGE_SECONDS;
  const crossfade = clamp((phase - 0.72) / 0.28, 0, 1);
  const current = welcomeVisuals[currentIndex];
  const next = welcomeVisuals[nextIndex];

  const currentStyle = {
    "--welcome-image": `url("${current.src}")`,
    "--welcome-position": current.position ?? "center",
    "--welcome-scale": 1 + phase * 0.026,
    "--welcome-translate-x": `${(currentIndex % 2 === 0 ? -1 : 1) * phase * 0.55}%`,
    "--welcome-translate-y": `${-phase * 0.24}%`,
    opacity: 1 - crossfade,
  } as CSSProperties;

  const nextStyle = {
    "--welcome-image": `url("${next.src}")`,
    "--welcome-position": next.position ?? "center",
    "--welcome-scale": 1.006 + crossfade * 0.012,
    "--welcome-translate-x": `${(nextIndex % 2 === 0 ? -1 : 1) * (1 - crossfade) * 0.4}%`,
    "--welcome-translate-y": "0%",
    opacity: crossfade,
  } as CSSProperties;

  return (
    <div
      className={`welcome-loop-surface${preview ? " is-preview" : ""}${blackout ? " is-blackout" : ""}${playing ? " is-playing" : " is-paused"}${current.kind === "photo" ? " is-photo" : " is-art"}`}
      aria-label={`Welcome Loop EN2 Worship Night · ${current.label}`}
    >
      {!blackout && (
        <>
          <div className="welcome-visual-layer" style={currentStyle}>
            <div className="welcome-image-backdrop" />
            <div className="welcome-image-foreground" />
          </div>
          <div className="welcome-visual-layer" style={nextStyle}>
            <div className="welcome-image-backdrop" />
            <div className="welcome-image-foreground" />
          </div>
          <div className="welcome-loop-wash" />
          <div className="welcome-loop-grain" />
          <div className="welcome-loop-copy">
            <p>WELCOME TO</p>
            <h1>EN2 WORSHIP NIGHT</h1>
            <span>RẤT VUI ĐƯỢC CHÀO ĐÓN BẠN</span>
          </div>
          <div className="welcome-loop-footer">
            <span>{String(currentIndex + 1).padStart(2, "0")}</span>
            <div>
              {welcomeVisuals.map((visual, index) => (
                <i key={visual.src} className={index === currentIndex ? "is-active" : ""} />
              ))}
            </div>
            <strong>{playing ? "WELCOME LOOP · LIVE" : "WELCOME LOOP · PAUSED"}</strong>
          </div>
        </>
      )}
    </div>
  );
}
