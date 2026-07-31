# ══════════════════════════════════════════════════════════════
# College AI Assistant — Desktop Application
# ══════════════════════════════════════════════════════════════
# A standalone AI assistant for college student management.
# Uses SQLite for data storage and Groq Cloud API for AI.
#
# How to run:
#   1. pip install requests customtkinter
#   2. python main.py
#   3. Click "Settings" → paste your Groq API key
#   4. Start asking questions!
#
# Get free Groq API key: https://console.groq.com
# ══════════════════════════════════════════════════════════════

import sys
import os
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    handlers=[logging.StreamHandler()],
)
logger = logging.getLogger("college_ai")

# Ensure project directory is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    """Initialize database and launch the UI."""

    # ── Step 1: Initialize database with sample data ──────────
    logger.info("Initializing database...")
    import database
    database.init_database()
    logger.info("Database ready at: %s", database.DB_PATH)

    # Quick sanity check
    result = database.execute_query("SELECT COUNT(*) AS count FROM students")
    if result["success"]:
        count = result["rows"][0][0]
        logger.info("Database has %d students", count)
    else:
        logger.error("Database check failed: %s", result.get("error"))

    # ── Step 2: Launch GUI ────────────────────────────────────
    logger.info("Starting College AI Assistant...")
    from ui import CollegeAIAssistant

    app = CollegeAIAssistant()
    app.mainloop()


if __name__ == "__main__":
    main()
