import { songs } from "./worship-data";

export const PRESENTATION_STORAGE_KEY = "worship-night-live-state-v1";
export const PRESENTATION_CHANNEL = "worship-night-live-channel-v1";

export interface PresentationState {
  songId: string;
  frameIndex: number;
  blackout: boolean;
  fontScale: number;
  updatedAt: number;
  autoWorshipEnabled?: boolean;
  followerMode?: "probabilistic_multi_hypothesis" | "legacy_reference" | "manual";
}

export const defaultPresentationState: PresentationState = {
  songId: songs[0].id,
  frameIndex: 0,
  blackout: false,
  fontScale: 1.16,
  updatedAt: 0,
  autoWorshipEnabled: false,
  followerMode: "manual",
};

export function parsePresentationState(value: string | null): PresentationState | null {
  if (!value) return null;
  try {
    const parsed = JSON.parse(value) as Partial<PresentationState>;
    if (!parsed.songId || typeof parsed.frameIndex !== "number") return null;
    return {
      songId: parsed.songId,
      frameIndex: Math.max(0, parsed.frameIndex),
      blackout: Boolean(parsed.blackout),
      fontScale:
        typeof parsed.fontScale === "number"
          ? Math.min(1.4, Math.max(0.84, parsed.fontScale))
          : 1.16,
      updatedAt: typeof parsed.updatedAt === "number" ? parsed.updatedAt : 0,
      autoWorshipEnabled: Boolean(parsed.autoWorshipEnabled),
      followerMode: parsed.followerMode || "manual",
    };
  } catch {
    return null;
  }
}
