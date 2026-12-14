# UI checklist

Checked on 14 December 2026 in local headless Chromium with Playwright, synthetic accounts, SQLite and a fake model. Google controls were enabled for the local UI test. The browser exercised group creation and editing, membership, scheduling, draft review and logout. No Google or Gemini network requests were made.

## Layout and typography

- [x] **One spacing scale and one type scale.**
  - How I checked: Inspected the shared rules in `app/static/style.css`. Components use shared spacing variables from --xs to --xxl, system text and common heading sizes.
- [x] **Responsive at 380, 768 and 1280 pixels.**
  - How I checked: At all three widths, Chromium reported document width equal to viewport width and no visible control extending past the right edge on the registration, login, discovery, account, group, creation and draft pages.
- [x] **Stable page loading.**
  - How I checked: A PerformanceObserver recorded less than 0.001 cumulative layout shift unrelated to input per sampled page, including viewport changes. Content arrives in server-rendered HTML with system fonts.

## The four states

- [x] **Loading.**
  - How I checked: Measured 0.8 ms from the local agenda submit event to the changed button label. The screenshot holds navigation for one submit to capture it. This measures the DOM change, not network latency.
- [x] **Empty.**
  - How I checked: The first sign-in offered groups to join. A new owner saw a scheduling prompt and a member saw when to check back.
- [x] **Error.**
  - How I checked: Submitted an incorrect password and saw an inline authentication error. The agenda timeout displayed an editable default.
- [x] **Success.**
  - How I checked: Registration displayed confirmation. Saving an edited session redirected to its group with the topic, time and edited agenda.

## Keyboard and accessibility

- [x] **Keyboard-only main flow.**
  - How I checked: Used Tab, typing and Enter for registration, sign-in and logout. Playwright also created and edited a group and submitted the session form.
- [x] **Visible focus.**
  - How I checked: Checked computed outline style after each Tab. The agenda review screenshot shows keyboard focus on the location field.
- [x] **Text contrast of at least 4.5:1.**
  - How I checked: Python calculation using WCAG relative luminance on the CSS colours. Ink on white is 14.04:1, muted text on the pale panel 5.77:1, white on teal 6.50:1 and the error message 7.97:1.
- [x] **Input labels.**
  - How I checked: Checked the DOM labels collection for visible inputs and textareas and inspected the shared form macros. Screen reader testing is pending.
- [x] **Titles and language.**
  - How I checked: Asserted nonempty titles and English document language in Chromium and inspected the Jinja title blocks.
- [x] **44 pixel touch targets.**
  - How I checked: Measured visible links, summaries, inputs, textareas and buttons on the sampled pages for a minimum width and height of 44 CSS pixels.

## The model feature

- [x] **Generation feedback.**
  - How I checked: Observed “Generating…” on the submit button and a progress message before the draft page loaded.
- [x] **Failure recovery.**
  - How I checked: A delayed fake timeout returned a default agenda and preserved the session fields. The form still allowed editing and generating another draft.
- [x] **Suggestion labelling.**
  - How I checked: A successful fake response showed “Gemini suggestion ready.” and a reminder that the session had not been saved.

## Decisions

- [x] **Light theme only.**
  - How I checked: Verified contrast for the light palette. A second palette needs separate focus, contrast and form-control checks.

## Evidence

These local screenshots use fictional accounts and courses. The previous captures remain in the evidence directory for comparison.

![My Groups and upcoming sessions](evidence/new-mine.png)
![Discover Groups](evidence/new-discover.png)
![First sign-in](evidence/new-empty.png)
![Account and Google linking](evidence/new-account.png)
![Registration form](evidence/new-register.png)
![Registration confirmation](evidence/new-registered.png)
![Login rejection](evidence/new-error.png)
![Create Group](evidence/new-create.png)
![Member permissions](evidence/new-member.png)
![New owner view](evidence/new-owner-empty.png)
![Waiting for generation](evidence/new-loading.png)
![Simulated timeout and editable fallback](evidence/new-fallback.png)
![Editable suggestion from a fake response](evidence/new-suggestion.png)
![Owner view after scheduling](evidence/new-owner.png)
![Mobile My Groups](evidence/new-mobile.png)
![Mobile scheduling](evidence/new-mobile-schedule.png)

## Final keyboard and state verification · 14 December 2026

Playwright drove headless Chromium against local Uvicorn, temporary SQLite accounts and a fake model. Each width (380, 768 and 1280 CSS pixels) passed 23 page and state checkpoints. The main flow used Tab, Enter and typing, including the native start date and time fields. The test opened the standalone sessions and missing-group URLs directly. No external sign-in or model request was made.

| Screen | Observations |
| --- | --- |
| Registration and login | Blank forms, account creation confirmation, incorrect password and successful login |
| Account | Unlinked account details, rejected password and recovery through navigation |
| My Groups and Discover | First-use prompt, joined group without meetings, upcoming meeting link, available groups and exhausted discovery list |
| Group details | Member view, owner with empty schedule, keyboard expansion of Edit Group, saved edit and missing-group error |
| Scheduling and draft | Loading text recorded on submit, simulated timeout, editable fallback, confirmed retry, successful suggestion and saved manual changes |
| Sessions and sign-out | Saved meeting details on the group and standalone list, followed by return to sign-in |

The browser reported no horizontal document overflow, out-of-bounds controls or JavaScript errors. Python applied the WCAG relative luminance formula to computed text and background colours, including controls and status messages. The lowest sampled ratio was 5.77:1. The native date/time input originally lost its outer focus outline on internal segments. The shared outline now also applies on focus within that input. Computed outline checks passed on the repeated keyboard runs.

Form submissions use shared busy feedback. Read-only navigation uses browser loading indicators. This exercise sampled applicable states and did not simulate every possible server failure or test a screen reader.
