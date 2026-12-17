FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY requirements.txt pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir -e .

# Build the synthetic SQLite DB at image build time (DB is gitignored,
# so it cannot be COPYied from the repo).
COPY data/public/sql ./data/public/sql
RUN python data/public/sql/init_services.py \
    && python data/public/sql/init_doctors.py \
    && python data/public/sql/init_appointments.py

EXPOSE 8000
CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]
