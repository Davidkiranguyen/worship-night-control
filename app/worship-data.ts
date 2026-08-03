import rawSongs from "./worship-data.json";

export type SlideKind = "lyrics" | "bilingual" | "title" | "blank";
export type ThemeName = "sapphire" | "amber" | "violet" | "crimson" | "emerald";

export interface LyricSlide {
  kind: SlideKind;
  lines: string[];
  secondaryLines?: string[];
}

export interface SongSection {
  id: string;
  label: string;
  slides: LyricSlide[];
}

export interface FlowStep {
  sectionId: string;
  label: string;
  repeat?: number;
  climax?: {
    occurrence?: number;
    slide: number;
  };
}

export interface WorshipSong {
  id: string;
  number: string;
  title: string;
  subtitle: string;
  journey: string;
  theme: ThemeName;
  flowSource: "provided" | "inferred";
  sections: SongSection[];
  flow: FlowStep[];
}

export interface SequenceFrame {
  slide: LyricSlide;
  sectionId: string;
  sectionLabel: string;
  flowIndex: number;
  occurrence: number;
  occurrenceTotal: number;
  slideInSection: number;
  slidesInSection: number;
  isClimax: boolean;
}

export interface FlowOccurrence {
  key: string;
  label: string;
  sectionId: string;
  flowIndex: number;
  occurrence: number;
  occurrenceTotal: number;
  startIndex: number;
  endIndex: number;
}

export const songs = rawSongs as WorshipSong[];

export function buildSongSequence(song: WorshipSong): SequenceFrame[] {
  const frames: SequenceFrame[] = [];

  song.flow.forEach((step, flowIndex) => {
    const section = song.sections.find((item) => item.id === step.sectionId);
    if (!section) return;
    const repeat = step.repeat ?? 1;

    for (let occurrence = 1; occurrence <= repeat; occurrence += 1) {
      section.slides.forEach((slide, slideInSection) => {
        frames.push({
          slide,
          sectionId: section.id,
          sectionLabel: step.label,
          flowIndex,
          occurrence,
          occurrenceTotal: repeat,
          slideInSection,
          slidesInSection: section.slides.length,
          isClimax:
            (step.climax?.occurrence ?? 1) === occurrence &&
            step.climax?.slide === slideInSection + 1,
        });
      });
    }
  });

  return frames;
}

export function buildFlowOccurrences(song: WorshipSong): FlowOccurrence[] {
  const occurrences: FlowOccurrence[] = [];
  let cursor = 0;

  song.flow.forEach((step, flowIndex) => {
    const section = song.sections.find((item) => item.id === step.sectionId);
    if (!section) return;
    const repeat = step.repeat ?? 1;

    for (let occurrence = 1; occurrence <= repeat; occurrence += 1) {
      const startIndex = cursor;
      const endIndex = cursor + section.slides.length - 1;
      occurrences.push({
        key: `${flowIndex}-${occurrence}`,
        label: step.label,
        sectionId: section.id,
        flowIndex,
        occurrence,
        occurrenceTotal: repeat,
        startIndex,
        endIndex,
      });
      cursor += section.slides.length;
    }
  });

  return occurrences;
}

export const songById = Object.fromEntries(songs.map((song) => [song.id, song]));
