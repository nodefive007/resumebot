FROM python:3.10-slim

WORKDIR /app

# Install system dependencies for some python packages if needed
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY resume_bot/ ./resume_bot/

# Set environment variables (should be provided by Cloud.ru in runtime)
ENV PYTHONPATH=/app/resume_bot

# Command to run the bot
CMD ["python", "resume_bot/main.py"]
