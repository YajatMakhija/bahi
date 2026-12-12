---
name: Bahi
description: A red-bound trade ledger for the pitch deck and dispatch desk.
colors:
  primary: "#142e30"
  binding: "#b23322"
  paper: "#f9f6eb"
  deck-ink: "#122f30"
  canvas: "#f4f3ed"
  surface: "#fffffc"
  rule: "#d8ddd4"
  muted: "#506461"
  tab: "#a42e1c"
  teal: "#146356"
  dispatch: "#f5bc62"
  dispatch-ink: "#162d2b"
  hold: "#fbe8db"
  hold-text: "#93311a"
  ready: "#dcf4e6"
  ready-text: "#09533d"
  white: "#ffffff"
typography:
  display:
    fontFamily: "Georgia, serif"
    fontSize: "clamp(45px, 5.45vw, 96px)"
    fontWeight: 500
    lineHeight: 1.03
    letterSpacing: "-0.04em"
  headline:
    fontFamily: "Georgia, serif"
    fontSize: "38px"
    fontWeight: 500
    lineHeight: 1.15
    letterSpacing: "-0.03em"
  title:
    fontFamily: "Segoe UI, Arial, sans-serif"
    fontSize: "26px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.03em"
  body:
    fontFamily: "Segoe UI, Arial, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: "normal"
  label:
    fontFamily: "Consolas, monospace"
    fontSize: "13px"
    fontWeight: 600
    lineHeight: 1.45
    letterSpacing: "0.04em"
rounded:
  badge: "5px"
  control: "6px"
  panel: "10px"
spacing:
  action-gap: "7px"
  row-gap: "10px"
  column-gap: "18px"
  panel-inset: "clamp(17px, 1.65vw, 28px)"
components:
  deck-action:
    backgroundColor: "{colors.binding}"
    textColor: "{colors.white}"
    padding: "15px 23px"
    rounded: "{rounded.control}"
  dashboard-link:
    backgroundColor: "{colors.deck-ink}"
    textColor: "{colors.white}"
    padding: "12px 20px"
    rounded: "{rounded.control}"
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.white}"
    padding: "9px 12px"
    rounded: "{rounded.control}"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.primary}"
    padding: "9px 12px"
    rounded: "{rounded.control}"
  dispatch-action:
    backgroundColor: "{colors.dispatch}"
    textColor: "{colors.dispatch-ink}"
    padding: "8px 10px"
    rounded: "{rounded.control}"
  buyer-search:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.primary}"
    padding: "9px 12px"
    rounded: "{rounded.control}"
  hold:
    backgroundColor: "{colors.hold}"
    textColor: "{colors.hold-text}"
    padding: "5px 9px"
    rounded: "{rounded.badge}"
  ready:
    backgroundColor: "{colors.ready}"
    textColor: "{colors.ready-text}"
    padding: "5px 9px"
    rounded: "{rounded.badge}"
  case-navigation:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.tab}"
    padding: "12px 0"
  dispatch-panel:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.white}"
    padding: "22px"
    rounded: "{rounded.panel}"
---

# Bahi design system

## Overview

**Creative North Star — The red-bound trade ledger**

The deck opens like a red-bound trade ledger. A goods carrier at the warehouse gate gives the buyer’s request a physical consequence. Cream paper, dark ink and a red italic word lead the eye from the question to the truck.

The dispatch desk uses the same book mark and a tighter grid. The owner can see what was invoiced, what arrived and what remains open alongside the separate order decision.

- Georgia headlines and a tilted red ledger mark
- Right-aligned rupee totals with Indian digit grouping
- A dark dispatch panel with a visible reason and next action

## Colors

Use warm paper and binding red for the deck. Carry red into the desk’s header and selected tab. Teal identifies a receipt or selected buyer. The order panel pairs dark ink with a gold primary button. Give white secondary buttons their own dark text so they remain readable against the dark panel.

## Typography

Use Georgia for the wordmark and top-level questions, Segoe UI or Arial for controls, and Consolas for slide metadata. Keep deck paragraphs within 42ch. Use tabular figures for ledger comparisons and keep each currency amount together.

## Layout

- Deck slides pair one question with an illustration, document or timeline in two equal columns separated by 4vw. At 800px and below, stack the content and reserve 64px for the fixed slide controls. Print at 1280 × 720px per slide.
- The desk spans 94% of the viewport up to 1510px. Its 21% buyer list and 28% action area flank the case. At 1080px and below, move buyers under the case. At 760px and below, stack case, order and buyers, with a jump link under the invoice totals. At 480px and below, display buyers in a single column.

## Elevation & Depth

Thin rules and background changes separate the desk panels. A soft shadow lifts a paper statement on the deck. The slide menu casts a smaller shadow above the reading surface.

## Shapes

Keep the ledger mark tilted 8 degrees counterclockwise and the binding edge visible. Use square statement sheets, circular previous and next controls, and small rounded corners on inputs, statuses and desk panels.

## Components

The header links the pitch to the desk. Conversation, Case file and Decision trace share the same buyer and ledger. The status strip announces the latest action. The dispatch panel keeps the requested amount, eligibility, reason and action together. Keep keyboard focus rings visible and respect reduced motion when changing slides.

Edit the [deck template](docs/deck/pitch.html), [deck stylesheet](docs/deck/deck.css), [truck illustration](web/truck.svg), [desk markup](web/dashboard.html) and [desk stylesheet](web/styles.css). Rebuild the deck via `python docs/deck/build.py`.

## Do's and Don'ts

- Keep the dashboard reachable from every slide.
- Label synthetic accounts, pending claims and confirmed credits separately.
- Give every speech response a readable text equivalent.
- Do not count an offer or screenshot as received cash.
- Do not communicate release eligibility through color alone.
- Do not hide the order decision behind a hover interaction.
