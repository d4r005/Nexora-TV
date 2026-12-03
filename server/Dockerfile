FROM python:3.12-slim

WORKDIR /app
COPY server.py .

EXPOSE 8099
CMD ["python3", "server.py", "--host", "0.0.0.0", "--port", "8099"]
