FROM node:20-alpine AS tailwind-build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY tailwind.config.js ./
COPY templates ./templates
COPY static/js ./static/js
COPY static/css/tailwind.input.css ./static/css/tailwind.input.css
RUN npm run build:css


FROM python:3.11-slim

# Prevent Python from creating .pyc files 
# and ensure logs are immediately displayed
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Application directory
WORKDIR /app

# Install dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       libpq-dev \
       gcc \
    && rm -rf /var/lib/apt/lists/*

# Upgrade pip
RUN pip install --no-cache-dir --upgrade pip

# Install Python dependencies
# This allows Docker to cache this year
# When application code changes but requirements do not
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY . .
COPY --from=tailwind-build /app/static/css/tailwind.css ./static/css/tailwind.css

# Create directory for collected static files
RUN mkdir -p /app/staticfiles

# Render web service port
EXPOSE 10000

# Production WSGI server
CMD ["sh", "-c", "python manage.py collectstatic --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-10000} --workers 2 --timeout 120"]