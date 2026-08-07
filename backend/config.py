"""Configuration and constants for the interview agent."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-2.0-flash"

# Interview constraints
MIN_QUESTIONS = 8
MIN_TOPICS = 4
MAX_QUESTIONS = 15

# Paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
CURRICULUM_PATH = DATA_DIR / "curriculum.json"
CANDIDATES_PATH = DATA_DIR / "candidates.json"
