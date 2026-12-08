# Career Launch Agent

Find IT jobs, compare résumé skills, and organize applications in a Python/Streamlit dashboard.

**Start here:** [Class demo](DEMO.md) · [Development status](PROJECT_STATUS.md) · [Architecture](docs/architecture.png) · [UI sketch](docs/ui_sketch.png)

## Selected project option, problem, and intended users

**Selected project option:** an AI-assisted job-search agent application, built with Python and Streamlit and integrated with employer job feeds.

Graduating students spend time searching separate employer sites, checking location and experience requirements, and keeping track of applications. Career Launch Agent brings configured employer listings into one place, lets users narrow the results, and links them to the original application page.

The primary users are graduating Information Systems and Computer Science students, including students at Catawba College, and early-career IT job seekers. Intern, Early, Mid, and Senior filters also support a wider range of applicants. The initial subject areas are help desk, desktop support, networking, data centers, systems/cloud, and cybersecurity.

The public dashboard matches jobs using rules and shared skill keywords. Optional AI coaching exists in the separate profile-based pilot code; the dashboard does not call an LLM to rank applicants or determine qualifications.

## Current working pipeline

![Current search pipeline: live employer feeds or explicitly selected demo data, normalization, filtering, optional résumé keyword matching, and job cards](docs/pipeline.png)

[Open full-size pipeline](docs/pipeline.png) · [Scalable diagram](docs/pipeline.svg) · [Editable diagram source](docs/pipeline.dot)

This diagram documents the implemented search flow. The same pipeline is visible inside the application's **Project overview** page. Demo data is a separate, explicitly selected input and does not call employer APIs.

## Prototype features and navigation

| Page | What the user can do |
| --- | --- |
| **Find jobs** | Enter a keyword, choose a US location, employer and career level, and select **Search jobs**. Open **More filters** for states, IT fields, work arrangement, employment type, age, salary, or demo data. |
| **Find jobs → Match jobs to your résumé** | Upload a text-based PDF, DOCX, or TXT résumé, or paste text. Search again to sort by shared skill keywords and inspect the evidence on each card. |
| **Saved jobs** | Update application status and notes. Download or import a JSON tracker backup. |
| **Email alerts** | Verify an email address, opt in, and save the latest live search filters when Resend is configured. |
| **Project overview** | See the problem, pipeline diagram, working features, and remaining development work. |

The **Appearance** selector provides coordinated light and dark palettes. Search results, saved jobs, and résumé text stay available during navigation in the same session. Results use two columns on larger screens and stack on narrow screens. There is no login page.

### Preliminary UI sketch

![Dashboard layout sketch with persistent navigation, a short search form, optional advanced filters and résumé input, and job cards](docs/ui_sketch.png)

[Open full-size sketch](docs/ui_sketch.png) · [Editable vector sketch](docs/ui_sketch.svg)

The sketch separates the main search task from optional controls. Extra filter choices start collapsed, and each job card has an employer link, save action, and details section. Actual screenshots may vary by screen size.

## Data and API plan

### Retrieval and source coverage

`sources.json` configures 14 employer boards. `career.search()` gathers their results using up to six concurrent workers. `job_sources.py` has adapters for Greenhouse, Lever, SmartRecruiters, and Amazon careers search. The current board list uses Greenhouse, SmartRecruiters, and Amazon; Lever support is available for future configured boards.

Read-only HTTPS requests retrieve JSON. Provider adapters apply timeouts and bounded retries, handle provider pagination where implemented, and map responses into a common record. A source failure produces a visible warning while results from reachable sources remain usable. The dashboard caches live results for up to 15 minutes.

Coverage is limited to configured employers and adapter request limits. It is not a complete search of every US job. Amazon search is a public endpoint that can change; its current adapter fetches at most 50 results for each configured phrase/location search. Each provider's terms and rate limits must be checked before expanding use.

### Processing and matching

| Stage | Current behavior |
| --- | --- |
| Normalize | Extract title, company, location, description, and application URL. Keep publication date, employment, salary, experience, and minimum-qualification metadata when supplied. Convert HTML descriptions to text. |
| Validate and deduplicate | Accept HTTPS application links and remove repeated normalized URLs. Different URLs for the same opening can still appear separately. |
| Filter | Match IT role title terms, US scope/states, remote eligibility, career level, company, and optional keyword. Apply age, annual USD salary, and employment filters. |
| Rank with résumé | Extract text and count shared terms from `sources.json`'s skill vocabulary. Show shared skills and skills to verify. No résumé is required. |
| Present | Show job cards, sort choices, ten results per page, source warnings, and an explicit empty state. The user opens the employer posting to apply. |
| Optional email | Save verified email/filter preferences in SQLite; a separate worker selects up to three unseen matches per daily or weekday run and sends employer links through Resend. |

Career levels are estimates from employer metadata, title signals, and minimum-experience text. Employment inference can also be imperfect. Generic remote postings without identifiable US eligibility are excluded. Review the actual requirements on the employer site.

Salary filtering uses the advertised annual USD range's upper bound. Hourly, non-USD, and absent ranges are treated as unknown. Unknown dates and salaries have explicit inclusion controls. Link checks report HTTP reachability; a successful response does not prove an opening is still accepting applicants.

### Storage and privacy

Résumé text and saved application notes remain in Streamlit session state. Navigating between pages preserves them, but a new session or server restart can lose them. Download a tracker backup before leaving. Résumé text and tracker notes are not saved in email subscriptions. With explicit consent, only recognized résumé skill keywords are stored.

Verified subscriptions and delivery reservations use SQLite. Credentials belong in environment variables or deployment secrets. The separate pilot modules retain profile-based matching, optional coaching, and reporting code; that workflow is not an account system in this dashboard.

## Application architecture

![Application architecture showing the Streamlit dashboard, employer adapters, filters, session tracker, and separately configured database, worker, Resend, and pilot AI integration](docs/architecture.png)

[Open full-size architecture](docs/architecture.png) · [Scalable diagram](docs/architecture.svg) · [Editable diagram source](docs/architecture.dot)

The dashboard serves interaction; the worker handles scheduled delivery. For email, both processes must share the same database. The optional coaching API belongs to the separate profile-based pilot path and requires explicit opt-in and credentials.

## Anticipated development challenges and responses

| Challenge | How it is addressed / next action |
| --- | --- |
| Changing feeds, rate limits, and incomplete employer coverage | Separate provider adapters, bound requests, cache results, and expose source failures. Expand boards after testing provider permissions and response formats. |
| Relevant titles with unsuitable experience requirements | Use career-level rules and show original requirements. Compare a reviewed set of real postings with student feedback before trusting relevance estimates. |
| Ambiguous locations and remote eligibility | Match known US labels and state metadata, expose work arrangement choices, and ask applicants to confirm eligibility on the employer page. Improve structured location parsing as sources allow. |
| Confusing interface and conflicting theme colors | Keep a short primary search row, collapse optional settings, use consistent page navigation, and check actual browser rendering in both themes and on a narrow screen. |
| Closed postings and duplicate records | Normalize URLs, cache for a bounded interval, and offer on-demand link checks. Add source-specific closure detection and cross-source deduplication later. |
| Reliable scheduled emails and durable storage | Verify consent, reserve delivery records to limit duplicates, and use a persistent shared database/worker. Test real Resend delivery and recovery on the target host before a public pilot. |

## Development status report

**Completed:** employer adapters; US/experience/role filters; résumé extraction and keyword evidence; session tracker with backup; redesigned navigation and themes; explicit demo mode; pipeline, architecture, and UI diagrams; documentation and regression checks.

**Remaining:** evaluate relevance with students; extend employer coverage; improve inference and duplicate detection; deploy durable hosted storage and scheduling; verify real mailbox delivery and unsubscribe behavior on the target host; complete and document the in-class demonstration.

See [PROJECT_STATUS.md](PROJECT_STATUS.md) for implementation evidence, testing results, and the remaining milestones. See [DEMO.md](DEMO.md) for a repeatable walkthrough and a clearly labeled offline alternative.

## AI assistance statement

ChatGPT assisted with project planning, Python code generation and revision, Streamlit layout and theme changes, troubleshooting, source integration ideas, test design, and documentation. Substantial portions of the code and documentation were AI-generated. The student developer is responsible for reviewing the implementation, understanding it, checking results, and explaining the project in class.

AI-assisted development is separate from runtime AI. The current dashboard uses deterministic filters and résumé keyword overlap. The optional OpenAI coaching function in `career.py` belongs to the separate pilot workflow, requires a configured model and API key plus profile opt-in, and falls back when unavailable. No successful live coaching request is claimed by this release.

## Run in Streamlit Cloud or VS Code

This is one project for both environments. **The entry point is `app.py`.** Public search, résumé matching, the demo, and the portable tracker require no login or API credentials.

### Streamlit Community Cloud / existing GitHub deployment

1. Extract the ZIP and upload the project files into the same GitHub directory that currently holds your app. Include the supporting Python/JSON files, `styles.css`, `.streamlit/config.toml`, and `docs/` images.
2. Commit the changes to the deployment's connected branch. Keep the existing main-file path: `app.py` at the root, or, for example, `AI-AGENT/app.py` in that folder.
3. Keep `requirements.txt` with `app.py`. Reboot the deployment if a dependency or styling update has not appeared after redeployment.
4. Open the app and use **Find jobs**. No invitation codes, signup email list, or password settings are needed.

If the project lives in a GitHub subfolder, also place a copy of `.streamlit/config.toml` at the repository root so Streamlit can read its native theme defaults. The application also applies its palette through `presentation.py` and `styles.css`.

### Windows, without PowerShell

Install Python 3.12 or newer, open the extracted folder, and double-click **Start_Career_Launch_Agent.cmd**. It creates a local virtual environment, installs the requirements, and starts the app in your browser. The first run needs an internet connection. Keep the launcher window open while using the app.

In VS Code, choose **Command Prompt** as the terminal profile if preferred. From the project folder:

```cmd
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

If Windows cannot find `py`, install Python with its launcher, or use `python -m venv .venv` if `python --version` works. This project does not require a fixed `py -3.12` command.

### macOS / Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

### Updating an existing copy

Replace the supplied source files together, including the new styles and documentation. Preserve your private `.env`, existing `data/` directory, and local `.venv/`; those are not included in the download. Reinstall `requirements.txt` after updating dependencies.

## Daily email setup

The dashboard supports **up to three new matches per email**, on demand or scheduled daily/on weekdays. No email is sent without verification and explicit confirmation or schedule consent.

1. Create a Resend account and API key. Set `RESEND_API_KEY`, `EMAIL_FROM=onboarding@resend.dev` and `ALERT_EMAIL` (your Resend account email) in `.env`. The test sender only sends to your own Resend account email; for other recipients use a verified sending domain. No Gmail password is needed. Keep `.env` private. `CAREER_APP_URL` provides an optional link back to the app.
2. Run a **live** search. Select **Save this search** and give it a name. Bookmark the resulting private URL (keep it private: anyone with this URL can access/change those non-account search filters). Reopening that URL restores the filters, fetches fresh jobs and marks previously unseen matches. Opening the bare app URL starts a new session; there is no account or browser cookie. One saved search per bookmark; updating it resets its match history when filters change. **Refresh jobs** bypasses the 15-minute cache. A search records matches returned, not all possible vacancies.
3. Under results, select **Email me now** or **Schedule alerts**, then verify the email address using the code. Preview and confirm manual delivery, or set frequency, time and timezone and explicitly save the schedule. Pause/resume via Email alerts after verifying the same address. The schedule uses the exact current search filters at setup; re-save it if you change the saved search. An opt-in shares only skill keywords with the email matcher, never the original résumé.
4. Run `python manage.py subscriptions` for a non-sending preview. `python manage.py subscriptions --send` processes due schedules only. For automatic delivery, run `python manage.py worker` on an always-on host. `CAREER_TZ` and `CAREER_SEND_AT` supply defaults for older subscriptions (America/New_York, 08:00). The worker polls approximately every 30 seconds; it catches up later the same local day if it was offline at the requested time. No email is sent on an empty run. Manual and scheduled deliveries share one per-recipient URL history, including older delivery records.
5. Web and worker must use the **same persistent SQLite database** (`CAREER_DB` can set the path). `compose.yaml` supplies a Docker web/worker pair with a shared data volume for one host. Lenovo and UNC Health are linked as direct career sites, not yet supported feeds; they are excluded from live results and emails until reliable authorized endpoints can be tested.

Streamlit Community Cloud alone does not provision this worker or durable SQLite storage. A Cloud dashboard plus a worker on a separate machine cannot share local SQLite automatically. Production alerts need a shared persistent deployment or a future shared backend.

Delivery reservations exclude previously sent/reserved URLs. An ambiguous Resend failure remains reserved for operator review to avoid duplicates. Real mailbox delivery, deployed scheduling, abuse controls, and recovery need verification before an unrestricted public release.

## Supporting files

| File | Responsibility |
| --- | --- |
| `app.py` | Navigation, search form, filtering, result cards, project overview |
| `presentation.py`, `styles.css`, `.streamlit/config.toml` | Shared appearance and native theme defaults |
| `job_sources.py`, `sources.json` | Employer adapters and configured boards/skill vocabulary |
| `filters.py`, `enhancements.py` | Location and experience rules, résumé extraction, age/pay/type filters, link checks |
| `tracker.py` | Session tracker, JSON backup and restore |
| `subscriptions.py` | Verification, preview/confirm, per-recipient schedules, shared delivery history |
| `saved_searches.py` | Durable bookmark-based saved filters and new-match history |
| `career.py`, `database.py`, `manage.py`, `settings.py` | Shared retrieval, optional pilot functions, storage, scheduling, environment |
| `sample_jobs.json` | Clearly fictional classroom/test postings; application links disabled |
| `docs/` | Pipeline, architecture, UI sketch and editable sources |
| `tests/`, `PROJECT_STATUS.md`, `DEMO.md` | Regression checks, development report and demonstration guide |

## Validation

Run from the project folder after installing requirements:

```bash
python -m unittest discover -s tests -v
```

The accompanying development report records the checks actually completed. Sample tests exercise interface behavior without depending on current vacancies. A sample-data demonstration does not prove a live employer integration or email delivery; show a live search separately when connectivity allows.

## Expanded employer sources and interval alerts

- Employer chooser adds Apple, SpaceX, Discord, Anduril Industries and Affirm. Apple reads only public jobs.apple.com pages; the adapter requires structured job details and reports failure if the site changes or blocks requests. Other new companies use their company-operated Greenhouse boards. No LinkedIn or Indeed source is used. Actual endpoint execution was not verified in this environment.
- Choose Interval under Frequency for checks every 1, 2, 3, 4, 5, 10, 15, 30, 60, 120 or 360 minutes. Daily and Weekdays allow minute-level local time selection. Interval starts when saved, skips missed slots and sends only unseen matches, up to three per email. The worker polls every 30 seconds; network latency and provider rate limits may delay checks. Keep the worker running; use longer intervals for routine monitoring.
