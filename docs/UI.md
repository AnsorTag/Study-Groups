# UI checklist

Checked on 14 December 2026 in local headless Chromium with Playwright, synthetic accounts, SQLite and a fake model. Google controls were visible. No Google or Gemini network requests were made.

## Layout and typography

- [x] **One spacing scale and one type scale.**
  - How I checked: Inspected the shared rules in `app/static/style.css`. Components use the small, gap and pad spacing variables, system text and common heading sizes.
- [x] **Responsive at 380, 768 and 1280 pixels.**
  - How I checked: At all three widths, Chromium reported document width equal to viewport width and no visible control extending past the right edge on the registration, login, discovery, group and draft pages.
- [x] **Stable page loading.**
  - How I checked: A PerformanceObserver recorded zero layout shift unrelated to input on the sampled pages. Content arrives in server-rendered HTML with system fonts.

## The four states

- [x] **Loading.**
  - How I checked: Measured 0.2 ms from the local agenda submit event to the changed button label. The screenshot holds navigation for one submit to capture it. This measures the DOM change, not network latency.
- [x] **Empty.**
  - How I checked: A newly created group explained that no sessions were scheduled and when to return.
- [x] **Error.**
  - How I checked: Submitted an incorrect password and saw an inline authentication error. The agenda timeout displayed an editable default.
- [x] **Success.**
  - How I checked: Registration displayed confirmation. Saving an edited session redirected to its group with the topic, time and edited agenda.

## Keyboard and accessibility

- [x] **Keyboard-only main flow.**
  - How I checked: Typed credentials, used Tab and Enter to register, sign in, create a group and sign out. The agenda editor was exercised separately with Playwright controls.
- [x] **Visible focus.**
  - How I checked: Checked computed outline style after each Tab. The loading screenshot shows the location input outline.
- [x] **Text contrast of at least 4.5:1.**
  - How I checked: Python calculation using WCAG relative luminance on the CSS colours. Ink on page is 13.55:1, teal on page 6.72:1, white on teal 7.29:1 and red on white 7.53:1.
- [x] **Input labels.**
  - How I checked: Checked the DOM labels collection for visible inputs and textareas and inspected the shared form macros. Screen reader testing is pending.
- [x] **Titles and language.**
  - How I checked: Asserted nonempty titles and English document language in Chromium and inspected the Jinja title blocks.
- [x] **44 pixel touch targets.**
  - How I checked: Measured visible links, summaries, inputs, textareas and buttons on the sampled pages for a minimum width and height of 44 CSS pixels.

## The model feature

- [x] **Generation feedback.**
  - How I checked: Observed “Generating agenda…” on the submit button before the draft page loaded.
- [x] **Failure recovery.**
  - How I checked: A delayed fake timeout returned a default agenda and preserved the session fields. The form still allowed editing and generating another draft.
- [x] **Suggestion labelling.**
  - How I checked: A successful fake response showed “Gemini suggestion” and a reminder that the session had not been saved.

## Decisions

- [x] **Light theme only.**
  - How I checked: Verified contrast for the light palette. A second palette needs separate focus, contrast and form-control checks.

## Evidence

![Registration confirmation](evidence/registered.png)
![Login rejection](evidence/error.png)
![Discovery](evidence/discovery.png)
![New group without sessions](evidence/empty.png)
![Loading a suggestion](evidence/loading.png)
![Fallback after a simulated timeout](evidence/fallback.png)
![Editable suggestion from a fake response](evidence/suggestion.png)
![Saved session](evidence/scheduled.png)
