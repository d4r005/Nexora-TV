FROM python:3.12-slim

WORKDIR /app
COPY server.py m3u.py ./

EXPOSE 8099
# Para arrancar con una lista M3U, pasa la URL al contenedor:
#   docker run -p 8099:8099 nexora-demo --m3u https://ejemplo.com/lista.m3u
CMD ["python3", "server.py", "--host", "0.0.0.0", "--port", "8099"]
