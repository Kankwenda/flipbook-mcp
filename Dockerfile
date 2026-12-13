FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py .
COPY core/ core/
COPY assets/LISEZMOI.txt assets/
COPY fonts/ fonts/
ENV FLIPBOOK_HTTP=1
EXPOSE 8000
CMD ["python", "server.py", "--http"]
