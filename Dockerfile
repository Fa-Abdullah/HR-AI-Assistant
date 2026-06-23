FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# مكتبات نظام مطلوبة
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# نسخ المتطلبات أولاً (لتحسين caching)
COPY requirements.txt .

# تثبيت الباكدجات
RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# نسخ المشروع
COPY . .

# إنشاء المجلدات
RUN mkdir -p media static

EXPOSE 8000

# استخدام Gunicorn بدلاً من runserver للإنتاج
CMD ["sh", "-c", "python manage.py migrate && python manage.py runserver 0.0.0.0:8000"]