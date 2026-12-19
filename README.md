<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/sage-horizontal-dark.svg">
    <img src="assets/brand/sage-horizontal.svg" width="212" alt="Sage">
  </picture>
</h1>

<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a></p>

Sage brings seven skills to Claude Code and Codex. Trace a request through source code, build a 3D book with working models, or turn a product demo into a launch video.

| [Offline course](#build-the-sample-course-locally) | [3D pop-up book](skills/interactive-book/references/visual-baseline.md) | [Launch video · 10s](skills/product-launch-video/assets/seam.mp4) |
| :---: | :---: | :---: |
| [<img src="docs/previews/teacher.png" width="280" alt="A two-part lesson showing the cache hit and miss paths for product 42">](docs/previews/teacher.png) | [<img src="skills/interactive-book/assets/visual-reference/starter-open.jpg" width="280" alt="A pendulum on an open book with a slider to change its length">](skills/interactive-book/assets/visual-reference/starter-open.jpg) | [<img src="docs/previews/seam.gif" width="280" alt="Seam removes 1.6 seconds of silence and replays the edited waveform">](skills/product-launch-video/assets/seam.mp4) |

## Quick start

Choose your agent to try a short lesson on cache hits and misses.

### Claude Code

In a terminal, [add the marketplace](https://code.claude.com/docs/en/plugins/install#add-a-marketplace) and install the Sage plugin. It includes all seven skills.

```sh
claude plugin marketplace add taobaorun/sage
claude plugin install sage-skills@sage-skills
```

In a new Claude Code session, try the `teacher` skill.

> `/sage-skills:teacher` Start with an empty cache and look up product 42 twice. Before the second lookup, ask me which step we can skip.

### Codex

Ask the built-in [skill installer](https://learn.chatgpt.com/docs/build-skills) to install one skill. Replace `teacher` in the URL with any name from the table below.

```text
$skill-installer Install https://github.com/taobaorun/sage/tree/main/skills/teacher
```

Once installed, invoke it with `$teacher`.

> `$teacher` Start with an empty cache and look up product 42 twice. Before the second lookup, ask me which step we can skip.

## Choose a skill

| Skill | Example request |
| --- | --- |
| [`teacher`](skills/teacher/SKILL.md) | Walk me through this pull request. Show me which line changes the behavior and ask me to predict the test result. |
| [`interactive-book`](skills/interactive-book/SKILL.md) | Build a 3D pop-up book about pendulums. Let me change the length and compare the time for one full cycle. |
| [`html-artifact`](skills/html-artifact/SKILL.md) | Turn these incident notes into a single HTML report with a timeline and expandable log excerpts. |
| [`product-launch-video`](skills/product-launch-video/SKILL.md) | Show how our editor removes a silent gap. Play the same clip before and after the edit. Export 1080p and 4K. |
| [`illustration`](skills/illustration/SKILL.md) | Plan three illustrations for this Chinese article on retries. Show what the recurring character AD does in each scene. |
| [`founder`](skills/founder/SKILL.md) | Five teams tried our prototype. Only one returned. What should we ask the other four before building more features? |
| [`marktext`](skills/marktext/SKILL.md) | Open this project's `README.md` in MarkText on my Mac. |

Browse the [HTML examples](skills/html-artifact/assets/examples/INDEX.md), [illustration prompts](skills/illustration/examples/prompts.md), [founder playbook](skills/founder/README.md), or [video export options](skills/product-launch-video/references/resolution.md). Several guides and examples are in Chinese.

## Build the sample course locally

You can try the Chinese cache lesson without an agent. With Git, Node.js 20+ and npm installed, run these commands in a fresh directory.

```sh
git clone https://github.com/taobaorun/sage.git
cd sage
npm ci --ignore-scripts --prefix skills/teacher
node skills/teacher/scripts/build-reader.mjs \
  skills/teacher/assets/example-course.json \
  --out learning-notes/cache/index.html
```

Open `learning-notes/cache/index.html` in a browser. Follow the two requests, compare the explanation with the source, and answer the quiz. The generated file works offline.

## Tools for other tasks

- The 3D book starter uses Node.js and npm.
- Video export and motion checks use Python, FFmpeg and ffprobe. The [example renderer](skills/product-launch-video/references/production.md) also uses NumPy and Pillow.
- The illustration skill can plan scenes in text. Generating images requires a tool that accepts a reference image.
- The MarkText skill requires macOS with MarkText installed.

## License

[MIT](LICENSE). The [illustration notice](skills/illustration/NOTICE.md) covers attribution and the AD character reference.
