"use client";

import { useEffect, useMemo, useState } from "react";
import { PresentationSurface } from "../PresentationSurface";
import {
  PRESENTATION_CHANNEL,
  PRESENTATION_STORAGE_KEY,
  defaultPresentationState,
  parsePresentationState,
  type PresentationState,
} from "../presentation-state";
import { buildSongSequence, songById, songs } from "../worship-data";

export default function AudiencePage() {
  const [state, setState] = useState<PresentationState>(defaultPresentationState);
  const song = songById[state.songId] ?? songs[0];
  const sequence = useMemo(() => buildSongSequence(song), [song]);
  const frame = sequence[Math.min(state.frameIndex, sequence.length - 1)] ?? buildSongSequence(songs[0])[0];

  useEffect(() => {
    const saved = parsePresentationState(localStorage.getItem(PRESENTATION_STORAGE_KEY));
    const restoreTimer = window.setTimeout(() => {
      if (saved && songById[saved.songId]) setState(saved);
    }, 0);

    const channel = new BroadcastChannel(PRESENTATION_CHANNEL);
    channel.onmessage = (event: MessageEvent<PresentationState>) => setState(event.data);
    const onStorage = (event: StorageEvent) => {
      if (event.key !== PRESENTATION_STORAGE_KEY) return;
      const next = parsePresentationState(event.newValue);
      if (next) setState(next);
    };
    window.addEventListener("storage", onStorage);
    return () => {
      window.clearTimeout(restoreTimer);
      channel.close();
      window.removeEventListener("storage", onStorage);
    };
  }, []);

  return (
    <main className="audience-page">
      <PresentationSurface
        song={song}
        frame={frame}
        blackout={state.blackout}
        fontScale={state.fontScale}
      />
      <button className="audience-fullscreen" onClick={() => document.documentElement.requestFullscreen()}>
        Toàn màn hình
      </button>
    </main>
  );
}
