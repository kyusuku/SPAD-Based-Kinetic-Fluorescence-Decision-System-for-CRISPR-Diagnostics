# Thesis Concept Selection and Citation Audit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the live thesis describe the implemented LED/filter/collinear reader accurately, select that architecture through a defensible evidence-based matrix, and leave no undefined, unused, misplaced, or malformed bibliography citations.

**Architecture:** Treat the live SJTU LaTeX project as the delivery target and a read-only source export as the audit workspace. Establish the deployed software contract from `model_equations.json` and `src/app/utils/concentrationPredictor.js`, revise concept-selection prose against that contract, build a bibliography-to-citation graph across active TeX inputs, then compile and inspect the live PDF.

**Tech Stack:** XeLaTeX/SJTUThesis, BibLaTeX/Biber, React implementation evidence, shell/Python read-only audit commands, SJTU LaTeX web editor and PDF viewer.

---

### Task 1: Capture the current live-source baseline

**Files:**
- Inspect: live `main.tex`
- Inspect: live `contents/*.tex`
- Inspect: live `refs.bib`
- Compare: `model_equations.json`
- Compare: `src/app/utils/concentrationPredictor.js`

- [ ] **Step 1: Save a read-only source snapshot from the live SJTU project**

Download the current source archive without importing it back into the project. Extract it into a unique directory under `/tmp` and run `unzip -t` before analysis.

- [ ] **Step 2: Resolve the active document graph**

Read every uncommented `\input{...}` and `\include{...}` reachable from `main.tex`. Exclude inactive duplicate chapters from citation and terminology conclusions, but report their presence separately.

- [ ] **Step 3: Verify the deployed processing contract**

Confirm that `model_equations.json` specifies bins 1924--1964, background bins 2600--3839, and the linear model. Confirm that the browser implementation uses an inclusive window and a mean background.

### Task 2: Audit the bibliography and citation graph

**Files:**
- Modify: live `refs.bib`
- Modify as needed: live active `contents/*.tex`

- [ ] **Step 1: Extract bibliography keys and active citation keys**

Parse every entry key from `refs.bib` and every key inside active `\cite`, `\parencite`, `\textcite`, `\autocite`, and `\nocite` commands. Ignore commented TeX.

- [ ] **Step 2: Produce four explicit sets**

Report defined-and-cited keys, defined-but-unused keys, cited-but-undefined keys, and duplicate bibliography keys. The required final state is zero entries in the last three sets.

- [ ] **Step 3: Inspect every retained citation in context**

For each cited key, read the complete sentence and surrounding paragraph. Place the citation immediately after the claim it supports, split compound claims when one source does not support both parts, and avoid attaching a citation only to a chapter-ending sentence.

- [ ] **Step 4: Verify bibliography metadata**

Check author, title, year, journal or publisher, DOI/URL, and access date where applicable against the publisher page, DOI record, official technical note, or original paper. Prefer primary literature and official technical documentation.

- [ ] **Step 5: Resolve unused entries honestly**

Add an in-text citation only when the source directly supports an existing relevant claim. Remove duplicate or irrelevant entries instead of forcing them into the prose.

### Task 3: Correct the implemented architecture and time-gating terminology

**Files:**
- Modify: live `contents/intro.tex`
- Modify: live `contents/chapter_3.tex`
- Modify: live `contents/chapter_4.tex`
- Modify: live `contents/chapter_5.tex`
- Modify: live `contents/appendix_1.tex`
- Modify as needed: live `contents/abstract.tex`, `contents/digest.tex`, `contents/discussion.tex`, `contents/summary.tex`, and `contents/future_works.tex`

- [ ] **Step 1: Apply one system classification everywhere**

Use: “pulsed-LED, dual-OD5-filtered, collinear SPAD fluorescence reader with post-acquisition histogram-window integration and background correction.”

- [ ] **Step 2: Remove unsupported active-gating claims**

State that the detector records the complete 3840-bin histogram. Describe the selected bins as post-acquisition histogram windowing, not active detector gating or validated fluorescence-lifetime gating.

- [ ] **Step 3: Preserve the scientific limitation**

State that bin duration and the instrument-response function were not established, so temporal separation of fluorescence from excitation leakage was not validated.

### Task 4: Revise the concept-selection process and matrix

**Files:**
- Modify: live `contents/chapter_4.tex`
- Modify: live `contents/chapter_3.tex`
- Modify: live `contents/appendix_1.tex`

- [ ] **Step 1: Add a feasibility screen before weighted selection**

Screen active time-gating concepts out of the implemented design because detector gate control, timing calibration, and an instrument-response measurement were unavailable. Retain them as future concepts rather than describing them as implemented.

- [ ] **Step 2: Score feasible filter-based concepts using documented evidence**

Use the existing normalized weights and the following evidence-based core rows:

```text
LED + filter + collinear:  signal 5, rejection 3, temporal 2,
                          feasibility 5, safety 5, alignment 4, total 3.90
LED + filter + orthogonal: signal 3, rejection 4, temporal 2,
                           feasibility 3, safety 5, alignment 3, total 3.20
```

Explain that collinear receives higher signal, feasibility, and alignment scores because it uses the fabricated single-axis fixture and produced the calibration data. Orthogonal retains the better leakage-rejection score.

- [ ] **Step 3: Bound the dual-OD5 conclusion**

Write that the two filters provided operational attenuation under the tested conditions. Do not claim complete blocking or measured OD10 system performance because no direct spectral-rejection or replicated LED-blocked experiment was retained.

- [ ] **Step 4: Make the selection outcome unambiguous**

Select LED + filter + collinear as the project-constrained winner. Keep active time-gated architectures as higher-complexity future alternatives.

### Task 5: Synchronize every signal-processing equation

**Files:**
- Modify: live `contents/chapter_5.tex`
- Modify: live `contents/chapter_validation.tex`
- Modify as needed: live `contents/chapter_3.tex`, `contents/chapter_4.tex`, and appendices

- [ ] **Step 1: Correct the histogram bounds**

Replace active 1924--1963/40-bin descriptions with 1924--1964 inclusive/41 bins.

- [ ] **Step 2: Correct the background estimator**

Replace median-background equations with the deployed mean-background calculation over bins 2600--3839.

- [ ] **Step 3: Use one equation everywhere**

Use:

```tex
B_i=\frac{1}{1240}\sum_{t=2600}^{3839}H_i(t),
\qquad
Y_i=\sum_{t=1924}^{1964}\left[H_i(t)-B_i\right].
```

- [ ] **Step 4: Search for stale variants**

Search all active TeX for `1963`, `40-bin`, `median`, `hardware gating`, `detector gate`, and `R_{\text{FPTG}}`. Retain a match only when it explicitly describes an unimplemented alternative.

### Task 6: Apply direct live edits and compile

**Files:**
- Modify: live files identified in Tasks 2--5

- [ ] **Step 1: Apply the audited file contents directly in the SJTU editor**

Edit only the affected live files. Do not replace the project from the source archive.

- [ ] **Step 2: Recompile with the live XeLaTeX toolchain**

Wait for the build to finish and inspect the complete log. Required results: output PDF generated, zero fatal errors, zero undefined citations, zero undefined references, and zero duplicate labels.

- [ ] **Step 3: Re-run the bibliography-to-citation graph on the final live source**

Confirm every retained bibliography entry is cited and every citation key is defined.

### Task 7: Rendered-PDF quality audit

**Files:**
- Inspect: live compiled PDF

- [ ] **Step 1: Inspect every changed page in the live viewer**

Check concept tables, equations, bibliography pages, page breaks, captions, headers, and citation rendering.

- [ ] **Step 2: Inspect the complete bibliography**

Verify that author names, titles, journals, years, DOI/URL fields, line wrapping, and access dates render legibly and consistently.

- [ ] **Step 3: Perform final source searches**

Confirm no active text calls the implemented system time-gated, no active equation uses the stale 40-bin/median calculation, and no active prose claims quantitatively proven LED-leakage blocking.

- [ ] **Step 4: Report remaining limitations separately from errors**

List any nonfatal pre-existing typography warnings that remain, and distinguish them from citation, reference, or scientific-consistency failures.
