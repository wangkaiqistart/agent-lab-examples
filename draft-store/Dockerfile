FROM python:3.12-slim-bookworm
WORKDIR /service
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY storage.py ./
USER 10001:10001
CMD ["python", "-m", "uvicorn", "storage:local", "--factory", "--host", "0.0.0.0", "--port", "8000"]
