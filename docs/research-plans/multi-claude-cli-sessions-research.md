# Research Plan: Multiple Claude Code CLI Sessions on Different Branches

## Research Question

**How can developers safely run multiple Claude Code CLI terminal sessions in parallel on different branches of the same project to work on multiple features simultaneously, while avoiding file conflicts, race conditions, and context confusion?**

---

## Part 1: Research Framework

### 1.1 Competitive Research: Existing Solutions

Based on research from official Anthropic documentation, here are the existing approaches:

#### ✅ **Official Solution: Git Worktrees (Recommended)**

| Approach | Description | Pros | Cons |
|----------|-------------|------|------|
| **Claude Desktop with Worktrees** | Desktop app auto-creates isolated worktrees per session | Automatic isolation, visual management, built-in diff review | Desktop-only, requires Git |
| **Claude Code on Web** | Remote sessions run on Anthropic's cloud in isolated VMs | True parallelism, runs in background, no local resources | Remote only, usage limits |
| **Manual Git Worktrees + CLI** | Create worktrees yourself, run `claude` in each | Full control, works with CLI | Manual setup, path management |
| **Multiple Repo Clones** | Clone repo multiple times to different directories | Simple concept, fully isolated | Disk space, sync complexity |

#### 📝 Anthropic's Official Recommendations

From [Claude Code Best Practices](https://docs.anthropic.com/en/docs/claude-code/best-practices):

> **Run multiple Claude sessions in parallel to speed up development, run isolated experiments, or start complex workflows.**
>
> There are two main ways to run parallel sessions:
> - **Claude Desktop**: Manage multiple local sessions visually. Each session gets its own isolated worktree.
> - **Claude Code on the web**: Run on Anthropic's secure cloud infrastructure in isolated VMs.

From [Claude Code Desktop](https://docs.anthropic.com/en/docs/claude-code/desktop):

> **Work in parallel with sessions**: Click + New session in the sidebar to work on multiple tasks in parallel. For Git repositories, each session gets its own isolated copy of your project using worktrees, so changes in one session don't affect another until you commit them.
>
> **Session isolation requires Git.** Without Git, sessions in the same directory edit the same files, so changes in one session are immediately visible in others.

---

### 1.2 First Principles Analysis

#### Core Problem Components:

| Component | Risk | Mitigation |
|-----------|------|------------|
| **File System** | Race conditions when two Claude sessions edit the same file | Physical isolation via worktrees or separate directories |
| **Git State** | Conflicting commits, branch state corruption | Each session on its own branch + worktree |
| **Context Windows** | Sessions sharing same context, confusion about what's been done | Each CLI instance has its own isolated context |
| **CLAUDE.md/Settings** | Shared config might cause unexpected behavior | Same CLAUDE.md applies to all sessions (usually fine) |
| **Terminal Environment** | PATH, env vars, node_modules conflicts | Each worktree has its own node_modules if you run `npm install` |
| **Memory/Resources** | Multiple Claude sessions = multiple API connections | Cloud sessions offload compute to Anthropic |

#### Key Insight:
**File system isolation is the fundamental requirement.** Context windows are already isolated per CLI session. The main danger is two Claude instances editing the same physical files.

---

## Part 2: Roadmap

### 2.1 MVP Definition

**Goal**: Safely run 2+ Claude Code CLI sessions in parallel on different features of the same project.

#### In Scope (MVP):
- ✅ Use Git worktrees for physical file isolation
- ✅ Each worktree on its own feature branch
- ✅ Shared CLAUDE.md configuration (read-only, no conflicts)
- ✅ Run `claude` CLI in separate terminal windows
- ✅ Merge via standard Git workflow

#### Out of Scope (MVP):
- ❌ Automated orchestration of multiple sessions
- ❌ Cross-session communication
- ❌ Shared context between sessions
- ❌ Desktop app features (worktree auto-management)
- ❌ Remote/cloud sessions

---

### 2.2 Resource Audit

| Resource | Required | Status |
|----------|----------|--------|
| Git | Yes | ✅ Already installed |
| Git Worktree support | Yes | ✅ Built into Git |
| Claude Code CLI | Yes | ✅ Already installed |
| Multiple terminals | Yes | ✅ VS Code, Windows Terminal, etc. |
| Disk space | ~2x project size per worktree | ⚠️ Check available space |
| API quota | Multiple sessions = more API calls | ⚠️ Check plan limits |

---

### 2.3 Implementation Roadmap

```mermaid
flowchart TD
    subgraph Phase1["Phase 1: Setup (One-time)"]
        A1[Create worktree directory structure] --> A2[Document naming conventions]
        A2 --> A3[Create helper scripts optional]
    end
    
    subgraph Phase2["Phase 2: Per-Feature Workflow"]
        B1[Create feature branch] --> B2[Create worktree for branch]
        B2 --> B3[Open terminal in worktree]
        B3 --> B4[Run claude in that terminal]
        B4 --> B5[Work on feature]
    end
    
    subgraph Phase3["Phase 3: Completion"]
        C1[Commit changes in worktree] --> C2[Push branch]
        C2 --> C3[Create PR]
        C3 --> C4[Remove worktree after merge]
    end
    
    Phase1 --> Phase2
    Phase2 --> Phase3
```

---

## Part 3: Detailed Implementation Guide

### Step 1: Create Worktree Directory Structure

```powershell
# From your main repo (d:\Workspaces\PersonalSite)
# Create a sibling directory for worktrees

# Example structure:
# d:\Workspaces\
#   PersonalSite\           <- Main worktree (main branch)
#   PersonalSite-worktrees\ <- Container for linked worktrees
#     feature-a\
#     feature-b\
```

### Step 2: Create a Worktree for a Feature Branch

```powershell
# Navigate to main repo
cd d:\Workspaces\PersonalSite

# Create a new worktree with a new branch
git worktree add ../PersonalSite-worktrees/phase10 -b feature/phase10

# Or, create worktree for existing branch
git worktree add ../PersonalSite-worktrees/3d-solar feature/3d-solar-system
```

### Step 3: Run Claude in Each Worktree

```powershell
# Terminal 1: Main feature
cd d:\Workspaces\PersonalSite-worktrees\phase10
claude

# Terminal 2: Different feature (new terminal window)
cd d:\Workspaces\PersonalSite-worktrees\bugfix-xyz
claude
```

### Step 4: Manage Worktrees

```powershell
# List all worktrees
git worktree list

# Remove a worktree after merging
git worktree remove ../PersonalSite-worktrees/phase10

# Prune stale worktree references
git worktree prune
```

---

## Part 4: Best Practices & Gotchas

### ✅ Best Practices

1. **Name worktrees after branches**: Makes it clear which worktree = which feature
2. **Run `npm install` in each worktree**: node_modules should be per-worktree
3. **Use `.worktreeinclude`**: Copy important gitignored files (like `.env`) to new worktrees
4. **Clean up worktrees after merge**: Prevents directory sprawl
5. **Use `/clear` between tasks**: Even within a session, clear context when switching focus

### ⚠️ Gotchas

| Issue | Solution |
|-------|----------|
| **Can't checkout same branch in two worktrees** | Git prevents this by design - each branch can only be checked out in one worktree |
| **node_modules not present** | Run `npm install` in each new worktree |
| **`.env` files missing** | Create `.worktreeinclude` file listing patterns to copy |
| **Forgot which worktree is which** | Run `git worktree list` or use descriptive directory names |
| **Worktree disk usage** | Worktrees share Git objects but have separate working files |

### `.worktreeinclude` Example

Create this file in your project root to auto-copy gitignored files to new worktrees:

```
.env
.env.local
.claude/settings.local.json
```

---

## Part 5: Advanced Patterns

### Writer/Reviewer Pattern

| Session A (Writer) | Session B (Reviewer) |
|--------------------|---------------------|
| `claude`: "Implement rate limiter for API" | (wait for A to complete) |
| (completes implementation) | `claude`: "Review the rate limiter in @src/middleware/rateLimiter.ts. Look for edge cases." |
| `claude`: "Address this feedback: [paste B's output]" | |

### Test-First Pattern

| Session A (Test Writer) | Session B (Implementer) |
|------------------------|------------------------|
| "Write tests for the new OAuth flow" | (wait for tests) |
| (creates tests, they fail) | "Make these tests pass: @src/tests/oauth.test.ts" |

### Parallel Feature Development

```
Main Repo (main branch)
    ├── Worktree A (feature/phase10) - Claude Session 1
    ├── Worktree B (feature/accessibility) - Claude Session 2  
    └── Worktree C (bugfix/scroll-issue) - Claude Session 3
```

---

---

## Part 6: Advanced Multi-Session Patterns

Based on official Anthropic documentation and best practices, here are advanced patterns for multi-Claude workflows:

### Pattern 1: Writer/Reviewer (Quality Gate)

**Purpose**: Fresh eyes catch bugs the writer missed. A reviewer session has clean context and isn't biased toward code it wrote.

```
┌─────────────────────────────────────────────────────────────────┐
│  WORKTREE A (feature/auth-refactor)     Session: Writer         │
├─────────────────────────────────────────────────────────────────┤
│  claude> "Implement rate limiter for API endpoints"             │
│  [Claude implements the feature...]                             │
│  claude> "commit with message: Add rate limiter middleware"     │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼ (Push to remote)
┌─────────────────────────────────────────────────────────────────┐
│  WORKTREE B (feature/auth-refactor)     Session: Reviewer       │
├─────────────────────────────────────────────────────────────────┤
│  git pull origin feature/auth-refactor                          │
│  claude> "Review the rate limiter in @src/middleware/           │
│           rateLimiter.ts. Look for edge cases, race             │
│           conditions, and consistency with existing patterns"   │
│  [Claude provides detailed feedback...]                         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼ (Copy feedback)
┌─────────────────────────────────────────────────────────────────┐
│  WORKTREE A                              Session: Writer         │
├─────────────────────────────────────────────────────────────────┤
│  claude> "Address this feedback: [paste reviewer output]"       │
│  [Claude fixes issues...]                                        │
└─────────────────────────────────────────────────────────────────┘
```

**Key Points**:
- Reviewer has clean context, sees code with fresh eyes
- Writer doesn't have to context-switch or lose implementation focus
- Can be done in same worktree if sequential, but parallel worktrees allow async work

---

### Pattern 2: Test-First Development (TDD)

**Purpose**: One session writes tests, another implements to pass them.

```
┌─────────────────────────────────────────────────────────────────┐
│  WORKTREE A (feature/oauth)              Session: Test Writer   │
├─────────────────────────────────────────────────────────────────┤
│  claude> "Write comprehensive tests for OAuth2 login flow.      │
│           Cover happy path, error cases, token refresh,         │
│           and session expiry. Tests should fail initially."     │
│  [Claude creates test files...]                                  │
│  claude> "run the tests to confirm they fail"                   │
│  claude> "commit the test files"                                 │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼ (Push to remote)
┌─────────────────────────────────────────────────────────────────┐
│  WORKTREE B (feature/oauth)              Session: Implementer   │
├─────────────────────────────────────────────────────────────────┤
│  git pull origin feature/oauth                                   │
│  claude> "Make all tests in @src/tests/oauth.test.ts pass.      │
│           Run tests after each implementation step."            │
│  [Claude implements until all tests pass...]                     │
└─────────────────────────────────────────────────────────────────┘
```

**Key Points**:
- Test writer focuses on coverage and edge cases
- Implementer has clear success criteria (green tests)
- Both sessions have focused, non-overlapping contexts

---

### Pattern 3: Parallel Feature Development

**Purpose**: Work on multiple independent features simultaneously.

```
MAIN REPO (d:\Workspaces\PersonalSite) - main branch
    │
    ├── WORKTREE A (../PersonalSite-wt/phase10)
    │   └── Branch: feature/phase10
    │   └── Claude Session 1: "Implement Phase 10 features"
    │
    ├── WORKTREE B (../PersonalSite-wt/accessibility)
    │   └── Branch: feature/accessibility
    │   └── Claude Session 2: "Add ARIA labels and keyboard nav"
    │
    └── WORKTREE C (../PersonalSite-wt/perf-fix)
        └── Branch: bugfix/scroll-performance
        └── Claude Session 3: "Profile and fix scroll jank"
```

**Key Points**:
- Each feature is completely isolated
- Sessions can run truly in parallel (different terminals)
- Merge via PRs when ready

---

### Pattern 4: Exploration + Implementation (Plan Mode)

**Purpose**: Research thoroughly before committing to implementation.

```
┌─────────────────────────────────────────────────────────────────┐
│  SESSION 1 (Plan Mode)                   --permission-mode plan │
├─────────────────────────────────────────────────────────────────┤
│  claude --permission-mode plan                                   │
│  claude> "I want to add WebSocket support for real-time         │
│           updates. Analyze our current architecture and         │
│           create a detailed implementation plan."                │
│  [Claude reads files, analyzes patterns, creates plan...]       │
│  [Press Ctrl+G to edit plan in your editor]                     │
│  [Save plan to PLAN.md]                                          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼ (Plan approved)
┌─────────────────────────────────────────────────────────────────┐
│  SESSION 2 (Normal Mode)                 Fresh context           │
├─────────────────────────────────────────────────────────────────┤
│  claude                                                          │
│  claude> "Implement the plan in @PLAN.md. Start with step 1."   │
│  [Claude implements with clean context focused on execution]     │
└─────────────────────────────────────────────────────────────────┘
```

**Key Points**:
- Plan Mode prevents accidental changes during research
- Fresh implementation session has clean context
- Plan document serves as shared artifact

---

### Pattern 5: Subagent Delegation (Single Session, Parallel Work)

**Purpose**: Use subagents within a single session for isolated parallel tasks.

```powershell
# In a SINGLE Claude session, delegate to subagents:

claude> "Use subagents to investigate how our authentication system 
        handles token refresh, AND separately analyze our database 
        connection pooling. Report back findings from both."

# Claude spawns two subagents that work in parallel:
# - Subagent 1: Explores auth files
# - Subagent 2: Explores DB files
# Both report back summaries (not full context)
```

**Key Points**:
- Subagents run in separate context windows
- Only summaries return to main conversation
- Great for research that would otherwise pollute your context
- No git worktrees needed - isolation is at the context level

---

### Pattern 6: Fan-Out for Batch Operations

**Purpose**: Process many files in parallel using headless Claude.

```powershell
# Generate list of files to process
claude -p "List all TypeScript files that need ESLint fixes" > files.txt

# Fan out: Run Claude on each file in parallel
Get-Content files.txt | ForEach-Object -Parallel {
    claude -p "Fix ESLint errors in $_ and commit" `
           --allowedTools "Edit,Bash(git commit *)" `
           --dangerously-skip-permissions
} -ThrottleLimit 4
```

**Key Points**:
- Use `--allowedTools` to restrict what Claude can do
- Use `--dangerously-skip-permissions` only in sandboxed environments
- Great for migrations, formatting, bulk refactoring

---

### Pattern 7: CI/CD Integration (Automated Review)

**Purpose**: Have Claude review PRs automatically in your CI pipeline.

```yaml
# .github/workflows/claude-review.yml (GitHub Actions example)
name: Claude Code Review

on:
  pull_request:
    types: [opened, synchronize]

jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      
      - name: Claude Review
        run: |
          claude -p "Review the changes in this PR. Focus on:
                     - Security issues
                     - Performance concerns  
                     - Code style consistency
                     Provide feedback as GitHub PR comments." \
                 --output-format json > review.json
```

---

## Part 7: Context Management Strategies

### The Fundamental Constraint

> "Most best practices are based on one constraint: **Claude's context window fills up fast, and performance degrades as it fills.**"
> — Anthropic Best Practices

### Strategy Matrix

| Scenario | Strategy | Command/Action |
|----------|----------|----------------|
| Switching between unrelated tasks | Clear context | `/clear` |
| Context getting long | Compact with focus | `/compact Focus on the API changes` |
| Need to explore codebase | Use subagent | "Use a subagent to investigate X" |
| Multiple features in parallel | Git worktrees | `git worktree add ...` |
| Long-running research | Remote session | Claude Desktop → Remote |
| High-volume output (tests, logs) | Subagent delegation | "Use subagent to run tests" |

### Signs You Need a Fresh Session

1. **Claude repeats mistakes** you've already corrected
2. **Claude "forgets" instructions** from earlier in the conversation
3. **Responses get slower** or less coherent
4. **Auto-compaction triggers** multiple times

### Session Naming Best Practice

```powershell
# Name sessions descriptively for easy resumption
claude
> /rename phase10-implementation

# Resume later by name
claude --resume phase10-implementation
```

---

## Summary

### Key Takeaways

1. **Use Git Worktrees** - This is the official, recommended solution for parallel CLI sessions
2. **Each worktree = one branch = one Claude session** - Physical isolation prevents conflicts
3. **Context is already isolated** - Each `claude` CLI invocation has its own context window
4. **Use subagents for in-session parallelism** - No worktrees needed for research/exploration
5. **Merge via normal Git workflow** - PRs, code review, etc.
6. **Clean up worktrees after merge** - Prevent disk space issues
7. **Name sessions** - Makes resumption easy across days/weeks

### Quick Reference Commands

```powershell
# Create worktree
git worktree add ../worktrees/my-feature -b feature/my-feature

# List worktrees
git worktree list

# Remove worktree
git worktree remove ../worktrees/my-feature

# Run Claude in worktree
cd ../worktrees/my-feature && claude

# Name your session
/rename my-feature-impl

# Resume a session
claude --resume my-feature-impl

# Use subagents for parallel research (single session)
"Use subagents to investigate auth AND database modules in parallel"

# Clear context between tasks
/clear

# Compact context with focus
/compact Keep the API implementation details
```

### Decision Tree: Which Pattern to Use?

```
Need parallel Claude sessions?
    │
    ├── Same machine, different features?
    │   └── ✅ Git Worktrees + Multiple Terminals
    │
    ├── Research vs Implementation split?
    │   └── ✅ Plan Mode → Fresh Session
    │
    ├── Writer/Reviewer quality gate?
    │   └── ✅ Two Sessions (same or different worktrees)
    │
    ├── Parallel research, single session?
    │   └── ✅ Subagent Delegation
    │
    ├── Batch processing many files?
    │   └── ✅ Fan-Out with claude -p
    │
    └── Long-running tasks, close laptop?
        └── ✅ Remote Sessions (Claude Desktop/Web)
```

---

## Approval Checkpoint

**Research complete!** I've documented:

1. ✅ Official Anthropic recommendations (Git worktrees)
2. ✅ First principles (file isolation, context isolation)
3. ✅ 7 advanced patterns with diagrams and examples
4. ✅ Context management strategies
5. ✅ Decision tree for choosing patterns

**Next steps options:**
1. Create PowerShell helper scripts for worktree management?
2. Create `.worktreeinclude` file for your project?
3. ~~Set up custom subagents for your specific workflows?~~ ✅ **COMPLETED**
4. Something else?

---

## Part 8: Custom Subagents Created

Research subagents investigated best practices and created 7 specialized subagents:

### Subagents Installed

| Agent | Model | Mode | Purpose | File |
|-------|-------|------|---------|------|
| **code-reviewer** | `sonnet` | `plan` (read-only) | Pre-commit code review, security & quality analysis | `.claude/agents/code-reviewer.md` |
| **debugger** | `sonnet` | `acceptEdits` | Root cause analysis, systematic bug fixing | `.claude/agents/debugger.md` |
| **security-analyst** | `opus` | `plan` (read-only) | OWASP/CWE-based security audits | `.claude/agents/security-analyst.md` |
| **architect** | `opus` | `plan` (read-only) | System design review, dependency analysis | `.claude/agents/architect.md` |
| **performance-optimizer** | `sonnet` | `plan` (read-only) | Algorithm complexity, bundle size, N+1 queries | `.claude/agents/performance-optimizer.md` |
| **test-writer** | `sonnet` | `default` | Comprehensive test generation | `.claude/agents/test-writer.md` |
| **documentation-writer** | `sonnet` | `default` | JSDoc, README, ADRs, CHANGELOG | `.claude/agents/documentation-writer.md` |

### How to Use

```bash
# In any Claude Code session, invoke by name:
"Use the code-reviewer agent to check my changes"
"Use the debugger to fix this error: [paste error]"
"Use the security-analyst to audit the auth module"
"Use the architect to analyze the project structure"
"Use the performance-optimizer to find bottlenecks"
"Use the test-writer to add tests for [module]"
"Use the documentation-writer to document [file]"

# Or let Claude auto-delegate based on context:
"I just finished implementing the login feature"
# → Claude may auto-trigger code-reviewer, security-analyst, or test-writer

# List available agents:
/agents
```

### Multi-Session Pattern with Subagents

You can combine worktrees with subagents for powerful workflows:

```
WORKTREE A (feature/auth)
├── Claude Session 1
│   ├── Implement feature
│   ├── "Use test-writer to add tests"
│   └── "Use code-reviewer to check my work"
│
WORKTREE B (main)  
└── Claude Session 2
    ├── "Use security-analyst to audit the auth PR"
    └── "Use architect to review the design"
```
