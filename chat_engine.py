# ══════════════════════════════════════════════════════════════
# Chat Engine — Main Orchestrator
# ══════════════════════════════════════════════════════════════
# This is the brain of the assistant. It ties everything together:
# User query → AI generates SQL → Validate → Execute → Format → Return

import re
import time
import logging

import database
import query_generator
import query_validator

logger = logging.getLogger(__name__)


class ChatEngine:
    """Main orchestrator: ties SQL generation, validation, execution and formatting together."""

    def __init__(self):
        self.conversation_history = []  # [{role, content}, ...]
        self.message_count = 0

    def ask(self, query, model_override=None):
        """
        Main entry point. Takes a natural language query, returns response dict.

        Returns:
            {
                'success': True/False,
                'response': 'formatted text',
                'tables': [{'label', 'columns', 'rows', 'row_count'}, ...],
                'response_time': float,
                'error': '',
            }
        """
        start_time = time.time()

        if not query or not query.strip():
            return self._text_response("Please enter a question.", start_time)

        query = query.strip()

        # ── Step 1: Reject greetings ──────────────────────────
        greeting_pattern = r'^(hi|hello|hey|good morning|good evening|good afternoon|thanks|thank you|bye|goodbye|ok|okay|yes|no|hmm)\s*[!.?]*$'
        if re.match(greeting_pattern, query.lower().strip()):
            self._save_message("user", query)
            msg = (
                "Hello! I can help you with college data.\n\n"
                "Try asking:\n"
                "- \"How many students are there?\"\n"
                "- \"Show me CSE students\"\n"
                "- \"Top 5 students by CGPA\"\n"
                "- \"Students with attendance below 75%\"\n"
                "- \"Marks of Rahul\"\n"
                "- \"Fee defaulters\"\n"
                "- \"Department wise student count\""
            )
            return self._text_response(msg, start_time, save_user=False)

        # ── Step 2: Save user message ─────────────────────────
        self._save_message("user", query)

        # ── Step 3: Send to AI for SQL generation ─────────────
        ai_response = query_generator.generate_sql(
            user_query=query,
            conversation_history=self.conversation_history,
            model_override=model_override,
        )

        if not ai_response:
            return self._text_response(
                "I couldn't process your question. Please try rephrasing it.",
                start_time,
            )

        # Handle errors from AI
        if ai_response.get("type") == "error":
            return self._text_response(
                ai_response.get("message", "An error occurred."), start_time
            )

        # Handle text-only responses
        if ai_response.get("type") == "text":
            msg = ai_response.get("message", "I can only help with college data.")
            return self._text_response(msg, start_time)

        # ── Step 4: Validate AI-generated queries ─────────────
        validated = query_validator.validate_queries(ai_response)

        if not validated["valid"] or not validated["queries"]:
            error_msg = "; ".join(validated.get("errors", []))
            logger.warning("Query validation failed: %s", error_msg)
            return self._text_response(
                "I couldn't build a valid query. Please try rephrasing.",
                start_time,
            )

        # ── Step 5: Execute validated queries ─────────────────
        table_results = []
        for q in validated["queries"]:
            result = database.execute_query(q["sql"])
            result["label"] = q["label"]
            result["sql"] = q["sql"]
            table_results.append(result)

        # ── Step 6: Format response ───────────────────────────
        # Decide: local summary vs AI format
        needs_ai = self._needs_ai_format(query, table_results)

        if needs_ai:
            formatted = query_generator.format_response(
                query, table_results, model_override=model_override
            )
        else:
            formatted = self._build_local_summary(query, table_results)

        # ── Step 7: Determine if tables should be shown ───────
        show_tables = self._should_show_table(query)
        display_tables = table_results if show_tables else []

        # Filter out error tables and count-only tables from display
        if display_tables:
            display_tables = [
                t for t in display_tables
                if t.get("success") and t.get("row_count", 0) > 0
            ]

        elapsed = time.time() - start_time
        response_text = formatted or self._build_fallback_text(table_results)

        # Save assistant message
        self._save_message("assistant", response_text)

        return {
            "success": True,
            "response": response_text,
            "tables": display_tables,
            "response_time": round(elapsed, 2),
            "error": "",
        }

    # ═══════════════════════════════════════════════════════════
    # Helper methods
    # ═══════════════════════════════════════════════════════════

    def _save_message(self, role, content):
        """Save message to conversation history."""
        self.conversation_history.append({"role": role, "content": content})
        self.message_count += 1
        # Keep history manageable
        if len(self.conversation_history) > 20:
            self.conversation_history = self.conversation_history[-20:]

    def _text_response(self, message, start_time, save_user=True):
        """Build a text-only response."""
        elapsed = time.time() - start_time
        self._save_message("assistant", message)
        return {
            "success": True,
            "response": message,
            "tables": [],
            "response_time": round(elapsed, 2),
            "error": "",
        }

    def _needs_ai_format(self, query, results):
        """Decide if AI formatting is needed."""
        q = query.lower()

        # Simple single counts → local
        total_rows = sum(r.get("row_count", 0) for r in results)
        if total_rows == 1 and len(results) == 1:
            cols = results[0].get("columns", [])
            if any("count" in c.lower() for c in cols):
                return False

        # Multiple queries (comparison) → AI
        if len(results) >= 2:
            return True

        # Business insight keywords → AI
        if any(w in q for w in ["compare", "vs", "difference", "percentage",
                                 "summary", "overview", "analysis"]):
            return True

        # Large data → AI for highlights
        if total_rows > 5:
            return True

        # Single record → local
        if total_rows <= 1:
            return False

        # Small data (2-5 rows) → AI
        return True

    def _should_show_table(self, query):
        """Decide if data table should be displayed."""
        q = query.lower()

        # Summary keywords → no table
        summary_kw = [
            "how many", "total", "count", "average", "avg",
            "percentage", "percent", "highest", "lowest", "topper",
            "most", "least", "best", "worst", "compare", "vs",
            "who is", "what is", "which is",
        ]
        if any(kw in q for kw in summary_kw):
            return False

        # Show/list verbs → table
        show_verbs = ["show ", "list ", "display ", "give me ", "show me "]
        if any(q.startswith(v) for v in show_verbs):
            return True

        # "all" → table
        if "all " in q:
            return True

        # Marks/attendance of specific person → table
        if any(w in q for w in ["marks of", "attendance of", "fees of",
                                 "results of", "grades of"]):
            return True

        return False

    def _build_local_summary(self, query, results):
        """Build a summary without calling AI."""
        parts = []
        q = query.lower()

        for res in results:
            if not res.get("success"):
                parts.append(f"Error: {res.get('error', 'Unknown error')}")
                continue

            label = res.get("label", "Result")
            rows = res.get("rows", [])
            columns = res.get("columns", [])
            count = res.get("row_count", 0)

            if count == 0:
                parts.append("No data found matching your query.")
                continue

            # Single aggregate result (count, avg, etc.)
            if count == 1 and columns:
                pairs = []
                for col, val in zip(columns, rows[0]):
                    if val is not None:
                        pairs.append(f"**{col.replace('_', ' ').title()}**: {val}")
                parts.append(f"{label}: {', '.join(pairs)}")
                continue

            # Multiple rows
            parts.append(f"Found **{count}** records for: {label}")

        return "\n\n".join(parts) if parts else "No data found."

    def _build_fallback_text(self, results):
        """Fallback text when AI format fails."""
        parts = []
        for res in results:
            label = res.get("label", "Result")
            count = res.get("row_count", 0)
            if count == 0:
                parts.append(f"{label}: No records found")
            else:
                parts.append(f"{label}: {count} records found")
        return "\n".join(parts) if parts else "No data found."

    def clear_history(self):
        """Clear conversation history for new chat."""
        self.conversation_history = []
        self.message_count = 0
