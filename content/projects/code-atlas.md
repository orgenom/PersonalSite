+++
title = "Code Atlas"
summary = "Turns a codebase into an interactive 3D map in the browser."
year = 2026
updated = 2026-12-13
stack = ["Python", "Pydantic", "TypeScript", "Three.js"]
status = "building"
order = 20
atlas = "code-atlas"
banner = "atlas"
private = true
parts = [
    { name = "model", about = "Pydantic models, the schema's source" },
    { name = "explore", about = "what the mapping agent runs" },
    { name = "validate", about = "diagnostics and checks" },
    { name = "viewer", about = "Three.js app, built with Vite" },
    { name = "live", about = "OTLP receiver and adapters" },
]
+++

## problem

Getting a visual layout and style that was consistent and informative without being overwhelming was the hard part. I mapped several open-source projects, like OpenTelemetry's Astronomy Shop demo and the Linux kernel, plus a few of my own, and iterated until all of them met the bar.

## contribution

Everything, featuring Claude.

## build

An agent explores a repo and writes an atlas: a versioned JSON file, checked by a validator against a schema generated from Pydantic models. A Three.js viewer draws any valid atlas with 17 parametric shapes, and can lay live traces, metrics and logs over it.

## features

- Windows release: unzip, double-click, the map opens
- Live overlay from OpenTelemetry, Prometheus, Loki, Sentry and Grafana
- Holds 144 fps on the OpenTelemetry demo with live data, and with the full Linux kernel loaded
