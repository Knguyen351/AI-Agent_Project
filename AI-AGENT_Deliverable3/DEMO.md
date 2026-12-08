# Classroom demo — Career Launch Agent

Allow about five minutes. Start the app and open this guide before class.

## Preparation

- Confirm the GitHub README displays the pipeline, architecture, and UI sketch images.
- Keep the application open in a browser. Double-click the Windows launcher to run locally without PowerShell, or open the existing Streamlit deployment.
- Use a short résumé excerpt containing skills such as Windows, troubleshooting, hardware, Python and Linux. Avoid displaying personal contact details during a presentation.
- Try a live search before class. Source responses and vacancies can change. Keep the clearly labeled sample mode available for an offline walkthrough.

## Walkthrough

| Step | Action | What it demonstrates |
| --- | --- | --- |
| 1 | Open **Find jobs** and explain the three main controls. | A user can start without registration or a large form. |
| 2 | Choose **Selected states**, open **More filters**, select NC/SC and an IT field, then select **Search jobs** using **Live employer feeds**. | Real source retrieval and interaction with location/role filters. Open source warnings if any and explain partial coverage. |
| 3 | Open a result's **View job** link, if live matches are available. | The application leads the user to the actual employer application page. |
| 4 | Open **Match jobs to your résumé**, paste text, and search again. Expand **Details & résumé fit**. | Skill evidence and keyword ordering; explain that this is not an LLM qualification score. |
| 5 | Select **Save job**, open **Saved jobs**, change status to Applied, add a note and save. Download a tracker backup. | Application tracking, user state and a portable backup. |
| 6 | Change **Appearance** between Light and Dark, then return to **Find jobs**. | Consistent theme and preserved in-session results. |
| 7 | Open **Project overview**, then show the README pipeline and `PROJECT_STATUS.md`. | Architecture, implemented stages, completed work and remaining milestones. |
| 8 | Open **Email alerts** and explain configuration/readiness. | Planned recurring delivery and an honest distinction between implemented code and a verified hosted service. |

## If the network or live feeds are unavailable

In **Find jobs → More filters**, select **Demo sample jobs** as the listing source. Set Location to **Anywhere in the US**, leave optional career/role/employer/employment filters blank, use no keyword or salary minimum, and select **Search jobs**. Six fictional postings demonstrate the interface, résumé comparison, filtering and tracker.

The sample banner remains visible. Application buttons are disabled, sample records stay labeled in the tracker, and the demo cannot create new email alert preferences. State clearly that this mode demonstrates local behavior rather than proving a live integration. A separate successful live search is needed to demonstrate the employer API integration.

## Questions to be ready to answer

- Where does the job data come from? Explain `sources.json`, provider adapters, normalization, caching and failure warnings.
- How are jobs matched? Explain title/location rules, experience estimates, optional metadata filters and shared résumé skill keywords.
- Where is AI used? Explain AI-assisted development and the separate optional pilot coaching API. The current public search is deterministic.
- Where is data stored? Résumé/tracker: current session; tracker backups: downloaded JSON; email preferences/history: SQLite on a shared persistent host.
- What is next? Refer to the remaining milestones in `PROJECT_STATUS.md`, especially live email deployment and student relevance/usability testing.

## New saved-search and alert demonstration (live mode)

- Select Location → Selected states, choose NC and SC, Early career and Help desk and desktop support. Optionally select an employer beside Location. Search live, name the search, and save it. Bookmark the private URL, then reload it to demonstrate restored filters, last refresh time, and new-match labels.
- Under results, open Email me now to verify an email, preview up to three unseen matches and confirm sending; optional résumé matching uses shared keyword evidence. Use Schedule alerts for daily/weekday frequency, time zone and pause/resume. These actions require real Resend configuration; use the non-sending backend tests if credentials are unavailable. Demo records never create alerts.
- Lenovo and UNC Health are direct-site shortcuts only. Do not claim that their jobs are aggregated.
