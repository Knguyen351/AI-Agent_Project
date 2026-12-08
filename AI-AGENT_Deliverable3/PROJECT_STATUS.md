# Development status — Career Launch Agent

Updated December 2, 2026.

## Completed development

| Area | Implemented evidence |
| --- | --- |
| Employer integration | `job_sources.py` implements provider adapters; `career.search()` aggregates configured feeds and reports failures. `sources.json` contains 14 employer boards. |
| Interactive search | `app.py`, `filters.py`, and `enhancements.py` support US scope, states, work arrangement, IT categories, career levels, company, keyword, date, employment and annual salary. |
| Résumé comparison | PDF/DOCX/TXT extraction and pasted text; results ordered by shared skill keyword count with inspectable shared/missing terms. |
| Application tracker | Save results, edit status and notes, and export/import portable JSON in `tracker.py`. Data is session-local. |
| Navigation and appearance | Four visible pages, short main search form, collapsed optional controls, consistent light/dark colors, responsive cards. |
| Classroom demonstration | Explicit fictional sample mode with applications disabled; sample saves remain labeled in the tracker. |
| Documentation | README includes selected project/problem/users, API/data plan, pipeline, architecture, UI sketch, anticipated challenges, status and AI statement. Diagrams are image files and visible in GitHub. |
| Email implementation | Verified manual preview/send, daily or weekday scheduling with local timezone, pause/resume, opt-in skill evidence, shared URL reservations. Infrastructure and live delivery remain deployment work. |
| Saved searches | Named private bookmark restores filters and refreshes live results; previously unseen matches are labeled. |
| Optional pilot AI | Profile-based coaching function exists separately from the public dashboard. Requires credentials and opt-in; no successful live call is claimed. |

## Verification in this revision

- Seven new offline backend tests passed: saved search persistence, canonical deduplication, shared delivery history, skill consent and evidence, timezone/weekend schedules, pause/configuration checks, uncertain delivery and legacy history.
- Python compilation passed. The Streamlit package was unavailable in the revision environment and dependency installation failed due to network restrictions. Existing browser/UI tests could not be rerun. Prior browser/adapter checks in the supplied project do not establish current end-to-end behavior.
- No actual email, hosted worker, or live feed verification was performed in this revision. Lenovo and UNC Health have direct career-site links only.
- Saved searches use private bookmark URLs without accounts; the bare home URL cannot restore a previous search. A schedule stores the selected filter snapshot; save again after editing filters.

## Remaining development and next milestones

| Priority | Remaining step | Evidence needed to finish |
| --- | --- | --- |
| 1 | Present the working prototype in class | Live search and/or explicitly identified sample walkthrough; explain the diagrams and limitations using `DEMO.md`. |
| 2 | Confirm the target deployment | Check navigation, styles, supporting image files, source warnings, and result links after uploading this release to the connected GitHub branch. |
| 3 | Finish production email infrastructure | Persistent shared database and always-on worker; mailbox receipt, saved filters, consent/unsubscribe, retries and restart recovery checked on the actual host. |
| 4 | Evaluate relevance | Manually review at least 20 real result postings for IT category, location, career level and résumé evidence; record false positives and adjust rules. |
| 5 | Improve source coverage and record quality | Add tested employers/providers, structured locations and salaries, cross-source deduplication, and reliable closed-posting detection. |
| 6 | Validate usability with students | Observe several students searching and saving a job without guidance; fix unclear controls and document findings. |
| 7 | Evaluate optional AI coaching | Configure an appropriate model, bound costs, assess evidence accuracy, and decide whether to integrate it into the public workflow. |

## Current limits

- Source coverage and endpoint caps prevent a comprehensive national job inventory.
- Keyword overlap is an explanation aid, not a qualification assessment or hiring prediction.
- Résumé text and tracker records are session-local; export the tracker to retain it.
- Scheduled alerts can run daily or weekdays, at most three new matches per run; manual previews use the same deduplication history.
- Streamlit Cloud alone does not supply the worker or persistent shared database.
- Demo postings are fictional and must not be presented as proof of an external API connection.
- Live Resend, a deployed scheduler, classroom presentation, and student evaluation are not claimed as complete.
