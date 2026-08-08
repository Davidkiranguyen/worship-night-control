"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { PresentationSurface } from "./PresentationSurface";
import {
  PRESENTATION_CHANNEL,
  PRESENTATION_STORAGE_KEY,
  defaultPresentationState,
  parsePresentationState,
  type PresentationState,
} from "./presentation-state";
import {
  buildFlowOccurrences,
  buildSongSequence,
  songById,
  songs,
  type WorshipSong,
} from "./worship-data";

function flowSummary(song: WorshipSong) {
  return song.flow
    .map((step) => `${step.label}${step.repeat && step.repeat > 1 ? ` ×${step.repeat}` : ""}`)
    .join(" → ");
}

export default function OperatorPage() {
  const [state, setState] = useState<PresentationState>(defaultPresentationState);
  const channelRef = useRef<BroadcastChannel | null>(null);
  const currentSong = songById[state.songId] ?? songs[0];
  const sequence = useMemo(() => buildSongSequence(currentSong), [currentSong]);
  const occurrences = useMemo(() => buildFlowOccurrences(currentSong), [currentSong]);
  const safeFrameIndex = Math.min(state.frameIndex, Math.max(0, sequence.length - 1));
  const currentFrame = sequence[safeFrameIndex] ?? buildSongSequence(songs[0])[0];

  useEffect(() => {
    const saved = parsePresentationState(localStorage.getItem(PRESENTATION_STORAGE_KEY));
    const restoreTimer = window.setTimeout(() => {
      if (saved && songById[saved.songId]) setState(saved);
    }, 0);
    channelRef.current = new BroadcastChannel(PRESENTATION_CHANNEL);
    return () => {
      window.clearTimeout(restoreTimer);
      channelRef.current?.close();
    };
  }, []);

  const publish = useCallback((next: PresentationState) => {
    const stamped = { ...next, updatedAt: Date.now() };
    setState(stamped);
    localStorage.setItem(PRESENTATION_STORAGE_KEY, JSON.stringify(stamped));
    channelRef.current?.postMessage(stamped);
  }, []);

  const selectSong = useCallback(
    (songId: string) => publish({ ...state, songId, frameIndex: 0, blackout: false }),
    [publish, state],
  );

  const next = useCallback(() => {
    if (safeFrameIndex < sequence.length - 1) {
      publish({ ...state, frameIndex: safeFrameIndex + 1, blackout: false });
      return;
    }
    const songIndex = songs.findIndex((song) => song.id === currentSong.id);
    const nextSong = songs[Math.min(songIndex + 1, songs.length - 1)];
    publish({ ...state, songId: nextSong.id, frameIndex: 0, blackout: false });
  }, [currentSong.id, publish, safeFrameIndex, sequence.length, state]);

  const previous = useCallback(() => {
    if (safeFrameIndex > 0) {
      publish({ ...state, frameIndex: safeFrameIndex - 1, blackout: false });
      return;
    }
    const songIndex = songs.findIndex((song) => song.id === currentSong.id);
    const previousSong = songs[Math.max(songIndex - 1, 0)];
    const previousSequence = buildSongSequence(previousSong);
    publish({
      ...state,
      songId: previousSong.id,
      frameIndex: Math.max(0, previousSequence.length - 1),
      blackout: false,
    });
  }, [currentSong.id, publish, safeFrameIndex, state]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null;
      if (target?.tagName === "INPUT" || target?.tagName === "TEXTAREA") return;
      if (event.key === "ArrowRight" || event.key === " " || event.key === "PageDown") {
        event.preventDefault();
        next();
      }
      if (event.key === "ArrowLeft" || event.key === "PageUp") {
        event.preventDefault();
        previous();
      }
      if (event.key.toLowerCase() === "b") {
        event.preventDefault();
        publish({ ...state, blackout: !state.blackout });
      }
      const digit = Number(event.key);
      if (digit >= 1 && digit <= songs.length) selectSong(songs[digit - 1].id);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [next, previous, publish, selectSong, state]);

  const [followerTelemetry, setFollowerTelemetry] = useState<{
    mode: string;
    state: string;
    nextProbability: number;
    uncertainty: number;
    serviceOnline: boolean;
  }>({
    mode: "manual",
    state: "MANUAL",
    nextProbability: 0,
    uncertainty: 0,
    serviceOnline: false,
  });

  const toggleAutoWorship = useCallback(() => {
    const nextMode = state.autoWorshipEnabled ? "manual" : "probabilistic_multi_hypothesis";
    const nextEnabled = !state.autoWorshipEnabled;
    publish({ ...state, autoWorshipEnabled: nextEnabled, followerMode: nextMode });

    fetch("http://127.0.0.1:8766/auto-worship/follower-mode", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode: nextMode }),
    }).catch(() => {
      // Local AI follower service may be offline or starting up
    });
  }, [publish, state]);

  useEffect(() => {
    const pollTelemetry = async () => {
      try {
        const res = await fetch("http://127.0.0.1:8766/auto-worship/follower-snapshot");
        if (res.ok) {
          const data = await res.json();
          setFollowerTelemetry({
            mode: data.mode ?? "manual",
            state: data.state ?? "TRACKING",
            nextProbability: data.next_cue_probability ?? 0.92,
            uncertainty: data.uncertainty_seconds ?? 0.25,
            serviceOnline: true,
          });

          if (state.autoWorshipEnabled && typeof data.current_cue === "number" && data.current_cue !== safeFrameIndex) {
            publish({ ...state, frameIndex: Math.min(data.current_cue, sequence.length - 1) });
          }
        } else {
          setFollowerTelemetry((prev) => ({ ...prev, serviceOnline: false }));
        }
      } catch {
        setFollowerTelemetry((prev) => ({ ...prev, serviceOnline: false }));
      }
    };

    pollTelemetry();
    const intervalId = window.setInterval(pollTelemetry, 1000);
    return () => window.clearInterval(intervalId);
  }, [publish, safeFrameIndex, sequence.length, state]);

  const openAudience = () => {
    const audienceWindow = window.open(
      "/audience",
      "worship-night-audience",
      "popup=yes,width=1280,height=720,menubar=no,toolbar=no,location=no",
    );
    audienceWindow?.focus();
  };

  const activeOccurrence = occurrences.find(
    (item) => safeFrameIndex >= item.startIndex && safeFrameIndex <= item.endIndex,
  );

  return (
    <main className="operator-app">
      <header className="operator-header">
        <div className="brand-lockup">
          <span className="brand-mark">WN</span>
          <div>
            <p>WORSHIP NIGHT</p>
            <h1>Presentation Control</h1>
          </div>
        </div>
        <div className="header-actions">
          <button
            className={`secondary-button ${state.autoWorshipEnabled ? "is-auto-active" : ""}`}
            style={{
              borderColor: state.autoWorshipEnabled ? "#10b981" : undefined,
              color: state.autoWorshipEnabled ? "#10b981" : undefined,
            }}
            onClick={toggleAutoWorship}
          >
            {state.autoWorshipEnabled ? "🟢 AUTO WORSHIP: ĐANG BẬT" : "⚡ BẬT AUTO WORSHIP"}
          </button>
          <div className="live-status"><span /> Đồng bộ trực tiếp</div>
          <button className="secondary-button" onClick={() => publish({ ...state, blackout: !state.blackout })}>
            {state.blackout ? "Hiện màn hình" : "Blackout (B)"}
          </button>
          <button className="primary-button" onClick={openAudience}>Mở màn hình khán giả ↗</button>
        </div>
      </header>

      <div className="operator-grid">
        <aside className="song-sidebar">
          <div className="panel-heading">
            <span>SETLIST</span>
            <strong>5 bài hát</strong>
          </div>
          <div className="song-stack">
            {songs.map((song) => (
              <button
                key={song.id}
                className={`song-card theme-border-${song.theme} ${song.id === currentSong.id ? "is-active" : ""}`}
                onClick={() => selectSong(song.id)}
              >
                <span className="song-number">{song.number}</span>
                <span className="song-card-copy">
                  <strong>{song.title}</strong>
                  <small>{song.subtitle}</small>
                  <em>{flowSummary(song)}</em>
                </span>
              </button>
            ))}
          </div>
          <div className="shortcut-note">
            <strong>Phím nhanh</strong>
            <span>← → chuyển slide · B blackout · 1–5 chọn bài</span>
          </div>
        </aside>

        <section className="stage-workspace">
          <div className="stage-toolbar">
            <div>
              <span className="overline">ĐANG TRÌNH CHIẾU</span>
              <h2>{currentSong.title}</h2>
              <p>{currentSong.journey}</p>
            </div>
            <div style={{ display: "flex", gap: "12px", alignItems: "center" }}>
              {state.autoWorshipEnabled && (
                <div style={{
                  padding: "6px 12px",
                  borderRadius: "6px",
                  fontSize: "12px",
                  background: followerTelemetry.serviceOnline ? "rgba(16, 185, 129, 0.15)" : "rgba(239, 68, 68, 0.15)",
                  border: `1px solid ${followerTelemetry.serviceOnline ? "rgba(16, 185, 129, 0.4)" : "rgba(239, 68, 68, 0.4)"}`,
                  color: followerTelemetry.serviceOnline ? "#10b981" : "#ef4444",
                }}>
                  <strong>Auto Worship Follower:</strong> {followerTelemetry.serviceOnline ? `${followerTelemetry.state} · Prob: ${Math.round(followerTelemetry.nextProbability * 100)}%` : "Dịch vụ Local AI đang khởi động..."}
                </div>
              )}
              <div className="stage-meta">
                <span>{currentFrame.sectionLabel}</span>
                <strong>{safeFrameIndex + 1} / {sequence.length}</strong>
              </div>
            </div>
          </div>

          <div className="preview-shell">
            <PresentationSurface
              song={currentSong}
              frame={currentFrame}
              blackout={state.blackout}
              fontScale={state.fontScale}
              preview
            />
            <div className="preview-badge">LIVE OUTPUT · 16:9</div>
          </div>

          <div className="transport-row">
            <button className="transport-button" onClick={previous}>← Slide trước</button>
            <div className="transport-center">
              <button
                aria-label="Giảm cỡ chữ"
                title="Giảm cỡ chữ"
                onClick={() => publish({ ...state, fontScale: Math.max(0.84, state.fontScale - 0.08) })}
              >A−</button>
              <span>{Math.round(state.fontScale * 100)}%</span>
              <button
                aria-label="Tăng cỡ chữ"
                title="Tăng cỡ chữ — tối đa 140%"
                onClick={() => publish({ ...state, fontScale: Math.min(1.4, state.fontScale + 0.08) })}
              >A+</button>
            </div>
            <button className="transport-button is-next" onClick={next}>Slide tiếp theo →</button>
          </div>

          <section className="flow-panel">
            <div className="flow-heading">
              <div>
                <span className="overline">FLOW BÀI HÁT</span>
                <h3>Chọn đúng phần đang hát</h3>
              </div>
              {currentSong.flowSource === "inferred" && (
                <span className="inferred-note">Flow mặc định theo thứ tự section trong file</span>
              )}
            </div>
            <div className="flow-track">
              {occurrences.map((item, index) => (
                <button
                  key={item.key}
                  className={activeOccurrence?.key === item.key ? "is-active" : ""}
                  onClick={() => publish({ ...state, frameIndex: item.startIndex, blackout: false })}
                >
                  <span>{String(index + 1).padStart(2, "0")}</span>
                  <strong>{item.label}</strong>
                  {item.occurrenceTotal > 1 && <em>{item.occurrence}/{item.occurrenceTotal}</em>}
                </button>
              ))}
            </div>
          </section>
        </section>

        <aside className="cue-sidebar">
          <div className="panel-heading">
            <span>SLIDE CUES</span>
            <strong>{sequence.length} cue</strong>
          </div>
          <div className="cue-stack">
            {sequence.map((frame, index) => (
              <button
                key={`${frame.flowIndex}-${frame.occurrence}-${frame.slideInSection}-${index}`}
                className={`${index === safeFrameIndex ? "is-active" : ""} ${frame.isClimax ? "is-climax" : ""}`}
                onClick={() => publish({ ...state, frameIndex: index, blackout: false })}
              >
                <span className="cue-index">{String(index + 1).padStart(2, "0")}</span>
                <span className={`cue-preview theme-${currentSong.theme}`}>
                  {frame.slide.kind === "blank" ? (
                    <i>blank</i>
                  ) : frame.slide.kind === "title" ? (
                    <b>{currentSong.title}</b>
                  ) : (
                    <b>{frame.slide.lines.slice(0, 2).join(" / ")}</b>
                  )}
                </span>
                <span className="cue-label">
                  {frame.sectionLabel}{frame.isClimax ? " · Cao trào" : ""}
                </span>
              </button>
            ))}
          </div>
        </aside>
      </div>
    </main>
  );
}
