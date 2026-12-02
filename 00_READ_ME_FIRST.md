# NOVIKONTAS Course Factory — read me first

**`course-factory` 2.153.0 + `nano-banana` 1.4.1 · rework to 3.0.0 in progress on `factory-rework` (2026-12-02).**

A Claude Code plugin that turns an approved training programme and the course's source documents into a finished,
accredited instructor-led course on the NOVIKONTAS Android tablets (trainee and trainer apps, LND classroom).

- Current state: [`_claude/CONTEXT.md`](_claude/CONTEXT.md)
- The rework plan, what we found and the eight hard gates: [`docs/REWORK_PLAN.md`](docs/REWORK_PLAN.md)
- The gold standard and its research: [`docs/GOLD_STANDARD.md`](docs/GOLD_STANDARD.md),
  [`docs/research/`](docs/research/)
- What a course must satisfy inside the Android app: [`docs/ANDROID_INTEGRATION_CONTRACT.md`](docs/ANDROID_INTEGRATION_CONTRACT.md)
- Changes: [`CHANGELOG.md`](CHANGELOG.md)

## Install

```
/plugin marketplace add silkansraivis3-tech/factory-mjaso
/plugin install course-factory@novikontas-course-factory
```

For colleagues who do not use a terminal: [`docs/INSTALL_FOR_COLLEAGUES.md`](docs/INSTALL_FOR_COLLEAGUES.md).

## One Android fact worth knowing first

The app's WebView answers 403 to every host except the classroom backend, only navigates to `.html`, ignores
`target="_blank"` and `window.open`, and drives the hardware Back button by clicking an element the page provides.
Fonts and scripts are bundled with the course, never loaded from the internet.
