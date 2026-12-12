FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Najpierw same pliki zależności — warstwa zbuduje się ponownie tylko przy ich zmianie
COPY pyproject.toml uv.lock* ./

RUN uv sync --frozen --no-dev --no-install-project

# Reszta kodu aplikacji
COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]