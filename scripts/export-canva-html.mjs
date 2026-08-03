import { readFile, writeFile, mkdir } from "node:fs/promises";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "..");
const songs = JSON.parse(await readFile(path.join(root, "app/worship-data.json"), "utf8"));
const climaxBackground = await readFile(path.join(root, "public/worship-climax-background.png"));
const climaxBackgroundDataUrl = `data:image/png;base64,${climaxBackground.toString("base64")}`;

const escapeHtml = (value) =>
  value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");

const buildSequence = (song) => {
  const frames = [];
  song.flow.forEach((step, flowIndex) => {
    const section = song.sections.find((item) => item.id === step.sectionId);
    if (!section) return;
    const repeat = step.repeat ?? 1;
    for (let occurrence = 1; occurrence <= repeat; occurrence += 1) {
      section.slides.forEach((slide, slideIndex) => {
        frames.push({
          slide,
          section,
          label: step.label,
          flowIndex,
          occurrence,
          repeat,
          slideIndex,
          slideTotal: section.slides.length,
          isClimax:
            (step.climax?.occurrence ?? 1) === occurrence &&
            step.climax?.slide === slideIndex + 1,
        });
      });
    }
  });
  return frames;
};

const themeVariables = {
  sapphire: "--bg1:#040a13;--bg2:#0a2b45;--glow:#278fd0;--accent:#e2c983;",
  amber: "--bg1:#140d08;--bg2:#402312;--glow:#d67f2e;--accent:#f0c476;",
  violet: "--bg1:#0c0717;--bg2:#301750;--glow:#9c59dc;--accent:#d9b8ff;",
  crimson: "--bg1:#15070a;--bg2:#48181d;--glow:#c33c43;--accent:#f0c88e;",
  emerald: "--bg1:#05110e;--bg2:#0e3c34;--glow:#2ea981;--accent:#e4c77f;",
};

const renderSlideBody = (song, frame) => {
  const { slide } = frame;
  if (slide.kind === "title") {
    return `<div class="title-wrap"><div class="eyebrow">WORSHIP NIGHT</div><div class="rule"></div><h1>${escapeHtml(song.title)}</h1><p>${escapeHtml(song.subtitle)}</p></div>`;
  }
  if (slide.kind === "blank") return "";
  if (slide.kind === "bilingual") {
    return `<div class="bilingual"><div class="primary">${slide.lines.map((line) => `<p>${escapeHtml(line)}</p>`).join("")}</div><div class="rule short"></div><div class="secondary">${(slide.secondaryLines ?? []).map((line) => `<p>${escapeHtml(line)}</p>`).join("")}</div></div>`;
  }
  const longest = Math.max(...slide.lines.map((line) => line.length), 0);
  const density = longest > 31 ? "density-long" : longest > 23 ? "density-medium" : "density-short";
  return `<div class="lyrics count-${slide.lines.length} ${density}">${slide.lines.map((line) => `<p>${escapeHtml(line)}</p>`).join("")}</div>`;
};

let pageNumber = 0;
const pages = songs.flatMap((song) => {
  const sequence = buildSequence(song);
  const flowText = song.flow
    .map((step) => `${step.label}${step.repeat && step.repeat > 1 ? ` ×${step.repeat}` : ""}`)
    .join(" → ");

  return sequence.map((frame) => {
    pageNumber += 1;
    const repeatLabel = frame.repeat > 1 ? ` ${frame.occurrence}/${frame.repeat}` : "";
    const slideLabel = frame.slideTotal > 1 ? ` · ${frame.slideIndex + 1}/${frame.slideTotal}` : "";
    const notes = `Bài ${song.number}: ${song.title}. Flow: ${flowText}. Cue hiện tại: ${frame.label}${repeatLabel}${slideLabel}.${frame.isClimax ? " Đây là cue cao trào duy nhất của bài." : ""} Nguồn lời: file RTF do người dùng cung cấp.${frame.isClimax ? " Nền cao trào: OpenAI Imagegen, public/worship-climax-background.png." : ""}`;
    return `
      <section
        class="slide theme-${song.theme}${frame.isClimax ? " is-climax" : ""}"
        style="${themeVariables[song.theme]}"
        data-document-role="page"
        data-label="${escapeHtml(`${song.number} ${song.title} — ${frame.label}${repeatLabel}${slideLabel}`)}"
        data-speaker-notes="${escapeHtml(notes)}"
      >
        <div class="glow glow-a"></div><div class="glow glow-b"></div><div class="diamond"></div>
        <header><span>WORSHIP NIGHT · ${song.number}</span><span>${escapeHtml(frame.label.toUpperCase())}${escapeHtml(repeatLabel)}</span></header>
        ${renderSlideBody(song, frame)}
        <footer><span>${escapeHtml(song.title)}</span><span>${String(pageNumber).padStart(2, "0")}</span></footer>
      </section>`;
  });
});

const html = `<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Worship Night — 5 bài hát</title>
  <style>
    *{box-sizing:border-box} html,body{margin:0;background:#060a0f;font-family:Arial,"Helvetica Neue",sans-serif}
    .slide{width:1280px;height:720px;position:relative;overflow:hidden;display:flex;align-items:center;justify-content:center;color:#fff;background:linear-gradient(135deg,var(--bg1),var(--bg2) 48%,#081019);page-break-after:always}
    .slide:after{content:"";position:absolute;inset:0;background:linear-gradient(to bottom,rgba(0,0,0,.18),transparent 27%,transparent 72%,rgba(0,0,0,.25));pointer-events:none}
    .slide.is-climax{background:linear-gradient(to bottom,rgba(2,6,12,.02),rgba(2,6,12,.18) 60%,rgba(2,6,12,.3)),url("${climaxBackgroundDataUrl}") center/cover no-repeat}
    .slide.is-climax:after{background:linear-gradient(to bottom,rgba(1,4,9,.06),rgba(1,4,9,.22) 34%,rgba(1,4,9,.16) 68%,rgba(0,0,0,.36))}
    .slide.is-climax .lyrics{text-shadow:0 4px 34px rgba(0,0,0,.86),0 0 28px rgba(255,224,155,.24)}
    .slide.is-climax .lyrics p{color:#fffaf0;font-weight:820}
    .glow{position:absolute;border-radius:50%;filter:blur(72px);opacity:.36}.glow-a{width:580px;height:480px;left:-220px;top:-220px;background:var(--glow)}.glow-b{width:520px;height:420px;right:-210px;bottom:-220px;background:var(--accent);opacity:.13}
    .diamond{position:absolute;width:500px;height:500px;left:390px;top:110px;transform:rotate(45deg);border:1px solid rgba(255,255,255,.045);box-shadow:0 0 0 74px rgba(255,255,255,.012),0 0 0 148px rgba(255,255,255,.008)}
    header,footer{position:absolute;left:58px;right:58px;z-index:2;display:flex;justify-content:space-between;color:rgba(255,255,255,.5);font-size:13px;font-weight:700;letter-spacing:.18em}
    header{top:36px} header span:last-child{color:var(--accent)} footer{bottom:31px;font-size:11px;letter-spacing:.11em;color:rgba(255,255,255,.34)}
    .title-wrap,.lyrics,.bilingual{position:relative;z-index:2;width:1080px;text-align:center;text-shadow:0 4px 28px rgba(0,0,0,.56)}
    .title-wrap{display:flex;flex-direction:column;align-items:center}.eyebrow{color:var(--accent);font-size:17px;font-weight:800;letter-spacing:.42em}.rule{width:54px;height:2px;margin:25px 0 28px;background:var(--accent);box-shadow:0 0 18px var(--accent)}
    .title-wrap h1{max-width:1100px;margin:0;font-family:Georgia,"Times New Roman",serif;font-size:96px;line-height:.98;font-weight:500;letter-spacing:-.045em}.title-wrap p{margin:21px 0 0;color:rgba(255,255,255,.66);font-size:29px;letter-spacing:.06em}
    .lyrics{display:flex;flex-direction:column;gap:7px}.lyrics p{margin:0;font-size:92px;line-height:1.015;font-weight:790;letter-spacing:-.04em}.lyrics.density-medium p{font-size:78px}.lyrics.density-long p{font-size:66px}
    .bilingual{display:flex;flex-direction:column;align-items:center;gap:21px}.primary,.secondary{display:flex;flex-direction:column;gap:7px}.primary p,.secondary p{margin:0}.primary p{font-size:65px;line-height:1.06;font-weight:780;letter-spacing:-.04em}.secondary p{color:rgba(255,255,255,.78);font-family:Georgia,"Times New Roman",serif;font-size:39px;line-height:1.08;font-style:italic}.rule.short{width:44px;margin:2px 0;height:2px}
  </style>
</head>
<body>${pages.join("\n")}</body>
</html>`;

const outputDir = path.join(root, "exports");
await mkdir(outputDir, { recursive: true });
const outputPath = path.join(outputDir, "worship-night-canva.html");
await writeFile(outputPath, html, "utf8");
console.log(`${outputPath}\n${pageNumber} pages`);
