FROM python:3.12-slim

# Prevent Python from writing .pyc files and buffer stdout/stderr logs
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first to leverage Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code and JSON data files
COPY . .

EXPOSE 8000

# Bind to 0.0.0.0 so the container accepts connections from your host machine
CMD ["sh", "-c", "alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port 8000"]