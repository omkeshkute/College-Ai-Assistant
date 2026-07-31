# College AI Assistant

A desktop application that answers natural-language questions about college data. Ask "which students have attendance below 75%" and it writes the SQL, checks it is safe, runs it, and shows you a table.

Built in Python with a CustomTkinter interface, SQLite for storage, and the Groq API for SQL generation.

---

## Screenshot

<!-- Add a screenshot of the running app here, then delete this comment -->
![College AI Assistant](docs/screenshot.png)

---

## What it does

Type a question in plain English. The assistant turns it into SQL, validates that SQL against a security layer, executes it read-only, and formats the result as a table.

Example questions it handles:

- How many students are there?
- Show me CSE students
- Top 5 students by CGPA
- Students with attendance below 75%
- Marks of Rahul
- Fee defaulters
- Department wise student count

Follow-up questions work too, because conversation history is passed back to the model as context.

---

## How it works

```
User question
     |
     v
SQL generation  (Groq API, low temperature, JSON-structured output)
     |
     v
Validation      (query_validator.py  <- the important part)
     |
     v
Execution       (SQLite, read-only)
     |
     v
Formatting      (tables rendered in the UI)
```

| Module | Responsibility |
|---|---|
| `main.py` | Entry point. Initialises the database and launches the UI. |
| `ui.py` | CustomTkinter desktop interface, chat view, settings, model picker. |
| `chat_engine.py` | Orchestrator. Runs the pipeline above and keeps conversation history. |
| `query_generator.py` | Builds the prompt, calls the Groq API, parses the structured response. |
| `query_validator.py` | Security layer over AI-generated SQL. |
| `database.py` | Schema, seed data, query execution. |
| `config.py` | Loads and saves settings, reads the API key. |

---

## The validation layer

This is the part of the project I care most about.

An LLM writing SQL against your database is a straightforward feature to build and a bad idea to ship unguarded. The model can return a `DROP`, stack a second statement after a semicolon, hide something in a comment, or reach into a table it was never meant to see. Model output is untrusted input, so `query_validator.py` treats it that way.

Every generated query must pass all of the following before it reaches the database:

| Check | Rule |
|---|---|
| Statement type | Must start with `SELECT`. Nothing else runs. |
| Blocked keywords | 16 write and admin operations rejected, including `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `TRUNCATE`, `GRANT`, `EXEC`, `ATTACH`, `PRAGMA`. |
| Multi-statement | Semicolons inside the query are rejected, so a second statement cannot be appended. |
| Comment injection | `--` and `/*` are rejected. |
| Table allowlist | Only the seven known tables are reachable. Anything else fails. |
| Result size | A `LIMIT` is injected if missing and capped at 50 rows. |
| Subquery depth | Excessive nesting is rejected. |

Rejected queries are logged with the reason rather than silently dropped.

---

## Database schema

Seven tables: `students`, `departments`, `subjects`, `marks`, `attendance`, `fees`, `library`.

The database is created and seeded with sample data automatically on first run. No real student data is included in this repository.

---

## Setup

**Requirements:** Python 3.9 or newer.

```bash
git clone https://github.com/omkeshkute/College-Ai-Assistant.git
cd College-Ai-Assistant
pip install -r requirements.txt
python main.py
```

On first launch, click **Settings** and paste a Groq API key. Free keys are available at [console.groq.com](https://console.groq.com).

Alternatively, set it as an environment variable:

```bash
export GROQ_API_KEY=your_key_here    # Windows: set GROQ_API_KEY=your_key_here
```

`config.json` is gitignored, so your key never enters version control.

---

## Models

Selectable from the settings panel:

| Model | Notes |
|---|---|
| `llama-3.3-70b-versatile` | Default. Best accuracy on SQL generation. |
| `meta-llama/llama-4-scout-17b-16e-instruct` | Newer. Does not support JSON response mode, handled separately in `config.py`. |
| `llama-3.1-8b-instant` | Fastest, lower accuracy on complex joins. |

Temperature is set to 0.1. This is a structured-output task, not a creative one, and determinism matters more than variety.

---

## Dependencies

Two, deliberately:

```
requests
customtkinter
```

No ORM, no framework, no vector database. The problem did not need them.

---

## Known limitations

- Ambiguous questions can produce valid SQL that answers a slightly different question than intended.
- The schema is described to the model in the prompt, so very large schemas would need a different approach.
- Aggregate-only queries skip the row limit, which is intentional but worth knowing.
- Single-user desktop application. There is no concurrency handling.

---

## License

MIT
