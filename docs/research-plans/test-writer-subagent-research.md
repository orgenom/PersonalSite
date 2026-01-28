# Test Writer Subagent Research

## Part 1: Research Framework

### 1. Research Question
**How do we create the BEST test-writer subagent for Claude Code CLI that automatically generates high-quality, comprehensive tests that follow existing codebase patterns and run successfully?**

---

### 2. Competitive Research: Existing Solutions

#### Official Anthropic Documentation Analysis

| Source | Pros | Cons |
|--------|------|------|
| **Anthropic Docs - Subagent Patterns** | Clear YAML frontmatter spec, tool access control, hooks support | No test-writer example provided |
| **Built-in Explore Subagent** | Fast, read-only exploration model | Not designed for code generation |
| **Debugger Example** | Shows Edit tool usage for fixing code | Focused on debugging, not test creation |

#### Best Practices from Existing Agents in This Codebase

| Agent | Key Patterns |
|-------|--------------|
| **architect.md** | Rich description with `<example>` blocks for triggering, `permissionMode: plan`, read-only workflow with clear steps |
| **security-analyst.md** | Proactive triggering examples, structured output format, step-by-step workflow |
| **performance-optimizer.md** | Uses `model: sonnet` for speed, clear analysis categories |

#### Industry Testing Best Practices

| Practice | Description | Priority |
|----------|-------------|----------|
| **Behavior-Driven Testing** | Test what code does, not how it does it | 🔴 Critical |
| **Arrange-Act-Assert Pattern** | Clear test structure (Given-When-Then) | 🔴 Critical |
| **Edge Case Coverage** | Boundary conditions, empty inputs, nulls | 🔴 Critical |
| **Error Path Testing** | Exception handling, failure modes | 🔴 Critical |
| **Minimal Mocking** | Prefer integration over mocks when possible | 🟠 High |
| **Descriptive Test Names** | Tests as documentation | 🟠 High |
| **Single Assertion Focus** | One logical assertion per test | 🟡 Medium |
| **Fast Execution** | Tests should run quickly | 🟡 Medium |
| **Deterministic Results** | No flaky tests | 🟡 Medium |

#### Framework Detection Patterns

| Framework | Detection Method |
|-----------|-----------------|
| **Vitest** | `vitest.config.*`, `"vitest"` in package.json |
| **Jest** | `jest.config.*`, `"jest"` in package.json |
| **Pytest** | `pytest.ini`, `conftest.py`, `pyproject.toml` |
| **Mocha** | `.mocharc.*`, `"mocha"` in package.json |
| **Playwright** | `playwright.config.*` |
| **Cypress** | `cypress.config.*` |
| **Testing Library** | `@testing-library/*` in package.json |

---

### 3. First Principles Analysis

#### What Makes Test Generation Valuable?

1. **Defect Prevention**: Catch bugs during development, not production
2. **Regression Safety**: Prevent reintroduction of fixed bugs
3. **Documentation**: Tests describe expected behavior
4. **Refactoring Confidence**: Safe code changes with test coverage
5. **Design Feedback**: Hard-to-test code indicates design problems

#### Core Coverage Categories (Ordered by Value)

1. **🔴 Happy Path** - Primary use case, expected inputs, normal flow
2. **🔴 Error Cases** - Exception handling, invalid inputs, failure modes
3. **🔴 Boundary Conditions** - Min/max values, limits, thresholds
4. **🟠 Edge Cases** - Empty inputs, null/undefined, special characters
5. **🟠 Async Behavior** - Promises, callbacks, timeouts, race conditions
6. **🟠 State Transitions** - State machine flows, lifecycle events
7. **🟡 Integration Points** - API calls, database operations, file I/O
8. **🟡 Performance** - Timeouts, memory, scalability (when applicable)

#### Tool Requirements for Test Writing

| Tool | Purpose | Required? |
|------|---------|-----------|
| **Read** | Read existing code and tests | ✅ Critical |
| **Write** | Create new test files | ✅ Critical |
| **Edit** | Update existing test files | ✅ Critical |
| **Bash** | Run tests, detect framework | ✅ Critical |
| **Glob** | Find test files, source files | ✅ Critical |
| **Grep** | Search for patterns, imports | ✅ Critical |
| **LS** | List directories | ✅ Helpful |

---

## Part 2: Roadmap

### 4. MVP Definition

**Minimum Viable Product**: A single `.md` file that:

1. **Detects testing framework** via package.json, config files
2. **Discovers existing test patterns** in the codebase
3. **Generates tests** following existing conventions
4. **Runs tests** to verify they pass/fail appropriately
5. **Covers all key areas**: Happy path, errors, edge cases, async
6. **Uses Sonnet model** for speed (patterns are well-established)

**In Scope (MVP)**:
- Complete YAML frontmatter with optimal configuration
- Framework-agnostic detection logic
- Comprehensive system prompt with workflow
- Clear output format specification
- Test naming conventions
- Coverage categories guidance

**Out of Scope (MVP)**:
- Hook-based test validation
- Custom test runner integrations
- Performance benchmarking tests
- Mutation testing integration
- Coverage threshold enforcement

---

### 5. Resource Audit

| Resource | Status | Notes |
|----------|--------|-------|
| **Anthropic Subagent Docs** | ✅ Fetched | Complete frontmatter spec |
| **Existing Agent Examples** | ✅ Available | architect.md, security-analyst.md, performance-optimizer.md |
| **Testing Framework Detection** | ✅ Pattern Known | package.json, config file patterns |
| **Write/Edit Tool Access** | ✅ Available | Required for test generation |
| **Bash Tool Access** | ✅ Available | Required for running tests |

---

### 6. Implementation Roadmap

```mermaid
gantt
    title Test Writer Subagent Implementation
    dateFormat  YYYY-MM-DD
    section Research
    Fetch Anthropic Docs       :done, r1, 2026-01-27, 1d
    Analyze Existing Agents    :done, r2, 2026-01-27, 1d
    Research Testing Practices :done, r3, 2026-01-27, 1d
    
    section Implementation
    Write YAML Frontmatter     :active, i1, 2026-01-27, 1d
    Write System Prompt        :i2, after i1, 1d
    Add Workflow Steps         :i3, after i2, 1d
    Add Coverage Categories    :i4, after i3, 1d
    
    section Validation
    Review Against Docs        :v1, after i4, 1d
    Test in Project            :v2, after v1, 1d
```

---

## Deliverable: Complete Subagent Specification

The final deliverable will be a complete `.md` file at `.claude/agents/test-writer.md` with:

1. **Optimal YAML Frontmatter**
   - `name: test-writer`
   - `description`: Rich with `<example>` blocks for reliable triggering
   - `tools`: Read, Write, Edit, Bash, Grep, Glob, LS
   - `model: sonnet` (fast, patterns well-established)
   - `permissionMode: default` (needs write access)
   - `color`: green (success/tests theme)

2. **Complete System Prompt**
   - Testing philosophy
   - Framework detection workflow
   - Pattern discovery steps
   - Coverage categories with examples
   - Test structure guidelines
   - Output format specification
   - Verification steps (run tests)

3. **Key Differentiators**
   - Follows existing codebase patterns
   - Behavior-focused, not implementation-focused
   - Runs tests to verify success
   - Clear naming conventions
   - Comprehensive coverage guidance
