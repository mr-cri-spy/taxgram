FROM python:3.12-slim
WORKDIR /app/v2
COPY v2/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY v2/ .
USER 65534
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health',timeout=3)"
CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8000"]
