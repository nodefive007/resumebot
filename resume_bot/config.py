import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
YANDEX_API_KEY = os.getenv("YANDEX_API_KEY") # Или FOLDER_ID + IAM_TOKEN, если используете IAM
YANDEX_FOLDER_ID = os.getenv("YANDEX_FOLDER_ID")

DB_PATH = "bot.db"
MAX_PDF_SIZE_MB = 5
FREE_ANALYSES_PER_DAY = 2
