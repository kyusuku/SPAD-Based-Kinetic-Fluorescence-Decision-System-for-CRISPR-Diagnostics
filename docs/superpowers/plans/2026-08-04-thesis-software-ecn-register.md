# Thesis Software ECN Register Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the incomplete two-item thesis ECN record with a complete, evidence-traceable register of software changes made between the original upstream fork point and the maintained fork release.

**Architecture:** Chapter 8 will provide the controlled baseline, hardware no-change statement, compact ECN index, and engineering rationale. The appendix will hold the auditable WAS/IS forms, affected items, verification evidence, and abbreviated commit identifiers for each ECN. The repository comparison `origin/main...fork/main` is the source of truth; supporting design documents and generated artifacts are evidence, not separate product changes.

**Tech Stack:** Git history, LaTeX/SJTU thesis template, React/Vite/Vitest dashboard, Python analysis scripts, live SJTU LaTeX editor.

---

### Task 1: Establish the controlled repository baseline

**Files:**
- Inspect: Git refs `origin/main` and `fork/main`
- Record in: `contents/chapter_ecn.tex`

- [ ] Fetch both remotes and verify the merge base.
- [ ] Record the upstream baseline `81671e3b`, maintained fork `17e30300`, and the 76-file diff summary.
- [ ] Inspect the original and final calibration configurations so the WAS/IS statements use actual released behavior.

### Task 2: Build the ECN taxonomy

**Files:**
- Modify: `contents/chapter_ecn.tex`
- Modify: `contents/appendix_1.tex`

- [ ] Preserve ECN-01 for calibration/model control and correct ECN-02 to describe the UI revision rather than falsely claiming the original UI was histogram-only.
- [ ] Add ECNs for acquisition integrity and active time, sequential detection and replay, serial protocol compatibility, deployment, validation analysis, reproducible raw-run export, and 30-second block-mean visualization.
- [ ] Keep test-harness and documentation changes as cross-cutting verification evidence rather than inflating them into separate engineering changes.

### Task 3: Rewrite Chapter 8

**Files:**
- Modify: `/tmp/spad-thesis-revision.PBb4Jo/contents/chapter_ecn.tex`

- [ ] Introduce the distinction between the DR3 physical baseline and repository software baseline.
- [ ] Add a repository configuration table and a nine-item ECN summary table.
- [ ] Add concise engineering descriptions, reasons, impacts, limitations, and appendix pointers for ECN-01 through ECN-09.
- [ ] State explicitly that the operational 30 microgram per millilitre rule is not a universal qPCR or clinical detection limit.

### Task 4: Rewrite the appendix forms

**Files:**
- Modify: `/tmp/spad-thesis-revision.PBb4Jo/contents/appendix_1.tex`

- [ ] Replace the two-form introduction with a nine-form controlled register.
- [ ] For each ECN, provide WAS, IS, reason, affected items, verification evidence, and abbreviated commits.
- [ ] Retain the separate mechanical no-change appendix and avoid claiming that software changes altered optical or electronic hardware.

### Task 5: Verify and publish the LaTeX changes

**Files:**
- Compile: `/tmp/spad-thesis-revision.PBb4Jo/main.tex`
- Synchronize: live SJTU project `6a5f909388a17c774a79ad22`

- [ ] Compile locally with the available TeX Live toolchain and resolve all new errors, undefined references, and overfull boxes caused by the ECN edits.
- [ ] Render and inspect the Chapter 8 and ECN appendix pages.
- [ ] Replace only `contents/chapter_ecn.tex` and `contents/appendix_1.tex` in the live project and compile again.
- [ ] Download the resulting live source/PDF and compare the synchronized TeX files byte-for-byte with the audited local versions.
