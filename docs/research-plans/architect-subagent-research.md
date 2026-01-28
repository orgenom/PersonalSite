# Architecture-Reviewer Subagent Research Plan

## Part 1: Research Framework

### 1. Research Question (Confirmed)
**How do we create an optimal architecture-reviewer subagent for Claude Code CLI that provides comprehensive, expert-level architectural analysis including SOLID principles, design patterns, dependency analysis, and generates actionable recommendations with migration paths?**

---

### 2. Competitive Research: Existing Solutions

#### 2.1 Official Anthropic Subagent Examples
From the [official Claude Code subagents documentation](https://docs.anthropic.com/en/docs/claude-code/subagents):

| Example | Focus | Tools | Model | Strengths | Gaps |
|---------|-------|-------|-------|-----------|------|
| **code-reviewer** | Code quality, security, maintainability | Read, Grep, Glob, Bash | inherit | General review checklist, proactive use | No architectural focus |
| **debugger** | Root cause analysis, bug fixing | Read, Edit, Bash, Grep, Glob | inherit | Systematic debugging workflow | Writes code, not read-only |
| **data-scientist** | SQL, BigQuery analysis | Bash, Read, Write | sonnet | Domain-specific | Different domain |
| **db-reader** | Read-only DB queries | Bash (validated) | inherit | Hook-based validation | Database-specific |

**Gap Analysis**: No existing subagent focuses on **architectural review** - evaluating system design, module boundaries, dependency direction, scalability, and design patterns.

#### 2.2 Existing code-reviewer.md in Workspace
The [code-reviewer.md](../code-reviewer.md) in this workspace is well-structured with:
- ✅ Confidence scoring system (75+ threshold)
- ✅ Six review categories (Security, Correctness, Error Handling, Edge Cases, Performance, Readability)
- ✅ Clear output format with file locations
- ✅ Git-based workflow

**Missing from code-reviewer for architecture**:
- ❌ SOLID principles evaluation
- ❌ Dependency direction analysis
- ❌ Module boundary assessment
- ❌ Design pattern identification
- ❌ Scalability considerations
- ❌ API design consistency
- ❌ Diagram generation (mermaid)
- ❌ Migration path recommendations

#### 2.3 Architecture Analysis Frameworks

| Framework | Key Concepts | Relevance |
|-----------|--------------|-----------|
| **Clean Architecture** (Robert C. Martin) | Dependency Rule - dependencies point inward; Entities → Use Cases → Interface Adapters → Frameworks | Core principle for dependency direction analysis |
| **SOLID Principles** | SRP, OCP, LSP, ISP, DIP | Foundation for class/module design evaluation |
| **Hexagonal/Ports & Adapters** | Domain isolation, pluggable adapters | Architecture pattern recognition |
| **Domain-Driven Design** | Bounded contexts, aggregates, domain layer | Large-scale modularity assessment |

---

### 3. First Principles: Core Components

#### 3.1 What IS Architecture?
From Martin Fowler: "Architecture is about the important stuff. Whatever that is."
- **Decisions that are hard to change** later
- **Shared understanding** of system design among developers
- **Structural decisions** that affect multiple components

#### 3.2 Architecture Review Core Dimensions

| Dimension | What to Evaluate | Why It Matters |
|-----------|------------------|----------------|
| **Dependency Direction** | Do dependencies point toward stable abstractions? | Prevents coupling to volatile implementation details |
| **Module Boundaries** | Are modules cohesive internally, loosely coupled externally? | Enables independent development and testing |
| **Layering** | Are layers properly separated (UI, domain, data)? | Isolates business logic from infrastructure |
| **Abstraction Quality** | Are interfaces well-designed? | Enables extension without modification |
| **Scalability Design** | Can the system grow horizontally/vertically? | Supports future growth |
| **State Management** | Is state properly encapsulated and synchronized? | Prevents data inconsistencies |
| **Error Strategy** | Is error handling consistent and hierarchical? | Ensures system resilience |
| **Testability** | Are components independently testable? | Enables quality assurance |

#### 3.3 SOLID Principles (Deep Dive)

| Principle | Definition | Detection Signals |
|-----------|------------|-------------------|
| **S**ingle Responsibility | One reason to change | Large files, mixed concerns, "and" in class names |
| **O**pen-Closed | Open for extension, closed for modification | Switch statements on types, frequent source changes |
| **L**iskov Substitution | Subclasses must be substitutable | Type checks, overridden methods that break contracts |
| **I**nterface Segregation | Clients shouldn't depend on unused methods | Fat interfaces, many empty implementations |
| **D**ependency Inversion | Depend on abstractions, not concretions | Direct instantiation of dependencies, no DI |

#### 3.4 Common Architectural Anti-Patterns

| Anti-Pattern | Description | Signals |
|--------------|-------------|---------|
| **God Object** | One class handles all control | Huge files, many dependencies, "Manager/Controller" suffix |
| **Big Ball of Mud** | No perceivable architecture | Circular dependencies, no clear layers |
| **Spaghetti Architecture** | Tangled dependencies | Import cycles, deep coupling |
| **Leaky Abstractions** | Implementation details leak through | Domain objects with DB annotations |
| **Distributed Monolith** | Microservices with tight coupling | Synchronous chains, shared databases |
| **Anemic Domain Model** | Data without behavior | DTOs everywhere, services with all logic |

---

## Part 2: Roadmap

### 4. MVP Definition

**Scope**: Architecture-reviewer subagent that analyzes codebases for architectural quality

#### In Scope (MVP):
1. **SOLID principles analysis** - Detect violations with confidence scoring
2. **Dependency direction analysis** - Identify improper dependency flows
3. **Module boundary assessment** - Evaluate cohesion and coupling
4. **Design pattern detection** - Identify patterns (and misuse)
5. **Mermaid diagram generation** - Dependency graphs, component diagrams
6. **Layered output format** - Current state → Issues → Recommendations → Migration path
7. **Read-only mode** - Analysis only, no modifications
8. **Bash access** - For dependency graphs, file structure, git analysis

#### Out of Scope (MVP):
- Automated refactoring
- Performance profiling
- Security vulnerability scanning (use code-reviewer)
- Database schema analysis
- Infrastructure/DevOps review

---

### 5. Resource Audit

| Resource | Purpose | Availability |
|----------|---------|--------------|
| **Opus model** | Complex architectural reasoning | ✅ Available via `model: opus` |
| **Read tool** | File content analysis | ✅ Built-in |
| **Grep tool** | Pattern searching (imports, dependencies) | ✅ Built-in |
| **Glob tool** | File discovery | ✅ Built-in |
| **Bash tool** | Dependency graphs, git history, structure analysis | ✅ Built-in |
| **LS tool** | Directory listing | ✅ Built-in |
| **Mermaid syntax** | Diagram generation | ✅ Rendered in Markdown |

**Bash Commands for Architecture Analysis**:
```bash
# Dependency graph via imports
grep -r "import\|require\|from" --include="*.ts" .

# File structure analysis
find . -type f -name "*.ts" | head -50

# Git history for change frequency (hotspots)
git log --pretty=format: --name-only | sort | uniq -c | sort -rn | head -20

# Module size analysis
wc -l $(find . -name "*.ts" -o -name "*.js") | sort -n

# Circular dependency detection (basic)
npx madge --circular src/
```

---

### 6. Roadmap

```mermaid
gantt
    title Architecture-Reviewer Subagent Development
    dateFormat  YYYY-MM-DD
    section Research
    Fetch Anthropic docs          :done, r1, 2026-01-27, 1d
    Research architecture principles :done, r2, 2026-01-27, 1d
    Analyze existing subagents    :done, r3, 2026-01-27, 1d
    
    section Design
    Define review categories      :done, d1, 2026-01-27, 1d
    Design confidence system      :done, d2, 2026-01-27, 1d
    Create output format          :done, d3, 2026-01-27, 1d
    
    section Implementation
    Write YAML frontmatter        :active, i1, 2026-01-27, 1d
    Write system prompt           :active, i2, 2026-01-27, 1d
    Add mermaid templates         :active, i3, 2026-01-27, 1d
    
    section Delivery
    Deliver complete .md file     :milestone, m1, 2026-01-27, 0d
```

---

## Deliverable: Complete Subagent Specification

The complete `architect.md` file is provided below, ready to save to `.claude/agents/architect.md`.
