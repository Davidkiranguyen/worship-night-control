import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

async function render(pathname = "/") {
  const workerUrl = new URL("../dist/server/index.js", import.meta.url);
  workerUrl.searchParams.set("test", `${process.pid}-${Date.now()}-${pathname}`);
  const { default: worker } = await import(workerUrl.href);

  return worker.fetch(
    new Request(`http://localhost${pathname}`, { headers: { accept: "text/html" } }),
    { ASSETS: { fetch: async () => new Response("Not found", { status: 404 }) } },
    { waitUntil() {}, passThroughOnException() {} },
  );
}

function buildSequence(song) {
  return song.flow.flatMap((step) => {
    const section = song.sections.find((item) => item.id === step.sectionId);
    assert.ok(section, `Missing section ${step.sectionId} in ${song.title}`);
    return Array.from({ length: step.repeat ?? 1 }, (_, occurrenceIndex) =>
      section.slides.map((slide, slideIndex) => ({
        ...slide,
        isClimax:
          (step.climax?.occurrence ?? 1) === occurrenceIndex + 1 &&
          step.climax?.slide === slideIndex + 1,
      })),
    ).flat();
  });
}

test("renders both operator and audience routes", async () => {
  const [operator, audience] = await Promise.all([render("/"), render("/audience")]);
  assert.equal(operator.status, 200);
  assert.equal(audience.status, 200);

  const operatorHtml = await operator.text();
  const audienceHtml = await audience.text();
  assert.match(operatorHtml, /Worship Night — Presentation Control/);
  assert.match(operatorHtml, /Presentation Control/);
  assert.doesNotMatch(operatorHtml, /codex-preview|react-loading-skeleton/i);
  assert.match(audienceHtml, /Worship Night — Presentation Control/);
});

test("keeps all five songs, exact flows, and projection-safe line counts", async () => {
  const songs = JSON.parse(await readFile(new URL("../app/worship-data.json", import.meta.url), "utf8"));
  assert.equal(songs.length, 5);
  assert.deepEqual(
    songs.map((song) => song.title),
    ["Holy, Holy, Holy", "Con Là Ai?", "Have All Of Me", "Nothing But The Blood", "Friend Of God"],
  );

  const sequences = songs.map(buildSequence);
  assert.equal(sequences.reduce((sum, sequence) => sum + sequence.length, 0), 173);
  assert.deepEqual(
    sequences.map((sequence) => sequence.filter((frame) => frame.isClimax).length),
    [1, 1, 1, 1, 1],
    "Every song must have exactly one climax cue",
  );
  assert.deepEqual(
    sequences.map((sequence) => sequence.find((frame) => frame.isClimax)?.lines),
    [
      ["Blessed Trinity!"],
      ["Và Ngài nói rằng", "con mãi là con của Cha"],
      ["Dâng Giê-su tất cả mọi điều"],
      ["Là nhờ vào huyết báu", "Đấng Giê-su"],
      ["I am a friend of God,", "You call me friend"],
    ],
  );
  const holy = songs[0];
  const holyTag = holy.sections.find((section) => section.id === "tag");
  assert.deepEqual(holyTag?.slides[0]?.lines, ["Holy, holy, holy"]);
  assert.equal(holy.flow.at(-2)?.sectionId, "tag");
  const friendOfGod = songs[4];
  assert.deepEqual(
    friendOfGod.flow.map((step) => step.sectionId),
    [
      "intro",
      "verse-1-vi",
      "verse-2-vi",
      "chorus-vi",
      "bridge-vi",
      "verse-1-en",
      "verse-2-en",
      "chorus-en",
      "bridge-en",
      "end",
    ],
  );
  assert.ok(
    friendOfGod.sections.every((section) =>
      section.slides.every((slide) => slide.kind !== "bilingual" && !slide.secondaryLines),
    ),
    "Friend Of God must keep Vietnamese and English on separate slides",
  );
  for (const sequence of sequences) {
    for (const slide of sequence) {
      assert.ok(slide.lines.length <= 2, "A slide has more than two primary lyric lines");
      assert.ok(
        slide.lines.every((line) => line.length <= 36),
        "A primary lyric line is too long for projection",
      );
      assert.ok((slide.secondaryLines?.length ?? 0) <= 2, "A slide has too many translation lines");
    }
  }
});

test("exports a 173-page Canva-ready presentation artifact", async () => {
  const html = await readFile(new URL("../exports/worship-night-canva.html", import.meta.url), "utf8");
  const pageCount = (html.match(/data-document-role="page"/g) ?? []).length;
  assert.equal(pageCount, 173);
  assert.match(html, /data-speaker-notes=/);
  assert.match(html, /WORSHIP NIGHT/);
});

test("ships a bespoke social preview image", async () => {
  const image = await readFile(new URL("../public/og.png", import.meta.url));
  assert.ok(image.length > 100_000);
});

test("ships the generated climax background and enlarged font control", async () => {
  const [image, operatorSource] = await Promise.all([
    readFile(new URL("../public/worship-climax-background.png", import.meta.url)),
    readFile(new URL("../app/page.tsx", import.meta.url), "utf8"),
  ]);
  assert.ok(image.length > 100_000);
  assert.match(operatorSource, /Math\.min\(1\.4,/);
  assert.match(operatorSource, /tối đa 140%/);
});
