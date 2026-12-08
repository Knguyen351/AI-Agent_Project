# CIS 3400 – Advanced Programming
## Project 2: Python Application Development

**Student Name:** Kevin Nguyen  
**Project Title:** Career Launch Agent  
**Course:** CIS 3400 – Advanced Programming  
**Final Presentation:** December 8, 2026

---

## 1. Project Overview

**Application Name:** Career Launch Agent

**Project Option:** Database-Enabled Application (AI-assisted development)

### Problem Statement
Graduating students and early-career IT professionals often spend hours checking multiple employer websites for suitable openings. It can be difficult to compare job requirements with résumé skills, keep track of applications, and notice new positions quickly. Career Launch Agent brings configured employers' postings into one dashboard, filters results by user preferences, and sends optional alerts. The goal is to reduce repetitive searching while keeping applicants in control of their applications.

### Intended Users
Graduating Information Systems and Computer Science students, including students at Catawba College, and people seeking internships or entry-level IT roles. Users can also search for mid-level and senior positions in networking, systems administration, cloud, cybersecurity and technical support.

### Unique Features
Unlike an ordinary job board, the application retrieves postings from configured employer career sites or employer-operated recruiting platforms rather than LinkedIn or Indeed. It combines résumé skill matching, saved searches, application tracking and email alerts. Matching is based on transparent Python rules and shared keywords rather than an opaque machine-learning score. An optional AI coaching function exists in the original pilot but is separate from the public dashboard.

## 2. Application Features

- **Live job search:** Select employers, US locations, IT fields, career levels, posting age, employment type and salary preferences. Job cards link to employer application pages.
- **Résumé comparison:** Upload a PDF, DOCX or TXT résumé or paste text. The app identifies shared skill keywords and skills to verify.
- **Saved searches and application tracker:** Save named search filters using a private bookmark, refresh results, identify new matches, update application status and export tracker records.
- **Email alerts:** Verify an email address, preview and confirm up to three new matches, or save an automatic schedule. Interval options include 1–5, 10, 15, 30, 60, 120 and 360 minutes, plus daily and weekdays with local delivery time. The worker suppresses previously delivered links and skips empty runs.
- **Interface:** Streamlit navigation, light/dark appearance, explicit fictional demo mode, and a project overview.

The current configuration includes 19 employers, including Amazon, Cloudflare, GitLab, Apple, SpaceX, Discord, Anduril Industries and Affirm. Apple’s public HTML adapter requires live verification. The coverage is limited to configured sources.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main language; functions, dictionaries, context managers, exceptions and concurrent tasks |
| Streamlit | Interactive web dashboard, forms, session state and cached searches |
| SQLite / sqlite3 | Persistent saved-search settings, subscription preferences and delivery history |
| JSON / pathlib | Serialize configuration and profile data; manage local files |
| urllib / html.parser / re | HTTPS requests, HTML parsing, keyword and location matching |
| concurrent.futures | Fetch employer feeds concurrently |
| pypdf / python-docx | Extract text from uploaded résumé documents |
| datetime / zoneinfo / tzdata | Timezone-aware alert scheduling |
| Employer career endpoints | Direct job data from configured employers and their recruiting platforms |
| Resend Email API | Verification codes and job alert delivery without a Gmail password |
| unittest / unittest.mock | Offline regression tests and simulated API responses |

## 4. Application Architecture

<img src="docs/architecture.png" alt="Application architecture showing Streamlit, Python processing, employer sources, SQLite and Resend"><br>

![Search pipeline](docs/pipeline.png)

### How the Application Works

1. The user enters preferences in the Streamlit interface in app.py.
2. career.py retrieves jobs from the configured sources through job_sources.py.
3. Python normalizes the records, removes duplicate URLs and applies search rules through filters.py and enhancements.py.
4. Streamlit displays job cards, matching skills and employer links.
5. Saved searches go to SQLite through saved_searches.py and database.py. Application tracker records are held in the session and can be exported.
6. subscriptions.py stores verified email preferences. manage.py runs a separate worker that fetches new matches, checks delivery history and calls the Resend API.
7. The worker records delivery outcomes in SQLite to avoid duplicate emails.

### Database Entity Relationship Diagram (ERD)

![SQLite entity relationship diagram](docs/database_erd.png)

The supplied database.py schema has eight tables. The original student pilot connects students to applications, activity, digests and feedback through student_id foreign keys. Composite primary keys prevent repeated records for the same student and job or date. The foreign keys specify cascade deletion. saved_searches, invites and login_limits have no declared foreign keys. The current dashboard does not require student login. subscriptions.py adds three email tables related logically by email; the dashed lines indicate that these are not enforced foreign keys.

PK = primary key; FK = foreign key. The 1-to-0-or-many notation represents the intended student relationship (student_id is not explicitly declared NOT NULL).

### Advanced Python code example: update and read

The original pilot uses parameterized SQL and JSON serialization:

```python
def save_profile(db, student_id, profile, opt_in):
    db.execute(
        'UPDATE students SET profile=?,email_opt_in=? WHERE id=?',
        (json.dumps(profile), int(opt_in), student_id)
    )

def student(db, student_id):
    row = db.execute(
        'SELECT id,email,profile,email_opt_in FROM students WHERE id=?',
        (student_id,)
    ).fetchone()
    return dict(row, profile=json.loads(row['profile'])) if row else None
```

json.dumps() converts a Python dictionary to JSON text for storage. json.loads() restores the Python object. SQL placeholders bind data separately from the SQL statement. fetchone() returns a single row, or None when no record exists. The connect() context manager handles the transaction and closes the connection.

## 5. Project Structure

```text
career_launch_agent/
├── app.py                  # Streamlit dashboard
├── career.py               # Retrieval, matching and email API
├── job_sources.py          # Employer adapters
├── sources.json            # Employer and skill configuration
├── filters.py              # Location and career-level rules
├── enhancements.py         # Résumé extraction and matching
├── database.py             # SQLite schema and data operations
├── saved_searches.py       # Persistent search bookmarks
├── subscriptions.py        # Email verification and scheduling
├── manage.py               # Worker and administrative commands
├── tracker.py              # Session application tracker
├── presentation.py         # Shared UI elements
├── styles.css              # Dashboard styling
├── settings.py             # Environment configuration
├── sample_jobs.json        # Fictional demo records
├── .env.example            # Configuration template
├── .streamlit/config.toml  # Streamlit settings
├── data/                   # SQLite file created at runtime
├── docs/                   # Diagrams and documentation assets
├── tests/                  # Regression tests
├── requirements.txt
├── Dockerfile
├── compose.yaml
├── DEMO.md
├── PROJECT_STATUS.md
└── README.md
```

## 6. Installation and Running the Application

### Step 1: Obtain the project
Download or clone the repository, then open the folder containing app.py in VS Code. The exact repository link is listed in Section 11 when available.

### Step 2: Install dependencies

```cmd
py -m pip install -r requirements.txt
```

On macOS/Linux use python3 instead of py.

### Step 3: Configure email (optional)
Copy .env.example to .env, then configure these variables:

```env
RESEND_API_KEY=your_resend_key
EMAIL_FROM=onboarding@resend.dev
ALERT_EMAIL=your_registered_resend_email
CAREER_TZ=America/New_York
CAREER_SEND_AT=08:00
```

The test sender can deliver only to the registered Resend account email. Use a verified sending domain for other recipients. Never commit .env, API keys or private database records.

### Step 4: Run the application

```cmd
py -m streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser. SQLite creates the database automatically when needed. Select Demo sample jobs under More filters for an offline walkthrough.

### Step 5: Start automatic alerts
In a second terminal in the same project folder:

```cmd
py manage.py worker
```

Verify the email address, run a live search, choose your desired schedule and save it. Keep the worker running and use the same durable SQLite database for both processes. A Streamlit web deployment alone does not run this background worker.

## 7. Testing and Validation

| Test | Expected Result | Actual Result |
|---|---|---|
| Saved-search persistence | Filters reload and only unseen URLs count as new | Passed offline regression |
| Canonical URL deduplication | Repeated URLs are excluded from emails | Passed offline regression |
| Interval and timezone scheduling | Correct due time and weekday behavior | Passed offline regression |
| Paused subscription | Prevent scheduled sending | Passed offline regression |
| Résumé consent | Store opted-in skill keywords only | Passed offline regression |
| Resend request | Correct credential header and recipient | Passed with mocked API |
| Employer URL extraction | Apple/Greenhouse source rules produce direct links | Passed with mocked records |
| Live email | Verification and alerts arrive | Student reported email working locally; automated interval delivery not independently verified |

The latest patch passed 13 offline backend tests and Python compilation. The full Streamlit browser suite and live Apple feed were not rerun for the latest patch. Run individual backend suites with:

```cmd
py -m unittest discover -s tests -p test_alerts_saved.py -v
py -m unittest discover -s tests -p test_resend.py -v
py -m unittest discover -s tests -p test_intervals_sources.py -v
```

Known limitations: employers can modify or block their feeds; skill matching is a heuristic; the saved-search bookmark should remain private; session tracker data needs an exported backup; the worker must stay running for automatic alerts. Frequent polling can encounter service limits.

## 8. AI-Assisted Development Disclosure

**AI Tools Used:** ChatGPT.

### How AI Was Used
I used ChatGPT extensively to develop this project through iterative prompting (sometimes called vibe coding). AI assisted with design, Python implementation, API adapters, the Streamlit interface, SQLite storage, email configuration, debugging, test generation, and documentation. Substantial portions of the source code and documentation were generated or revised by AI.

### Student Contributions
I selected the project problem and intended audience, defined features and search criteria, directed revisions based on instructor feedback, configured the project locally in VS Code, set up the Resend account configuration, replaced files, ran the application, and tested email functionality. I prepared to explain the database schema and Python read/update functions. AI assistance does not replace my responsibility to review and understand the code.

**Student statement (review and confirm before submission):** I reviewed, tested, and can explain the code and technologies used in my application, including code developed with AI assistance.

## 9. Challenges and Lessons Learned

- **Email authentication:** Gmail SMTP required an app password. I changed the design to Resend API delivery and placed the key in a private environment file.
- **Different employer data formats:** Provider adapters normalize inconsistent titles, locations and descriptions into a common record. Source failures are reported instead of inventing results.
- **Duplicate and scheduled alerts:** Persistent SQLite delivery history, SQL reservations and timezone-aware scheduling help avoid repeatedly emailing the same opening.
- **Local environment:** Windows did not recognize python directly. I learned to use the py launcher and install dependencies from requirements.txt.

The project helped me practice Python functions, conditionals, dictionaries, JSON serialization, SQL reads and updates, context managers, API requests, error handling and separating a user interface from the backend.

## 10. Application Screenshots

Actual screenshots of the latest interface still need to be captured before submission:
1. Main Find jobs page with live employer filters.
2. A working job results page or email alert schedule (hide email addresses and API keys).

Save them in docs/main-screen.png and docs/job-results.png, then embed them here. The following design sketch is an illustration, not a screenshot of the running application.

![Dashboard design sketch](docs/ui_sketch.png)

## 11. Project Links

**GitHub Repository:** Exact URL to be supplied.  
**Deployed Application:** Exact Streamlit Cloud URL to be supplied.  
**Local Streamlit Application:** [http://localhost:8501](http://localhost:8501) (requires the app running locally).  
**Demonstration Video:** Not provided.

## 12. Future Improvements

1. Expand and test employer integrations, especially Lenovo and UNC Health, and improve job relevance.
2. Deploy the worker and durable database to an always-on host so alerts continue when the local computer is off.
3. Improve duplicate detection across different job URLs and verify whether postings remain open.
4. Conduct usability and relevance testing with graduating students.

---

### Documentation Timeline

- **Deliverable 1 – November 16:** Project overview, planned features, technologies and preliminary design.
- **Deliverable 2 – November 23:** Implementation progress and initial testing.
- **Final Deliverable – December 8:** Updated documentation, diagrams and validation; add final screenshots and verified deployment/repository links before submission.
