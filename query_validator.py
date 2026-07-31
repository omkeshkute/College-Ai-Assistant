# ══════════════════════════════════════════════════════════════
# Query Validator — Security layer for AI-generated SQL
# ══════════════════════════════════════════════════════════════
# NEVER trust AI output directly. Validate everything.

import re
import logging

logger = logging.getLogger(__name__)

# Only SELECT is allowed — no write operations
BLOCKED_KEYWORDS = {
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE",
    "TRUNCATE", "REPLACE", "GRANT", "REVOKE", "EXEC", "EXECUTE",
    "ATTACH", "DETACH", "PRAGMA", "VACUUM", "REINDEX",
}

# Tables that exist in our database
ALLOWED_TABLES = {
    "students", "departments", "subjects", "marks",
    "attendance", "fees", "library",
}

# Max rows to prevent memory issues
MAX_LIMIT = 50


def validate_query(sql):
    """
    Validate an AI-generated SQL query.
    Returns (is_valid, sanitized_sql_or_error_message).
    """
    if not sql or not isinstance(sql, str):
        return False, "Empty or invalid query"

    sql = sql.strip()

    # ── Check 1: Must start with SELECT ──────────────────────
    if not sql.upper().startswith("SELECT"):
        return False, "Only SELECT queries are allowed"

    # ── Check 2: No blocked keywords ─────────────────────────
    sql_upper = sql.upper()
    for keyword in BLOCKED_KEYWORDS:
        # Check for keyword as whole word
        pattern = r'\b' + keyword + r'\b'
        if re.search(pattern, sql_upper):
            return False, f"Blocked operation: {keyword}"

    # ── Check 3: No semicolons (prevent multi-statement) ─────
    # Remove semicolons at the end, reject if in the middle
    sql = sql.rstrip(";").strip()
    if ";" in sql:
        return False, "Multiple statements not allowed"

    # ── Check 4: No comments (prevent injection) ─────────────
    if "--" in sql or "/*" in sql:
        return False, "SQL comments not allowed"

    # ── Check 5: Validate table names ────────────────────────
    # Extract table names from FROM and JOIN clauses
    tables_in_query = set()
    # Match FROM table and JOIN table patterns
    for match in re.finditer(r'\b(?:FROM|JOIN)\s+(\w+)', sql, re.IGNORECASE):
        tables_in_query.add(match.group(1).lower())

    for table in tables_in_query:
        if table not in ALLOWED_TABLES:
            return False, f"Table '{table}' is not allowed"

    # ── Check 6: Ensure LIMIT exists and cap it ──────────────
    limit_match = re.search(r'\bLIMIT\s+(\d+)', sql, re.IGNORECASE)
    if limit_match:
        limit_val = int(limit_match.group(1))
        if limit_val > MAX_LIMIT:
            sql = re.sub(
                r'\bLIMIT\s+\d+', f'LIMIT {MAX_LIMIT}', sql, flags=re.IGNORECASE
            )
    else:
        # Add LIMIT if missing (unless it's a COUNT/aggregate-only query)
        if not _is_aggregate_only(sql):
            sql = sql + f" LIMIT {MAX_LIMIT}"

    # ── Check 7: No subqueries in dangerous positions ────────
    # Allow subqueries in WHERE/SELECT but not in FROM (prevents complex attacks)
    # This is a basic check — not foolproof
    if sql_upper.count("SELECT") > 3:
        return False, "Too many subqueries"

    return True, sql


def validate_queries(ai_response):
    """
    Validate the full AI response containing queries.
    Returns {valid, response_type, text_message, queries, errors}.
    """
    if not isinstance(ai_response, dict):
        return _invalid("AI response is not valid JSON")

    response_type = ai_response.get("type", "text")

    if response_type == "text":
        return {
            "valid": True,
            "response_type": "text",
            "text_message": ai_response.get("message", "No response."),
            "queries": [],
            "errors": [],
        }

    queries = ai_response.get("queries", [])
    if not isinstance(queries, list) or not queries:
        return _invalid("No queries in response")

    valid_queries = []
    errors = []

    for i, query in enumerate(queries):
        if not isinstance(query, dict):
            errors.append(f"Query {i}: not a valid object")
            continue

        sql = query.get("sql", "")
        label = query.get("label", f"Query {i + 1}")

        is_valid, result = validate_query(sql)
        if is_valid:
            valid_queries.append({
                "sql": result,  # sanitized SQL
                "label": label,
            })
        else:
            errors.append(f"Query {i} ({label}): {result}")
            logger.warning("Rejected query: %s — Reason: %s", sql[:100], result)

    if not valid_queries and errors:
        return {
            "valid": False,
            "response_type": "data",
            "text_message": None,
            "queries": [],
            "errors": errors,
        }

    return {
        "valid": True,
        "response_type": "data",
        "text_message": None,
        "queries": valid_queries,
        "errors": errors,
    }


def _is_aggregate_only(sql):
    """Check if query returns only aggregate results (no row data)."""
    sql_upper = sql.upper()
    select_clause = sql_upper.split("FROM")[0] if "FROM" in sql_upper else sql_upper

    aggregates = ["COUNT(", "SUM(", "AVG(", "MIN(", "MAX("]
    has_aggregate = any(agg in select_clause for agg in aggregates)

    # If the SELECT only has aggregates (no table columns), no LIMIT needed
    if has_aggregate and "GROUP BY" not in sql_upper:
        # Remove aggregate functions and check if anything else remains
        cleaned = select_clause.replace("SELECT", "").strip()
        for agg in aggregates:
            cleaned = re.sub(r'\b\w*' + re.escape(agg) + r'[^)]*\)\s*(?:AS\s+\w+)?', '', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'[,\s]+', '', cleaned)
        if not cleaned:
            return True
    return False


def _invalid(error_msg):
    return {
        "valid": False,
        "response_type": "text",
        "text_message": None,
        "queries": [],
        "errors": [error_msg],
    }
