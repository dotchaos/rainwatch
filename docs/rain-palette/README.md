# Precipitation palette (Nov 30)

The palette is applied exactly as specified, in one place (`:root --rain-*` in `card/src/styles.css`). Next rain and Looking ahead, and both keys, read from it.

| Class | Hex | Contrast with white |
|---|---|---|
| Dry | #E3E6E9 (unchanged; Looking ahead's #E3E7EA now uses it too) | 1.25 |
| Possible | #A9C7DA | 1.77 |
| Light | #729FBE | 2.83 |
| Moderate | #3D739F | 5.06 |
| Heavy | #153D65 | 11.13 |

Looking ahead has no Possible class, so only Dry, Light, Moderate and Heavy appear there.

Unchanged: forecast logic, thresholds, layout, wording, the missing-data hatching, the compact key (Dry omitted), the accessible segment names and the selection outline.

## Adjacent-segment contrast (WCAG 2.2 SC 1.4.11, 3:1 for graphical objects)
Measurements come from `eval.py`, with results in `eval.json`. Colour-vision simulation uses Machado et al. (2009) at full severity.

| Pair | Normal | Grayscale | Protanopia | Deuteranopia | Tritanopia | 3:1 |
|---|---|---|---|---|---|---|
| Dry–Possible | 1.41 | 1.41 | 1.37 | 1.44 | 1.41 | **fails** |
| Possible–Light | 1.60 | 1.60 | 1.56 | 1.63 | 1.59 | **fails** |
| Light–Moderate | 1.79 | 1.79 | 1.75 | 1.81 | 1.75 | **fails** |
| Moderate–Heavy | 2.20 | 2.20 | 2.23 | 2.17 | 2.15 | **fails** |
| Dry–Light | 2.26 | 2.26 | 2.14 | 2.35 | 2.24 | fails |
| Dry–Moderate | 4.04 | 4.04 | 3.73 | 4.25 | 3.91 | passes |
| Dry–Heavy | 8.88 | 8.88 | 8.34 | 9.25 | 8.42 | passes |
| Possible–Moderate | 2.86 | 2.86 | 2.73 | 2.95 | 2.78 | fails |
| Possible–Heavy | 6.29 | 6.29 | 6.10 | 6.41 | 5.99 | passes |
| Light–Heavy | 3.93 | 3.93 | 3.91 | 3.94 | 3.76 | passes |

For comparison, the previous palette's adjacent steps were 1.01, 1.44, 1.65 and 2.30. Dry–Possible rises from 1.01 to 1.41, which is the main objective.

**Note: no five-step ramp can pass 3:1 at every step.** The ratios multiply along the ramp. Four steps of 3:1 need 81:1 end to end, but the maximum possible is 21:1, and this ramp spans 8.88:1 from Dry to Heavy.

The class distinction therefore does not rely on colour alone:
- every segment has a text accessible name;
- the key labels each class;
- the panel and Forecast evidence state the class in words.

Whether this satisfies SC 1.4.11 is a design-review judgement.

**Colour-vision deficiencies.** Lightness is ordered the same way in every simulation, so the ramp keeps its order. Tritanopia shifts the hues to teal; the ramp stays monotonic.

## Missing data, focus and text
- **Missing-data hatch:** unchanged. Its area-average colour is about #EDEEEF, 1.08:1 against Dry. It is told apart by its stripes (1.7:1 within the pattern) and by its key entry and note, as before.
- **Keyboard focus:** the old single #1F2B33 ring would have been only 1.30:1 on the new Heavy and 2.86:1 on Moderate, so I made it two-tone:
  - a 2px #1F2B33 outer ring, at least 5.1:1 on Dry, Possible and Light;
  - plus a 2px white inner ring, 5.06:1 on Moderate and 11.13:1 on Heavy.

  Every segment therefore gets at least 3:1 from one of the two rings. This is a focus-style change only, flagged for review.
- **Selection outline:** unchanged. Its top and bottom edges sit on white (about 16:1). Its sides can sit next to a dark neighbouring segment, where the contrast is lower, as before.
- **Text over coloured segments:** none. Neither Next rain nor Looking ahead draws text on a segment, and all key text sits on white.

## Screenshots
Production layout, 320 and 390 px:
- `possible-*.png`: possible rain only;
- `mixed-*.png`: all four rain classes, missing data and Looking ahead;
- `sim-*.png`: normal, grayscale, protanopia, deuteranopia and tritanopia side by side;
- `focus-*.png`: focus on a Heavy and a Possible segment.

## Compliance statement
This palette does **not** meet a 3:1 contrast between every pair of adjacent segments, so this change does **not** claim full WCAG 2.2 conformance for the Next rain bar or the Looking ahead strips. The measured limits are:
- **Adjacent ratios:** every adjacent ratio is below 3:1 (1.41 to 2.20, about the same under all four simulations).
- **Missing-data hatch:** it averages about 1.08:1 against Dry and is told apart by its stripes, not by colour.

What does not depend on telling colours apart (verified by tests, and by a keyboard check in a browser):
- **Segments:** every segment is a button whose accessible name gives its time window and class in words (for example "1–7 PM, light rain, about 0.2 inches").
- **Evidence:** the same windows and classes are listed as buttons in Forecast evidence.
- **Key:** it names each class in text, with the full name as the accessible name.
- **Panel:** it states the class and its intensity range in words.
- **Keyboard:** Tab, Enter or Space, Escape and Close all work.
- **Focus:** the two-tone ring gives at least 3:1 on every segment.

## Corrections made before merging
- **Dry-stretch overflow at 320 px:** fixed. The " · " separator now sits outside the unbreakable time-range span, so a long line wraps before it. Page overflow at 320 px is now 0 px for the possible-only, mixed and live cards.
- **"About 0.00 inches":** a supported amount below 0.005″ is no longer shown in the headline, accessible names or panel. The period keeps its class, and the original interval amounts stay in Forecast evidence.
