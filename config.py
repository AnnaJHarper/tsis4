import json
import os

# Database Credentials - CHANGE THESE TO MATCH YOUR POSTGRESQL SETUP
DB_HOST = "localhost"
DB_NAME = "snake_db"
DB_USER = "postgres"
DB_PASS = "password"

# Screen and Grid Config
WIDTH, HEIGHT = 600, 600
CELL = 20

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (200, 200, 200)
DARK_GRAY = (50, 50, 50)
GREEN = (0, 180, 0)
RED = (220, 0, 0)
DARK_RED = (139, 0, 0) # Poison
ORANGE = (255, 140, 0)
PURPLE = (160, 32, 240)
BLUE = (0, 0, 255) # Shield
CYAN = (0, 255, 255) # Speed
YELLOW = (255, 255, 0) # Slow

# Settings file path
SETTINGS_FILE = "settings.json"

DEFAULT_SETTINGS = {
    "snake_color": GREEN,
    "grid": True,
    "sound": False
}

def load_settings():
    if not os.path.exists(SETTINGS_FILE):
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS
    try:
        with open(SETTINGS_FILE, "r") as f:
            return json.load(f)
    except:
        return DEFAULT_SETTINGS

def save_settings(settings_dict):
    with open(SETTINGS_FILE, "w") as f:
        json.dump(settings_dict, f, indent=4)