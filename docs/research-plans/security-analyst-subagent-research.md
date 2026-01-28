# Security Analyst Subagent Research

## Part 1: Research Framework

### 1. Research Question

**How can we create an optimal security-analyst subagent for Claude Code CLI that performs comprehensive, read-only security audits with deep vulnerability detection, severity classification, and actionable remediation guidance?**

---

### 2. Competitive Research

#### Existing Solutions Analyzed

| Solution | Pros | Cons |
|----------|------|------|
| **Anthropic's built-in code-reviewer example** | Simple, official template; read-only | Generic, not security-focused; lacks CVE refs |
| **Snyk CLI** | Dependency scanning, CVE database, CI integration | Only dependencies, not code patterns; requires account |
| **Semgrep** | Pattern-based static analysis, OWASP rules | Learning curve, rule maintenance, no reasoning |
| **SonarQube** | Comprehensive analysis, IDE plugins | Complex setup, high false positives, paid features |
| **GitHub CodeQL** | Deep semantic analysis, CVE detection | Query language complexity, GitHub-only best integration |
| **Bandit (Python)** | Python-specific, AST-based | Single language only |
| **ESLint security plugins** | JavaScript-focused, configurable | Rules-based, no contextual reasoning |
| **Trivy** | Container/IaC/code scanning | Less focus on application code logic |

#### Key Gaps Identified

1. **No reasoning-based analysis** — Existing tools use pattern matching, not understanding
2. **High false positive rates** — Static tools lack context awareness
3. **No code understanding** — Tools can't explain *why* something is vulnerable
4. **Siloed scanning** — Separate tools for deps, secrets, code patterns
5. **No remediation quality** — Fixes are generic, not context-aware

#### Our Opportunity

A Claude-powered security analyst can:
- Reason about code semantics, not just patterns
- Understand business logic context
- Cross-reference multiple vulnerability types simultaneously
- Provide contextual, specific fix recommendations
- Explain the exploit chain and impact

---

### 3. First Principles Analysis

#### Core Components of Security Analysis

1. **Threat Modeling** — Understanding what attackers would target
2. **Vulnerability Detection** — Identifying weaknesses in code
3. **Impact Assessment** — Determining severity and exploitability
4. **Remediation Guidance** — Providing actionable fixes
5. **Evidence Collection** — Supporting findings with proof

#### Security Categories (OWASP Top 10 2021 + CWE Top 25 2023)

| Category | OWASP | Key CWEs |
|----------|-------|----------|
| **Broken Access Control** | A01:2021 | CWE-862, CWE-863, CWE-639 |
| **Cryptographic Failures** | A02:2021 | CWE-327, CWE-328, CWE-798 |
| **Injection** | A03:2021 | CWE-79, CWE-89, CWE-78, CWE-94 |
| **Insecure Design** | A04:2021 | CWE-209, CWE-256, CWE-501 |
| **Security Misconfiguration** | A05:2021 | CWE-16, CWE-611, CWE-942 |
| **Vulnerable Components** | A06:2021 | CWE-937, outdated deps |
| **Authentication Failures** | A07:2021 | CWE-287, CWE-306, CWE-384 |
| **Data Integrity Failures** | A08:2021 | CWE-502, CWE-829 |
| **Logging Failures** | A09:2021 | CWE-778, CWE-117 |
| **SSRF** | A10:2021 | CWE-918 |

#### Tool Requirements

1. **Read** — Analyze file contents for vulnerability patterns
2. **Grep** — Search for secrets, hardcoded credentials, patterns
3. **Glob** — Find relevant security-sensitive files
4. **Bash** — Run dependency audits (`npm audit`, `pip-audit`), secret scanners

#### Output Requirements

1. **Severity Classification** — Critical, High, Medium, Low
2. **CWE/CVE References** — Link to authoritative sources
3. **Proof of Vulnerability** — Line numbers, code snippets
4. **Remediation Steps** — Specific, implementable fixes
5. **CVSS-style scoring rationale** — Attack vector, complexity, impact

---

## Part 2: Roadmap

### 4. MVP Definition

**Minimum Viable Product**: A read-only security analyst subagent that:

✅ **IN SCOPE (MVP)**:
- Injection vulnerability detection (SQL, XSS, Command, Path Traversal)
- Authentication/authorization flaw identification
- Hardcoded secrets and credential detection (via Bash + gitleaks/trufflehog patterns)
- Dependency vulnerability checking (npm audit, pip-audit)
- Input validation analysis
- CORS/CSRF misconfigurations
- Cryptography misuse patterns
- Severity classification (Critical/High/Medium/Low)
- CWE references for findings
- Confidence scoring (same as code-reviewer: ≥75 to report)
- Actionable remediation guidance

❌ **OUT OF SCOPE (Future)**:
- Container security scanning
- Infrastructure-as-Code analysis
- Runtime analysis/dynamic testing
- API security testing (requires running server)
- Compliance framework mapping (SOC2, PCI-DSS)
- Automated fix generation
- Custom rule configuration

---

### 5. Resource Audit

#### Required Resources

| Resource | Purpose | Availability |
|----------|---------|--------------|
| **Read tool** | Analyze source code | ✅ Built-in |
| **Grep tool** | Pattern searching for secrets | ✅ Built-in |
| **Glob tool** | Find security-sensitive files | ✅ Built-in |
| **Bash tool** | Run audit commands | ✅ Built-in |
| **Claude Opus model** | Deep reasoning for security implications | ✅ Available |
| **OWASP Top 10 knowledge** | Framework reference | ✅ In prompt |
| **CWE database knowledge** | Vulnerability classification | ✅ In prompt |

#### Bash Commands Available

```bash
# JavaScript/Node.js
npm audit --json

# Python
pip-audit --format=json 2>/dev/null || pip list --outdated

# Ruby
bundle audit check

# Go
go list -m -json all

# Secret patterns (grep-based, no external tool required)
grep -rn "password\s*=\s*['\"][^'\"]+['\"]" --include="*.{js,ts,py,java,go,rb}"
grep -rn "api[_-]?key\s*[:=]" --include="*.{js,ts,py,java,go,rb,env}"
grep -rn "BEGIN (RSA|DSA|EC|OPENSSH) PRIVATE KEY" .
```

---

### 6. Implementation Roadmap

```mermaid
gantt
    title Security Analyst Subagent Implementation
    dateFormat  YYYY-MM-DD
    section Phase 1: Core
    Create subagent file          :p1, 2026-01-27, 1d
    Define YAML frontmatter       :p1a, 2026-01-27, 1d
    Write system prompt           :p1b, 2026-01-27, 1d
    section Phase 2: Testing
    Test on sample codebases      :p2, after p1b, 2d
    Refine detection patterns     :p2a, after p2, 1d
    Adjust confidence thresholds  :p2b, after p2a, 1d
    section Phase 3: Documentation
    Add usage examples            :p3, after p2b, 1d
    Create test cases             :p3a, after p3, 1d
```

---

## Complete Subagent Specification

The complete security-analyst.md file has been created at:
`.claude/agents/security-analyst.md`

### Key Design Decisions

1. **Model: opus** — Security analysis requires deep reasoning about attack chains, subtle vulnerabilities, and context-aware impact assessment. Opus provides the necessary depth.

2. **Permission Mode: plan** — Enforces read-only behavior at the framework level, preventing any accidental modifications.

3. **Confidence Threshold: 75** — Same as code-reviewer to maintain consistency and reduce false positives.

4. **CWE References** — Every finding includes CWE ID for standardized vulnerability classification.

5. **Severity Mapping** — CVSS-aligned severity (Critical ≥9.0, High 7.0-8.9, Medium 4.0-6.9, Low <4.0).

6. **Tools Selection**:
   - `Read`: Analyze code for vulnerability patterns
   - `Grep`: Search for secrets, sensitive patterns
   - `Glob`: Find security-relevant files
   - `Bash`: Run `npm audit`, `pip-audit`, secret scanning commands
   - `LS`: Directory exploration for finding config files

7. **Disallowed Tools**: All modification tools explicitly blocked to ensure read-only operation.
