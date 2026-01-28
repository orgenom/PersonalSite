# Code Reviewer Subagent Research

## Part 1: Research Framework

### 1. Research Question
**How do we create the BEST code-reviewer subagent for Claude Code CLI that is read-only, comprehensive, and produces actionable, prioritized feedback?**

---

### 2. Competitive Research: Existing Solutions

#### Official Anthropic Documentation Examples

| Source | Pros | Cons |
|--------|------|------|
| **Anthropic Docs - Code Reviewer Example** | Simple, shows basic pattern with git diff workflow | Minimal system prompt, no structured output |
| **feature-dev plugin - code-reviewer.md** | Confidence scoring (0-100), filters to ≥80, clear output format | Uses non-read-only tools (TodoWrite), model: sonnet |
| **pr-review-toolkit - code-reviewer.md** | Detailed description with examples, good output format | Uses Opus (expensive), has write-capable tools |

#### Community Best Practices Identified

1. **Confidence-Based Filtering**: Rate issues 0-100, only report ≥80 confidence to reduce false positives
2. **CLAUDE.md Integration**: Check project-specific guidelines, not just generic best practices
3. **Structured Output**: Group by severity (Critical → Important → Minor)
4. **Git Diff Focus**: Review unstaged changes by default via `git diff`
5. **File/Line References**: Always include specific locations for actionability
6. **Proactive Examples in Description**: Use `<example>` blocks for reliable triggering

#### Gaps Identified
- Most examples include write tools (TodoWrite, Write, Edit)
- No pure "read-only" reviewer with explicit disallowedTools
- Security focus often underweighted
- Edge cases and error handling rarely emphasized
- No structured permission mode for plan/read-only

---

### 3. First Principles Analysis

#### What Makes Code Review Valuable?

1. **Defect Prevention**: Catch bugs before they reach production
2. **Security Hardening**: Identify vulnerabilities early
3. **Knowledge Transfer**: Reviewers learn codebase, authors get feedback
4. **Code Quality**: Maintain consistency and readability
5. **Technical Debt Reduction**: Prevent accumulation of problems

#### Core Review Categories (Ordered by Impact)

1. **🔴 Security** - Vulnerabilities, secrets, injection, auth issues
2. **🔴 Correctness** - Logic errors, race conditions, null handling
3. **🟠 Error Handling** - Missing catches, silent failures, fallbacks
4. **🟠 Edge Cases** - Boundary conditions, empty inputs, overflow
5. **🟡 Performance** - Obvious inefficiencies, memory leaks, N+1 queries
6. **🟡 Readability** - Naming, complexity, documentation
7. **🟢 Maintainability** - DRY, modularity, test coverage
8. **🟢 Style** - Project conventions, formatting (lowest priority)

#### Tool Requirements for Read-Only Review

| Tool | Purpose | Allow? |
|------|---------|--------|
| **Read** | Read file contents | ✅ Required |
| **Glob** | Find files by pattern | ✅ Required |
| **Grep** | Search for patterns | ✅ Required |
| **Bash** | Run git diff, git log | ✅ Required (restricted) |
| **LS** | List directories | ✅ Helpful |
| **Edit** | Modify files | ❌ DENY |
| **Write** | Create files | ❌ DENY |
| **TodoWrite** | Write to TODO list | ❌ DENY |

---

## Part 2: Roadmap

### 4. MVP Definition

**Minimum Viable Product**: A single `.md` file that:

1. Is strictly **read-only** (no Edit, Write, or file modification tools)
2. Uses **git diff** via Bash to identify changes
3. Reviews against **6 key categories**: Security, Correctness, Error Handling, Edge Cases, Performance, Readability
4. Uses **confidence scoring** (0-100 scale, threshold ≥75)
5. Outputs **structured feedback** by priority (Critical → Major → Minor)
6. Includes **file:line references** for every issue
7. Uses **Sonnet** model (best balance of capability/cost)

**In Scope**:
- YAML frontmatter with all configuration
- Comprehensive system prompt
- Clear triggering examples
- Structured output format specification
- Edge case handling guidance

**Out of Scope** (for MVP):
- Hooks for custom validation
- Integration with external linters
- Multi-file parallel review
- CI/CD integration scripts
- Custom skills injection

---

### 5. Resource Audit

| Resource | Status | Notes |
|----------|--------|-------|
| Claude Code CLI | ✅ Available | User's local installation |
| ~/.claude/agents/ directory | ✅ Available | User-level storage |
| .claude/agents/ directory | ✅ Available | Project-level option |
| Read/Glob/Grep/Bash tools | ✅ Built-in | Standard Claude Code tools |
| Git | ✅ Assumed | For diff/log commands |
| CLAUDE.md | ⚠️ Optional | Project may or may not have |

---

### 6. Implementation Roadmap

```mermaid
gantt
    title Code Reviewer Subagent Implementation
    dateFormat  YYYY-MM-DD
    
    section Research
    Fetch Anthropic docs           :done, r1, 2026-01-27, 1d
    Analyze community examples     :done, r2, 2026-01-27, 1d
    Define first principles        :done, r3, 2026-01-27, 1d
    
    section Design
    Define MVP scope               :done, d1, 2026-01-27, 1d
    Create YAML frontmatter        :active, d2, 2026-01-27, 1d
    Write system prompt            :active, d3, 2026-01-27, 1d
    
    section Delivery
    Generate complete .md file     :d4, 2026-01-27, 1d
    User saves to .claude/agents/  :d5, after d4, 1d
    Test with /agents command      :d6, after d5, 1d
```

---

## Final Deliverable

See the complete `code-reviewer.md` file specification below.

---

## Model Choice Rationale

| Model | Cost | Speed | Capability | Recommendation |
|-------|------|-------|------------|----------------|
| **Haiku** | Low | Fast | Basic | ❌ Too shallow for security analysis |
| **Sonnet** | Medium | Medium | Strong | ✅ Best balance for code review |
| **Opus** | High | Slow | Maximum | ⚠️ Overkill for most reviews |

**Recommendation**: Use `sonnet` as default. It provides sufficient depth for security analysis, bug detection, and nuanced code quality assessment without the cost of Opus. For simple/fast reviews, users can create a separate "quick-review" agent with Haiku.

---

## Permission Mode Rationale

| Mode | Description | Fit |
|------|-------------|-----|
| `default` | Standard prompts | ⚠️ Unnecessary for read-only |
| `plan` | Read-only exploration | ✅ Perfect fit |
| `dontAsk` | Auto-deny prompts | ⚠️ May block needed reads |
| `bypassPermissions` | Skip all checks | ❌ Dangerous |

**Recommendation**: Use `permissionMode: plan` to enforce read-only exploration and prevent any accidental writes.

