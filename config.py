"""
DataMind Application Configuration Module.
Provides centralized path management, database configuration, security parameters,
and UI theme defaults.
"""

from pathlib import Path
import os
from dotenv import load_dotenv

# Base project directory
BASE_DIR = Path(__file__).resolve().parent

# Load optional .env file
load_dotenv(BASE_DIR / ".env")

# Application Identity
APP_NAME = "DataMind"
APP_TITLE = "DataMind — Capability-Preserving AI Data Science Co-Pilot"
APP_VERSION = "2.0.0"
APP_TEAM = ["Muhammad Hamad Asghar", "Muhammad Aftab Asghar"]

# Storage paths: Store database, uploads, and logs in OS user data dir (%APPDATA%/DataMind)
try:
    import platformdirs
    USER_DATA_DIR = Path(platformdirs.user_data_dir(APP_NAME, appauthor=False))
    USER_LOG_DIR = Path(platformdirs.user_log_dir(APP_NAME, appauthor=False))
    USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
    USER_LOG_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    USER_DATA_DIR = BASE_DIR / "data"
    USER_LOG_DIR = BASE_DIR / "logs"

# Subdirectories
DATA_DIR = USER_DATA_DIR
UPLOADS_DIR = USER_DATA_DIR / "uploads"
EXPORTS_DIR = USER_DATA_DIR / "exports"
LOGS_DIR = USER_LOG_DIR
ASSETS_DIR = BASE_DIR / "assets"
STYLES_DIR = BASE_DIR / "ui" / "styles"
THEMES_DIR = STYLES_DIR
DOCS_DIR = BASE_DIR / "docs"

# Ensure user directories exist
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Database path: Prioritize populated project database, fallback to user data dir
DEFAULT_DB_FILE = USER_DATA_DIR / "datamind.db"
LEGACY_LOCAL_DB = BASE_DIR / "data" / "datamind.db"
if os.getenv("DATABASE_PATH"):
    DATABASE_PATH = Path(os.getenv("DATABASE_PATH"))
elif LEGACY_LOCAL_DB.exists():
    DATABASE_PATH = LEGACY_LOCAL_DB
elif DEFAULT_DB_FILE.exists():
    DATABASE_PATH = DEFAULT_DB_FILE
else:
    DATABASE_PATH = DEFAULT_DB_FILE

DB_PATH = DATABASE_PATH


# Google OAuth Configuration
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8501").strip()

# Default User Preferences
DEFAULT_THEME = os.getenv("DEFAULT_THEME", "light").lower()
DEFAULT_AUTONOMY_LEVEL = int(os.getenv("DEFAULT_AUTONOMY_LEVEL", "0"))
DEFAULT_LANGUAGE = os.getenv("DEFAULT_LANGUAGE", "English")

# Experimental Design (Between-Subject Randomized Controlled Trial)
# FADING_ENABLED: If True (Treatment Group), adaptive scaffolding & fading dial is active.
# If False (Control Group), autonomy level remains fixed at CONTROL_FIXED_LEVEL (ChatGPT baseline).
FADING_ENABLED = os.getenv("FADING_ENABLED", "true").lower() in ("true", "1", "yes")
CONTROL_FIXED_LEVEL = int(os.getenv("CONTROL_FIXED_LEVEL", "1"))
GROUP_TREATMENT = "treatment"
GROUP_CONTROL = "control"

# Autonomy Dial Definitions (5 Levels: 0 to 4)
# Theoretical Foundation: Wood, Bruner & Ross (1976) Scaffolding Theory
# (Contingency, Fading, Transfer of Responsibility)
AUTONOMY_LEVELS = {
    0: {
        "level": 0,
        "name": "Level 0: Do it for me",
        "short_name": "Do it for me",
        "assistance": "Maximum AI Assistance",
        "description": "AI performs the complete task, executes calculations, generates summaries, and provides full interpretation.",
        "ai_role": "Performs task entirely, calculates stats, writes code, shows complete solution.",
        "student_role": "Observe and learn initial steps.",
        "badge_color": "#EF4444"  # Red/Rose
    },
    1: {
        "level": 1,
        "name": "Level 1: Do + Explain",
        "short_name": "Do + explain",
        "assistance": "High AI Assistance",
        "description": "AI performs the task and explains every step, why specific methods were chosen, and underlying concepts.",
        "ai_role": "Completes task with step-by-step reasoning, calculations, and methodology explanations.",
        "student_role": "Understand the workflow and rationale.",
        "badge_color": "#F97316"  # Orange
    },
    2: {
        "level": 2,
        "name": "Level 2: Prompt Me",
        "short_name": "Prompt me",
        "assistance": "Guided Assistance",
        "description": "AI guides with hints, prompts, and probing questions without revealing direct answers.",
        "ai_role": "Asks guiding questions, gives targeted hints, encourages student reasoning.",
        "student_role": "Solve the problem with guided hints.",
        "badge_color": "#F59E0B"  # Amber
    },
    3: {
        "level": 3,
        "name": "Level 3: Check My Work",
        "short_name": "Check my work",
        "assistance": "Low AI Assistance",
        "description": "Student performs the task and submits code or analysis; AI evaluates, spots errors, and provides constructive feedback.",
        "ai_role": "Evaluates submitted solution, points out errors or omissions, invites student correction.",
        "student_role": "Attempt independently and self-correct based on critique.",
        "badge_color": "#3B82F6"  # Blue
    },
    4: {
        "level": 4,
        "name": "Level 4: Hands-off",
        "short_name": "Hands-off",
        "assistance": "Learner Independence",
        "description": "Student operates independently. AI acts purely as an assessment evaluator and provides minimal intervention.",
        "ai_role": "Minimal intervention; encourages independent synthesis; evaluative post-task review only.",
        "student_role": "Complete data analysis fully independently.",
        "badge_color": "#10B981"  # Emerald Green
    }
}

# Core Data Analysis Skills for Learner Model Scaffolding
CORE_SKILLS = [
    {
        "id": "missing_values",
        "name": "Missing Values Identification & Handling",
        "category": "Data Cleaning",
        "default_level": 1,
        "initial_prob": 0.45
    },
    {
        "id": "duplicate_detection",
        "name": "Duplicate Detection & Deduplication",
        "category": "Data Cleaning",
        "default_level": 2,
        "initial_prob": 0.60
    },
    {
        "id": "descriptive_stats",
        "name": "Descriptive Statistics (Mean, Median, Std)",
        "category": "Statistical Analysis",
        "default_level": 2,
        "initial_prob": 0.55
    },
    {
        "id": "data_visualization",
        "name": "Data Visualization & Chart Selection",
        "category": "Exploratory Analysis",
        "default_level": 1,
        "initial_prob": 0.40
    },
    {
        "id": "correlation_analysis",
        "name": "Correlation & Relationship Interpretation",
        "category": "Advanced Analytics",
        "default_level": 0,
        "initial_prob": 0.30
    }
]

# Scaffolding Research Framework Metadata
SCAFFOLDING_RESEARCH = {
    "framework": "Contingent Scaffolding & Fading",
    "citation": "Wood, D., Bruner, J. S., & Ross, G. (1976). The role of tutoring in problem solving. Journal of Child Psychology and Psychiatry, 17(2), 89-100.",
    "core_mechanisms": [
        "Contingency: Calibrating assistance to the learner's estimated zone of proximal development.",
        "Fading: Decreasing AI scaffolding as student competence and success probability increase.",
        "Transfer of Responsibility: Moving from AI task execution (Level 0) to learner independence (Level 4)."
    ]
}

# Security Configuration for Password Hashing
PBKDF2_ALGORITHM = "sha256"
PBKDF2_ITERATIONS = 600_000
SALT_SIZE_BYTES = 32
KEY_LENGTH_BYTES = 32

# UI Color Palette Constants (Unified Light-First Cobalt & Sky)
COLOR_PRIMARY = "#0284C7"       # Crisp Cobalt-Sky Primary
COLOR_PRIMARY_HOVER = "#0369A1"
COLOR_SECONDARY = "#0EA5E9"     # Bright Sky Secondary
COLOR_BG_LIGHT = "#F8FAFC"      # Clean Cloud Light
COLOR_CARD_LIGHT = "#FFFFFF"
COLOR_BORDER_LIGHT = "#E2E8F0"
COLOR_TEXT_LIGHT = "#0F172A"

COLOR_BG_DARK = "#080D16"       # Deep Obsidian Slate
COLOR_CARD_DARK = "#0F172A"     # Elevated Slate Card
COLOR_BORDER_DARK = "#1E293B"
COLOR_TEXT_DARK = "#F8FAFC"
COLOR_MUTED_DARK = "#94A3B8"

APP_ICON_PATH = ASSETS_DIR / "datamind_icon.png"
APP_ICO_PATH = ASSETS_DIR / "datamind_icon.ico"

# Maximum file upload size in bytes (e.g. 500 MB for large analytical CSV/Excel files)
MAX_UPLOAD_SIZE_BYTES = 500 * 1024 * 1024


def ensure_directories():
    """Ensure all required runtime directories exist."""
    for folder in [DATA_DIR, UPLOADS_DIR, EXPORTS_DIR, ASSETS_DIR, STYLES_DIR]:
        folder.mkdir(parents=True, exist_ok=True)


# Initialize runtime directories on import
ensure_directories()
