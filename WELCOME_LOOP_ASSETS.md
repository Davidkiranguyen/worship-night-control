# EN2 Worship Night welcome-loop assets

## Visual selection

The Audience loop uses eight unique visuals:

1. `01-en2-garden-portrait.jpg` — supplied EN2 photo, portrait.
2. `02-en2-welcome-table.jpg` — supplied EN2 hospitality photo.
3. `03-en2-community.jpg` — supplied EN2 community photo.
4. `04-en2-worship-team.jpg` — supplied EN2 worship-team photo.
5. `05-worship-horizon.png` — supplied 16:9 worship artwork.
6. `06-jesus-light.png` — supplied 16:9 Christian artwork.
7. `07-open-doors.png` — generated with OpenAI Imagegen for this project on 2026-08-04.
8. `08-one-light.png` — generated with OpenAI Imagegen for this project on 2026-08-04.

One exact duplicate was omitted. The supplied 688×1068 phone screenshot was also omitted because it contains editor controls, a text panel, and heavy framing that are not projection-safe. Portrait and 4:3 photos are rendered with an uncropped `contain` foreground over a softly blurred full-frame background, so the Audience sees the complete image without black bars.

## Imagegen prompt set

Tool mode: built-in OpenAI `image_gen.imagegen`, stylized-concept generation with the supplied worship artwork used only as a color, lighting, and mood reference.

### `07-open-doors.png`

> Create an original cinematic 16:9 EN2 Worship Night welcome scene: elegant open sanctuary doors at night revealing a radiant golden interior, a luminous path leading inward, subtle garden foliage and mist, and a deep starry navy sky. Premium photorealistic concept art, reverent and hospitable, with navy, muted emerald, champagne gold, and soft ivory. Keep the center projection-safe. No people, text, logo, watermark, UI, literal copied composition, neon, or excessive lens flare.

### `08-one-light.png`

> Create an original cinematic 16:9 visual metaphor for many lives gathering into one light: a midnight-blue landscape with several small paths joining a river of warm golden light toward one luminous horizon, subtle wildflowers, drifting mist, and stars fading into dawn. Premium photorealistic atmosphere, welcoming and unifying, with deep navy, muted teal, champagne gold, and soft peach. Keep the center projection-safe. No people, text, logo, watermark, UI, literal cross, neon, or harsh lens flare.

## Selectable music library

The generated suite is `public/welcome-loop/audio/EN2_Worship_Night_Welcome_Suite.m4a`.
It is normalized to -18.0 LUFS, uses 5-second crossfades, and loops through the same musical position for a soft wraparound.

The IT screen can also select any of the nine individual tracks below. Each selectable file is rendered as stereo AAC at 48 kHz and approximately -18 LUFS in `public/welcome-loop/audio/tracks/`. A selected individual song loops until the operator chooses another song; switching songs does not interrupt the Audience visual loop.

| Order | Track | Artist | Mixkit item | Source |
| --- | --- | --- | --- | --- |
| 1 | Wake Up Now | Michael Ramir C. | 938 | https://assets.mixkit.co/music/938/938.mp3 |
| 2 | Under God's Grace | Michael Ramir C. | 918 | https://assets.mixkit.co/music/918/918.mp3 |
| 3 | Discover | Eugenio Mininni | 587 | https://assets.mixkit.co/music/587/587.mp3 |
| 4 | I Believe in Us | Michael Ramir C. | 1030 | https://assets.mixkit.co/music/1030/1030.mp3 |
| 5 | Mountains | Andrew Ev | 187 | https://assets.mixkit.co/music/187/187.mp3 |
| 6 | Song of Kindness | Diego Nava | 524 | https://assets.mixkit.co/music/524/524.mp3 |
| 7 | I Believe | Michael Ramir C. | 873 | https://assets.mixkit.co/music/873/873.mp3 |
| 8 | Classical Vibes 4 | Grigoriy Nuzhny | 684 | https://assets.mixkit.co/music/684/684.mp3 |
| 9 | Dreaming of You | Michael Ramir C. | 952 | https://assets.mixkit.co/music/952/952.mp3 |

## License boundary

- License: Mixkit Stock Music Free License.
- License page: https://mixkit.co/license/#musicFree
- The source tracks are used only inside this larger EN2 church-event audiovisual presentation.
- Do not redistribute the source MP3 files or the audio suite as standalone music.
- Re-check the current license before TV/radio broadcast, music-only distribution, rights-management registration, or any use outside the qualifying audiovisual project.
