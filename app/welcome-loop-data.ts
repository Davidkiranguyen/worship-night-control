export const WELCOME_IMAGE_SECONDS = 12;
export const WELCOME_AUDIO_DURATION = 755.9;

export interface WelcomeVisual {
  src: string;
  kind: "photo" | "art";
  label: string;
  position?: string;
}

export const welcomeVisuals: WelcomeVisual[] = [
  {
    src: "/welcome-loop/images/07-open-doors.png",
    kind: "art",
    label: "Cánh cửa rộng mở — welcome home",
  },
  {
    src: "/welcome-loop/images/03-en2-community.jpg",
    kind: "photo",
    label: "Cộng đồng EN2 Worship Night",
  },
  {
    src: "/welcome-loop/images/04-en2-worship-team.jpg",
    kind: "photo",
    label: "Ban nhạc và đội ngũ worship EN2",
  },
  {
    src: "/welcome-loop/images/02-en2-welcome-table.jpg",
    kind: "photo",
    label: "Sự tiếp đón ấm áp tại EN2",
  },
  {
    src: "/welcome-loop/images/05-worship-horizon.png",
    kind: "art",
    label: "Cùng một lòng thờ phượng",
  },
  {
    src: "/welcome-loop/images/01-en2-garden-portrait.jpg",
    kind: "photo",
    label: "Khoảnh khắc gặp gỡ của EN2",
    position: "50% 42%",
  },
  {
    src: "/welcome-loop/images/06-jesus-light.png",
    kind: "art",
    label: "Bước đi trong ánh sáng",
  },
  {
    src: "/welcome-loop/images/08-one-light.png",
    kind: "art",
    label: "Nhiều con đường — một ánh sáng",
  },
];

export interface WelcomeAudioChoice {
  id: string;
  title: string;
  artist: string;
  character: string;
  src: string;
  duration: number;
  sourceItem: number | null;
  isNew?: boolean;
}

export const WELCOME_SUITE_TRACK_ID = "welcome-suite";

export const welcomeTracks: WelcomeAudioChoice[] = [
  {
    id: WELCOME_SUITE_TRACK_ID,
    title: "Tự động · 5 bài",
    artist: "EN2 curated suite",
    character: "Crossfade liên tục · Khuyên dùng",
    src: "/welcome-loop/audio/EN2_Worship_Night_Welcome_Suite.m4a",
    duration: WELCOME_AUDIO_DURATION,
    sourceItem: null,
  },
  {
    id: "wake-up-now",
    title: "Wake Up Now",
    artist: "Michael Ramir C.",
    character: "Ethereal · Religion",
    src: "/welcome-loop/audio/tracks/wake-up-now.m4a",
    duration: 90.7,
    sourceItem: 938,
  },
  {
    id: "under-gods-grace",
    title: "Under God's Grace",
    artist: "Michael Ramir C.",
    character: "Atmospheric · Religion",
    src: "/welcome-loop/audio/tracks/under-gods-grace.m4a",
    duration: 101,
    sourceItem: 918,
  },
  {
    id: "discover",
    title: "Discover",
    artist: "Eugenio Mininni",
    character: "Orchestral · Hopeful",
    src: "/welcome-loop/audio/tracks/discover.m4a",
    duration: 144,
    sourceItem: 587,
  },
  {
    id: "i-believe-in-us",
    title: "I Believe in Us",
    artist: "Michael Ramir C.",
    character: "Warm Piano · Uplifting",
    src: "/welcome-loop/audio/tracks/i-believe-in-us.m4a",
    duration: 168,
    sourceItem: 1030,
  },
  {
    id: "mountains",
    title: "Mountains",
    artist: "Andrew Ev",
    character: "Electronica · Hopeful",
    src: "/welcome-loop/audio/tracks/mountains.m4a",
    duration: 277.4,
    sourceItem: 187,
  },
  {
    id: "song-of-kindness",
    title: "Song of Kindness",
    artist: "Diego Nava",
    character: "Meditative · Religion",
    src: "/welcome-loop/audio/tracks/song-of-kindness.m4a",
    duration: 105.5,
    sourceItem: 524,
    isNew: true,
  },
  {
    id: "i-believe",
    title: "I Believe",
    artist: "Michael Ramir C.",
    character: "Ethereal · Worship",
    src: "/welcome-loop/audio/tracks/i-believe.m4a",
    duration: 113,
    sourceItem: 873,
    isNew: true,
  },
  {
    id: "classical-vibes-4",
    title: "Classical Vibes 4",
    artist: "Grigoriy Nuzhny",
    character: "Piano & Strings · Hopeful",
    src: "/welcome-loop/audio/tracks/classical-vibes-4.m4a",
    duration: 137.2,
    sourceItem: 684,
    isNew: true,
  },
  {
    id: "dreaming-of-you",
    title: "Dreaming of You",
    artist: "Michael Ramir C.",
    character: "Piano · Relaxing",
    src: "/welcome-loop/audio/tracks/dreaming-of-you.m4a",
    duration: 148.6,
    sourceItem: 952,
    isNew: true,
  },
];
