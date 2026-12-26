---
title: "English Language and Translation Standard"
created: 2026-10-27
modified: 2026-10-27
type: reference
status: published
lang: en
tags:
  - topic/learning
  - type/reference
  - system/guidelines
related:
  - "[[depth-standard]]"
  - "[[content-levels]]"
  - "[[frontmatter-standard]]"
---

# English Language and Translation Standard

English is the default language for new and revised explanatory material in this vault. This replaces older instructions requiring Russian titles, prose, or code comments. Existing Russian chapters remain available while translation proceeds; an untranslated chapter is not silently treated as reviewed.

The purpose is consistent terminology and a direct connection to primary technical documentation. English alone does not improve an explanation. A translation must preserve the reasoning, conditions, uncertainty, worked examples, counterexamples, and exercises that make the material useful.

## Write for understanding

Use natural English, not word-for-word Russian sentence structure. Introduce a technical term through the problem or mechanism it names, then use it consistently. Distinguish related concepts explicitly: training from inference, validation from evaluation, authentication from authorization, and a proposed tool call from an executed operation.

Keep coherent paragraphs and causal transitions. Use a table for comparable dimensions, a list for genuinely parallel items, and a diagram when its structure answers a question. Do not turn prose into fragments merely to shorten it. [[depth-standard]] defines the broader instructional criteria.

Translate headings, display text in links, diagram labels, table labels, exercise prompts, explanations, and explanatory code comments. Keep API identifiers, commands, syntax, URLs, model IDs, and exact fixture strings intact unless a deliberate, tested example change requires otherwise. Preserve meaningful non-English quotations, titles, or linguistic examples when the subject requires them, and explain them in English.

## Preserve the knowledge graph

Keep existing file paths and note identifiers stable during translation. Translate the display label in `[[target|display label]]`, not the target. Preserve aliases that existing links rely on. Before changing a heading, search for incoming wiki and Markdown heading links and update affected anchors. If a public anchor must remain stable, use a documented compatibility approach rather than assume a translated heading keeps the same anchor.

Check prerequisite order and explain why a neighboring topic matters. Translation should not erase a difficult section simply because a shorter English introduction is easier to write. If restructuring removes repetition or corrects a claim, record it as an editorial change, separate from translation.

## Record language and evidence separately

Set `lang: en` only after the reader-facing text has been reviewed in English. It describes language, not factual accuracy. Absence of Cyrillic characters is a useful screening signal, not proof of translation or review; conversely, a quoted Russian example does not make an otherwise English chapter untranslated.

Update `modified` for an edit. Preserve `created`, `sources_checked`, source access dates, and technical review status unless the corresponding work actually happened. Translating a model catalog does not refresh its availability, prices, or capabilities. Dated snapshots must remain visibly dated.

For each batch, record the exact files, substantive changes, verification performed, and remaining scope. A translation inventory and a technical audit answer different questions. Do not label the entire vault English or current while most chapters are still pending.

## Verify the result

Read the English chapter as a learning sequence, comparing it with the source for missing qualifications and changed meaning. Check that code still does what the explanation says, that equations and units retain their meaning, and that local links resolve. Render translated diagrams because English label widths can alter the layout.

Treat automated prose flags as evidence to inspect. They may mistake metadata, code placeholders, or correctly repeated terminology for prose defects. Fix actual writing problems; document false positives rather than damage the explanation to obtain a clean score. Structural checks cannot establish factual correctness or learning quality.
