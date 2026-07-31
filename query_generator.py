# ══════════════════════════════════════════════════════════════
# Query Generator — AI → SQL query generation via Groq
# ══════════════════════════════════════════════════════════════

import json
import re
import logging
import requests
from datetime import date

import config
import database

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a SQLite query generator for a College Management System. Given the database schema and a user question, output ONLY valid JSON.

RULES:
1. Output JSON only. No explanation, no markdown, no text outside the JSON.
2. Use standard SQLite SQL syntax.
3. ONLY use SELECT queries. NEVER generate INSERT, UPDATE, DELETE, DROP, ALTER, or any write operation.
4. Use JOINs when the question spans multiple tables (e.g., student marks need students JOIN marks JOIN subjects).
5. Always use table aliases for readability (s for students, d for departments, m for marks, etc.).
6. For "how many" / "count" questions, use COUNT(*).
7. For "average" / "mean" questions, use AVG() and ROUND().
8. For "total" / "sum" questions, use SUM().
9. For name searches, use LIKE with % wildcards (case-insensitive in SQLite by default for ASCII).
10. Always include student name or relevant identifier in results.
11. LIMIT results to 50 max. Default LIMIT 20 for lists.
12. For "top N" → LIMIT N with ORDER BY DESC. For "bottom N" → LIMIT N with ORDER BY ASC.
13. Today's date: {today}.
14. Grades: O (>=90), A+ (>=80), A (>=70), B+ (>=60), B (>=50), C (>=40), F (<40).
15. Attendance percentage = (classes_attended / total_classes) * 100.
16. CGPA range: 0.0 to 10.0.
17. Department names: "Computer Science & Engineering", "Electronics & Communication", "Mechanical Engineering", "Civil Engineering", "Information Technology", "Electrical Engineering".
18. For department filters use LIKE: WHERE d.name LIKE '%Computer%' or WHERE d.name LIKE '%CSE%'.
19. Fee status values: 'Paid', 'Pending', 'Partial', 'Overdue'.
20. Student status values: 'Active', 'Inactive', 'Graduated', 'Dropped'.
21. For questions that cannot be answered from the database, respond with type "text".
22. Always alias computed columns (e.g., COUNT(*) AS total_students, AVG(total_marks) AS avg_marks).
23. When joining marks or attendance with students, also join subjects for subject names.
24. For "who failed" → grade = 'F' or total_marks < 40.
25. For "topper" → ORDER BY total_marks DESC LIMIT 1 or ORDER BY cgpa DESC LIMIT 1.
26. For attendance below threshold → percentage < threshold value (default 75%).
27. For semester-specific queries, filter by students.semester or marks.semester.
28. If user asks about a specific student by name, use WHERE s.name LIKE '%name%'.

RESPONSE FORMAT:
For data queries:
{{"type":"data","queries":[{{"sql":"SELECT ...","label":"Description of what this query returns"}}]}}

For text responses (greetings, non-data questions):
{{"type":"text","message":"your message here"}}

SCHEMA:
{schema}

EXAMPLES:
Q: "How many students are there?"
A: {{"type":"data","queries":[{{"sql":"SELECT COUNT(*) AS total_students FROM students WHERE status = 'Active'","label":"Total Active Students"}}]}}

Q: "Show all CSE students"
A: {{"type":"data","queries":[{{"sql":"SELECT s.name, s.roll_number, s.email, s.semester, s.cgpa FROM students s JOIN departments d ON s.department_id = d.id WHERE d.name LIKE '%Computer Science%' AND s.status = 'Active' ORDER BY s.name LIMIT 50","label":"Computer Science Students"}}]}}

Q: "Who is the topper?"
A: {{"type":"data","queries":[{{"sql":"SELECT s.name, s.roll_number, s.cgpa, d.name AS department FROM students s JOIN departments d ON s.department_id = d.id WHERE s.status = 'Active' ORDER BY s.cgpa DESC LIMIT 1","label":"College Topper"}}]}}

Q: "Average marks in Data Structures"
A: {{"type":"data","queries":[{{"sql":"SELECT sub.name AS subject, ROUND(AVG(m.total_marks), 2) AS avg_marks, COUNT(*) AS students_appeared FROM marks m JOIN subjects sub ON m.subject_id = sub.id WHERE sub.name LIKE '%Data Structures%' AND m.exam_type = 'Regular'","label":"Average Marks in Data Structures"}}]}}

Q: "Students with attendance below 75%"
A: {{"type":"data","queries":[{{"sql":"SELECT s.name, s.roll_number, sub.name AS subject, a.percentage, a.month FROM attendance a JOIN students s ON a.student_id = s.id JOIN subjects sub ON a.subject_id = sub.id WHERE a.percentage < 75 ORDER BY a.percentage ASC LIMIT 30","label":"Students with Low Attendance (<75%)"}}]}}

Q: "Students who failed in any subject"
A: {{"type":"data","queries":[{{"sql":"SELECT s.name, s.roll_number, sub.name AS subject, m.total_marks, m.grade FROM marks m JOIN students s ON m.student_id = s.id JOIN subjects sub ON m.subject_id = sub.id WHERE m.grade = 'F' ORDER BY s.name LIMIT 30","label":"Students with Failed Grades"}}]}}

Q: "Fee defaulters"
A: {{"type":"data","queries":[{{"sql":"SELECT s.name, s.roll_number, f.semester, f.total_fee, f.paid_amount, f.pending_amount, f.status FROM fees f JOIN students s ON f.student_id = s.id WHERE f.status IN ('Pending', 'Overdue', 'Partial') ORDER BY f.pending_amount DESC LIMIT 30","label":"Fee Defaulters"}}]}}

Q: "Department wise student count"
A: {{"type":"data","queries":[{{"sql":"SELECT d.name AS department, COUNT(*) AS student_count FROM students s JOIN departments d ON s.department_id = d.id WHERE s.status = 'Active' GROUP BY d.name ORDER BY student_count DESC","label":"Students per Department"}}]}}

Q: "Top 5 students in semester 3"
A: {{"type":"data","queries":[{{"sql":"SELECT s.name, s.roll_number, s.cgpa, d.name AS department FROM students s JOIN departments d ON s.department_id = d.id WHERE s.semester = 3 AND s.status = 'Active' ORDER BY s.cgpa DESC LIMIT 5","label":"Top 5 Students in Semester 3"}}]}}

Q: "Library books overdue"
A: {{"type":"data","queries":[{{"sql":"SELECT s.name, l.book_name, l.issue_date, l.due_date, l.fine FROM library l JOIN students s ON l.student_id = s.id WHERE l.status IN ('Overdue', 'Issued') AND l.due_date < '{today}' ORDER BY l.due_date ASC LIMIT 30","label":"Overdue Library Books"}}]}}

Q: "Compare CSE vs IT student count"
A: {{"type":"data","queries":[{{"sql":"SELECT d.name AS department, COUNT(*) AS student_count FROM students s JOIN departments d ON s.department_id = d.id WHERE d.name LIKE '%Computer Science%' AND s.status = 'Active' GROUP BY d.name","label":"CSE Students"}},{{"sql":"SELECT d.name AS department, COUNT(*) AS student_count FROM students s JOIN departments d ON s.department_id = d.id WHERE d.name LIKE '%Information Technology%' AND s.status = 'Active' GROUP BY d.name","label":"IT Students"}}]}}

Q: "Marks of Rahul"
A: {{"type":"data","queries":[{{"sql":"SELECT s.name, sub.name AS subject, m.internal_marks, m.external_marks, m.total_marks, m.grade FROM marks m JOIN students s ON m.student_id = s.id JOIN subjects sub ON m.subject_id = sub.id WHERE s.name LIKE '%Rahul%' ORDER BY sub.name","label":"Marks of Rahul"}}]}}

Q: "Hello"
A: {{"type":"text","message":"Hello! I can help you with college data. Ask about students, marks, attendance, fees, departments, subjects, or library books."}}

Q: "What is the weather?"
A: {{"type":"text","message":"I can only access college data. I can help with: Students, Marks, Attendance, Fees, Departments, Subjects, and Library records."}}

Q: "Students from Mumbai"
A: {{"type":"data","queries":[{{"sql":"SELECT s.name, s.roll_number, s.city, s.phone, d.name AS department FROM students s JOIN departments d ON s.department_id = d.id WHERE s.city LIKE '%Mumbai%' AND s.status = 'Active' ORDER BY s.name LIMIT 30","label":"Students from Mumbai"}}]}}

Q: "Subject wise pass/fail count"
A: {{"type":"data","queries":[{{"sql":"SELECT sub.name AS subject, COUNT(CASE WHEN m.grade != 'F' THEN 1 END) AS passed, COUNT(CASE WHEN m.grade = 'F' THEN 1 END) AS failed, COUNT(*) AS total FROM marks m JOIN subjects sub ON m.subject_id = sub.id WHERE m.exam_type = 'Regular' GROUP BY sub.name ORDER BY failed DESC","label":"Subject-wise Pass/Fail"}}]}}

Q: "Phone number of Aditya"
A: {{"type":"data","queries":[{{"sql":"SELECT s.name, s.phone, s.email FROM students s WHERE s.name LIKE '%Aditya%' LIMIT 5","label":"Contact Info of Aditya"}}]}}

Q: "Students with CGPA above 9"
A: {{"type":"data","queries":[{{"sql":"SELECT s.name, s.roll_number, s.cgpa, d.name AS department FROM students s JOIN departments d ON s.department_id = d.id WHERE s.cgpa >= 9.0 AND s.status = 'Active' ORDER BY s.cgpa DESC","label":"Students with CGPA >= 9.0"}}]}}

Q: "Semester wise fee collection"
A: {{"type":"data","queries":[{{"sql":"SELECT f.semester, SUM(f.total_fee) AS total_fees, SUM(f.paid_amount) AS collected, SUM(f.pending_amount) AS pending FROM fees f GROUP BY f.semester ORDER BY f.semester","label":"Semester-wise Fee Collection"}}]}}
"""

FORMATTER_PROMPT = """You are a data formatter for a college management assistant. Format the raw query results into a clean, human-readable response.

RULES:
1. Answer the question directly in the first line with specific numbers.
2. Use bold (**text**) for key numbers and names.
3. Keep it concise — no filler, no repeating the question.
4. For lists of students, number them.
5. For counts, state the number clearly.
6. For averages/totals, show the value with units.
7. If no data found, say so and suggest checking spelling.
8. For large lists (>10), summarize and show key highlights.
9. Do NOT include SQL or technical details.
10. If a field is empty, mention it's not available."""


def generate_sql(user_query, conversation_history=None, model_override=None):
    """Send user query to Groq, get SQL queries back."""
    cfg = config.load_config()
    api_key = cfg.get("groq_api_key") or config.get_api_key()

    if not api_key:
        return {"type": "error", "message": "Groq API key not configured. Click Settings to add it."}

    schema = database.get_schema_info()
    schema_text = json.dumps(schema, indent=2)

    today = date.today().isoformat()
    system = SYSTEM_PROMPT.format(schema=schema_text, today=today)

    messages = [{"role": "system", "content": system}]

    # Add conversation history (last 4 messages)
    if conversation_history:
        for msg in conversation_history[-4:]:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "assistant" and len(content) > 150:
                content = content[:150] + "..."
            messages.append({"role": role, "content": content})

    selected_model = model_override or cfg.get("groq_model", "llama-3.3-70b-versatile")
    use_json_mode = selected_model not in config.NO_JSON_MODE_MODELS

    if use_json_mode:
        messages.append({"role": "user", "content": f'Q: "{user_query}"\nA:'})
    else:
        messages.append({"role": "user", "content": f'Q: "{user_query}"\nRespond with ONLY a JSON object. Start with {{ and end with }}.\nA:'})

    response_text = _call_groq(
        api_key, cfg, messages,
        temperature=0.05, max_tokens=512,
        json_mode=use_json_mode, model=selected_model,
    )

    if not response_text:
        return None
    if response_text.startswith("__ERROR__:"):
        return {"type": "error", "message": response_text[10:]}

    parsed = _parse_json(response_text)
    if parsed:
        logger.info("AI query parsed: type=%s, queries=%d",
                     parsed.get("type"), len(parsed.get("queries", [])))
    return parsed


def format_response(user_query, results, model_override=None):
    """Use AI to format raw results into human-friendly text."""
    cfg = config.load_config()
    api_key = cfg.get("groq_api_key") or config.get_api_key()
    if not api_key:
        return ""

    data_parts = []
    for res in results:
        label = res.get("label", "")
        rows = res.get("rows", [])
        columns = res.get("columns", [])
        count = len(rows)

        if count == 0:
            data_parts.append(f"[EMPTY] {label}: No records found")
        else:
            data_parts.append(f"[DATA] {label}: {count} records")
            for row in rows[:20]:
                pairs = [f"{c}: {v}" for c, v in zip(columns, row) if v is not None and str(v).strip()]
                if pairs:
                    data_parts.append(f"  - {' | '.join(pairs)}")

    data_context = "\n".join(data_parts)
    prompt = f'User asked: "{user_query}"\n\nData:\n{data_context}\n\nFormat a clean response.'

    messages = [
        {"role": "system", "content": FORMATTER_PROMPT},
        {"role": "user", "content": prompt},
    ]

    total_rows = sum(len(r.get("rows", [])) for r in results)
    max_tok = 1024 if total_rows > 10 else 300 if total_rows > 3 else 150

    model = "llama-3.1-8b-instant"
    result = _call_groq(api_key, cfg, messages, temperature=0.3,
                        max_tokens=max_tok, json_mode=False, model=model)
    return result.strip() if result and not result.startswith("__ERROR__") else ""


def _call_groq(api_key, cfg, messages, temperature=0.0, max_tokens=256,
               json_mode=False, model=None):
    """Call Groq Cloud API."""
    model = model or cfg.get("groq_model", "llama-3.3-70b-versatile")

    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode and model not in config.NO_JSON_MODE_MODELS:
        payload["response_format"] = {"type": "json_object"}

    try:
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            json=payload,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=cfg.get("timeout", 60),
        )
        if resp.status_code == 429:
            return "__ERROR__:Rate limit reached. Please wait a moment and try again."
        resp.raise_for_status()
        data = resp.json()
        text = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
        return text
    except requests.ConnectionError:
        return "__ERROR__:Cannot connect to Groq API. Check your internet connection."
    except requests.HTTPError as e:
        detail = ""
        try:
            detail = e.response.json().get("error", {}).get("message", "")
        except Exception:
            pass
        return f"__ERROR__:API error: {detail or str(e)}"
    except Exception as e:
        logger.exception("Groq error: %s", e)
        return f"__ERROR__:{str(e)}"


def _parse_json(text):
    """Parse JSON from AI response."""
    text = text.strip()
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()

    # Strategy 1: Direct parse
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        pass

    # Strategy 2: Strip markdown fences
    cleaned = re.sub(r"^```(?:json)?\s*", "", text)
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        return json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        pass

    # Strategy 3: Find JSON object
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except (json.JSONDecodeError, ValueError):
            pass

    logger.warning("Failed to parse AI JSON: %s", text[:300])
    return None
