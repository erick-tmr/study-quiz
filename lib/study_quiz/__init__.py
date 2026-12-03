"""study-quiz: study quizzes generated and graded with Claude Code (standard library only)."""

from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent
PLUGIN_ROOT = PKG_DIR.parents[1]          # <plugin>/lib/study_quiz -> <plugin>
WEB_DIR = PKG_DIR / "web"
TEMPLATE = WEB_DIR / "quiz.html"
GRADE_SCHEMA = WEB_DIR / "grade.schema.json"
DEFAULT_PORT = 8765
DEFAULT_MODEL = "sonnet"
