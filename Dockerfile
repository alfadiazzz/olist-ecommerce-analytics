FROM python:3.13.18-slim-trixie AS build
RUN python -m venv /venv
COPY requirements.txt .
RUN /venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.13.18-slim-trixie
LABEL org.opencontainers.image.source="https://github.com/alfadiazzz/olist-ecommerce-analytics" \
      org.opencontainers.image.description="Streamlit dashboard for the Olist e-commerce analysis. Data: Olist on Kaggle, CC BY-NC-SA 4.0."
RUN useradd --create-home app
COPY --from=build /venv /venv
WORKDIR /srv
COPY app/ app/
USER app
ENV PATH="/venv/bin:$PATH" PYTHONUNBUFFERED=1
EXPOSE 8501
# The slim image has no curl, so the check uses Python.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=4)"]
CMD ["streamlit", "run", "app/streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
