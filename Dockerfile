FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Libs systeme GDAL/GEOS/PROJ (GeoDjango)
RUN apt-get update && apt-get install -y \
    libgdal-dev \
    libgeos-dev \
    libproj-dev \
    gdal-bin \
    binutils \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Aligne la version Python GDAL sur la version systeme
RUN export GDAL_VERSION=$(gdal-config --version) && \
    pip install --no-cache-dir GDAL==${GDAL_VERSION}

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD cd config && \
    python manage.py migrate --noinput && \
    python manage.py collectstatic --noinput && \
    python manage.py setup_railway && \
    gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2 --timeout 120
