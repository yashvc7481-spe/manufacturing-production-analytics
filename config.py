import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# MySQL Database Configuration
MYSQL_HOST = os.getenv("DB_HOST", os.getenv("MYSQL_HOST", "localhost"))
MYSQL_USER = os.getenv("DB_USER", os.getenv("MYSQL_USER", "root"))
MYSQL_PASSWORD = os.getenv("DB_PASSWORD", os.getenv("MYSQL_PASSWORD", "YOUR_MYSQL_PASSWORD"))
MYSQL_DATABASE = os.getenv("DB_NAME", os.getenv("MYSQL_DATABASE", "YOUR_DATABASE_NAME"))
MYSQL_PORT = int(os.getenv("DB_PORT", os.getenv("MYSQL_PORT", 3306)))

# Flask Server Settings
SECRET_KEY = os.getenv("SECRET_KEY", "manufacturing-analytics-secret-key-2026")
DEBUG = os.getenv("FLASK_DEBUG", "True").lower() in ("true", "1", "t")
PORT = int(os.getenv("PORT", 5000))
HOST = os.getenv("HOST", "127.0.0.1")
