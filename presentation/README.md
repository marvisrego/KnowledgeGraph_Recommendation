# Thesis defence presentation

This directory contains the reproducible source for
`Writing/Thesis_Defence_Marvis_Rego.pptx`.

## Build

```powershell
cd presentation
npm.cmd install
npx.cmd playwright install chromium
npm.cmd run build
powershell -ExecutionPolicy Bypass -File .\postprocess.ps1
```

The build generates 17 editable widescreen slides: 11 core presentation slides
followed by six technical appendix slides. Speaker notes contain the timed talk
track. `postprocess.ps1` adds consistent fade transitions and exports the PDF
used for visual verification.

## Timing

The core talk track is 19 minutes 5 seconds, including a 3 minute 15 second
live demonstration. Appendix slides are not part of the timed presentation.

## Boundaries

The builder reads no production data and changes no application code, API,
model, database, or runtime configuration. All facts and metrics are drawn from
the final thesis and the repository handoff/evaluation records.
