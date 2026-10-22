FROM python:3.12-slim
WORKDIR /app
ENV PYTHONPATH=/app PYTHONUNBUFFERED=1 \
    CYGUARD_API_HOST=0.0.0.0 CYGUARD_API_PORT=8000 CYGUARD_SERVICE=api
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python training/train_all.py && useradd -m app && chown -R app /app
USER app
EXPOSE 8000 8501
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import os,urllib.request;urllib.request.urlopen('http://127.0.0.1:%s/health'%os.environ['CYGUARD_API_PORT'])" || exit 1
# CYGUARD_SERVICE=api (default, FastAPI) or ui (Streamlit dashboard on :8501)
CMD ["sh","-c","if [ \"$CYGUARD_SERVICE\" = ui ]; then exec streamlit run app.py --server.address 0.0.0.0 --server.port 8501; else exec uvicorn api.main:app --host \"$CYGUARD_API_HOST\" --port \"$CYGUARD_API_PORT\"; fi"]
