# Next-Page Figure and Table Placement Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ensure every active thesis figure and table is introduced in the prose before it appears and begins at the top of the following page.

**Architecture:** Apply an explicit `\clearpage` boundary immediately after each first textual introduction, then place the corresponding float with top-only placement. Treat `xltabular` and `longtable` separately because they are not ordinary floats: introduce them first and start them after an explicit page boundary. Verify ordering statically and pagination visually in the authoritative SJTU XeLaTeX build.

**Tech Stack:** XeLaTeX, SJTU thesis class, BibLaTeX/Biber, browser-based SJTU LaTeX editor.

---

### Task 1: Inventory active visual elements

**Files:**
- Inspect: `main.tex`
- Inspect: `contents/*.tex`

- [ ] **Step 1: Resolve the active `\input` graph from `main.tex`.**
- [ ] **Step 2: Enumerate active `figure`, `table`, `xltabular`, and `longtable` environments with labels and source lines.**
- [ ] **Step 3: Identify elements lacking an earlier prose reference and elements grouped under a shared introduction.**

### Task 2: Enforce introduction-first, next-page-top placement

**Files:**
- Modify: `contents/intro.tex`
- Modify: `contents/chapter_2.tex`
- Modify: `contents/chapter_3.tex`
- Modify: `contents/chapter_4.tex`
- Modify: `contents/chapter_5.tex`
- Modify: `contents/chapter_manufacturing.tex`
- Modify: `contents/chapter_validation.tex`
- Modify: `contents/chapter_ecn.tex`
- Modify: `contents/chapter_6.tex`
- Modify: `contents/appendix_1.tex`
- Modify: `contents/appendix_2.tex`
- Modify: `contents/appendix_3.tex`

- [ ] **Step 1: Add a specific first-reference sentence before every active visual element that lacks one.**
- [ ] **Step 2: Separate shared introductions so each consecutive visual element has its own preceding introduction.**
- [ ] **Step 3: Insert `\clearpage` after each first reference and immediately before the corresponding environment.**
- [ ] **Step 4: Change ordinary float placement to `[!t]`; leave multipage table environments nonfloating but start them after `\clearpage`.**

### Task 3: Static ordering audit

**Files:**
- Verify: all active files resolved from `main.tex`

- [ ] **Step 1: Confirm every labeled figure/table has an earlier `\ref{...}` in the active source.**
- [ ] **Step 2: Confirm every active visual environment is immediately preceded by a page boundary after its introduction.**
- [ ] **Step 3: Confirm inactive duplicate drafts are not part of the compiled input graph.**

### Task 4: Live synchronization and pagination verification

**Files:**
- Update: live SJTU LaTeX project `6a5f909388a17c774a79ad22`

- [ ] **Step 1: Synchronize only the modified active thesis files to the live project.**
- [ ] **Step 2: Compile with the configured XeLaTeX/TeX Live 2025 workflow.**
- [ ] **Step 3: Inspect every rendered figure/table page to verify that the element begins at the top and follows its introducing page.**
- [ ] **Step 4: Re-run citation, label/reference, duplicate-key, and definitive source-hash audits.**
