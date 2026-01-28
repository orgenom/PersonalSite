# Performance Optimizer Subagent Research

## Research Question

How to create the most comprehensive and effective performance-optimizer subagent for Claude Code CLI that can analyze, profile, and optionally fix performance issues across frontend, backend, and database layers?

---

## Part 1: Research Framework

### 1.1 Understanding the Task

**Single Clear Research Question:**
Design a Claude Code subagent that performs comprehensive performance analysis across all application layers (frontend, backend, database), identifying optimization opportunities with measurable impact estimates and actionable fix recommendations.

### 1.2 Competitive Research

| Solution | Pros | Cons |
|----------|------|------|
| **Lighthouse (Google)** | Automated Web Vitals, accessibility, SEO scoring; CI integration | Web-only, no backend/database analysis |
| **webpack-bundle-analyzer** | Visual bundle composition; identifies bloat | Build-tool specific, no runtime analysis |
| **Chrome DevTools Performance** | Flame charts, memory profiling, network waterfall | Manual, browser-only, no code suggestions |
| **ESLint perf plugins** | Static analysis, catches O(n²) patterns | Limited scope, many false positives |
| **SonarQube** | Enterprise performance rules, tech debt tracking | Heavy setup, expensive, generic advice |
| **Datadog/NewRelic APM** | Production profiling, distributed tracing | Runtime only, no code-level fixes |
| **pg_stat_statements** | Real query performance data, identifies slow queries | PostgreSQL only, no fix suggestions |
| **React DevTools Profiler** | Component render analysis, identifies wasted renders | React-specific, manual interpretation |
| **N+1 Query Detectors** | Catches database anti-patterns | Language-specific (Bullet for Ruby, etc.) |
| **AI Code Reviewers (existing)** | General code quality | Not performance-focused, miss domain-specific issues |

**Gap Analysis:**
- No existing tool combines static analysis + dynamic profiling + AI-driven fix recommendations
- Most tools are framework/language-specific
- AI subagent can reason across layers and suggest holistic fixes
- Opportunity to create unified performance analysis covering frontend → backend → database

### 1.3 First Principles

**Core Components of Performance:**

1. **Time Complexity** - How operations scale with input size (Big O)
2. **Space Complexity** - Memory allocation patterns and leaks
3. **I/O Latency** - Network, disk, database round-trips
4. **Rendering Pipeline** - Layout thrashing, paint storms, reflows
5. **Bundle Efficiency** - Code splitting, tree shaking, compression
6. **Caching** - HTTP, application, database query caching
7. **Parallelism** - Async operations, worker threads, concurrent DB connections
8. **Data Transfer** - Payload sizes, serialization efficiency
9. **Resource Loading** - Lazy loading, prefetching, priorities
10. **Database Efficiency** - Query optimization, indexing, N+1 prevention

---

## Part 2: Roadmap

### 2.1 MVP Definition

**In Scope:**
- Read-only analysis mode (default) with optional edit capabilities
- Static code analysis for performance anti-patterns
- Algorithm complexity detection (nested loops, recursive patterns)
- Memory pattern analysis (large allocations, leaks indicators)
- Frontend bundle size estimation and lazy loading opportunities
- Database query analysis (N+1 detection, missing index suggestions)
- Web Vitals impact assessment (LCP, FID/INP, CLS)
- Framework-specific analysis (React, Svelte, Vue patterns)
- Caching opportunity identification
- Structured output with impact estimates and fix recommendations

**Out of Scope for MVP:**
- Live profiling (requires browser/runtime integration)
- Distributed tracing analysis
- Production metrics ingestion
- Automated benchmark execution
- Memory leak detection requiring runtime
- Third-party dependency vulnerability scanning (security domain)

### 2.2 Resource Audit

| Resource | Available | Notes |
|----------|-----------|-------|
| `Read` tool | ✅ Yes | Read source files for analysis |
| `Glob` tool | ✅ Yes | Find files matching patterns |
| `Grep` tool | ✅ Yes | Search for anti-patterns |
| `Bash` tool | ✅ Yes | Run static analyzers, benchmarks |
| `Edit` tool | ✅ Optional | For auto-fix mode |
| `LS` tool | ✅ Yes | Directory structure analysis |
| Built-in profilers | ❌ No | Would require MCP tools |
| Production metrics | ❌ No | Would require external integration |

### 2.3 Roadmap

```mermaid
gantt
    title Performance Optimizer Subagent Development
    dateFormat  YYYY-MM-DD
    section Core Analysis
    Algorithm Complexity      :a1, 2026-01-27, 1d
    Memory Patterns          :a2, 2026-01-27, 1d
    section Frontend
    Bundle Analysis          :b1, 2026-01-27, 1d
    Render Performance       :b2, 2026-01-27, 1d
    Web Vitals               :b3, 2026-01-27, 1d
    section Backend
    I/O Patterns             :c1, 2026-01-27, 1d
    Caching Analysis         :c2, 2026-01-27, 1d
    section Database
    Query Efficiency         :d1, 2026-01-27, 1d
    Index Suggestions        :d2, 2026-01-27, 1d
    section Delivery
    YAML Frontmatter         :e1, 2026-01-27, 1d
    System Prompt            :e2, 2026-01-27, 1d
    Documentation            :e3, 2026-01-27, 1d
```

---

## Part 3: Complete Subagent Specification

### Model Choice Rationale

**Recommendation: `model: sonnet`**

- **Why Sonnet over Haiku:** Performance analysis requires complex reasoning about algorithmic patterns, understanding framework internals, and synthesizing multi-file analysis. Haiku's speed advantage is less important than accuracy for this use case.
- **Why Sonnet over Opus:** Performance analysis is well-defined enough that Opus's additional capabilities don't justify the cost increase. Sonnet has sufficient reasoning for Big O analysis and pattern matching.
- **Trade-off:** Slightly higher cost, but performance bugs can be extremely costly in production.

### Tool Selection Rationale

| Tool | Included | Rationale |
|------|----------|-----------|
| `Read` | ✅ | Essential for reading source files |
| `Glob` | ✅ | Find files by pattern (*.ts, *.sql, etc.) |
| `Grep` | ✅ | Search for anti-patterns efficiently |
| `Bash` | ✅ | Run bundle analyzers, profilers, npm scripts |
| `LS` | ✅ | Navigate directory structure |
| `Edit` | ⚙️ Optional | Include for auto-fix mode, exclude for read-only |
| `Write` | ❌ | Performance analysis shouldn't create new files |

### Permission Mode

- **Read-only analysis:** `permissionMode: plan` (safe, read-only)
- **Auto-fix mode:** `permissionMode: acceptEdits` (can modify files)

---

## Complete Subagent File

See the attached complete `.md` file below.
