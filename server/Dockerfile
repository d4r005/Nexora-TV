FROM python:3.12-slim

WORKDIR /app
COPY server.py m3u.py xmltv.py vod.py ./

EXPOSE 8099
# Para arrancar con una lista M3U (y su guia XMLTV), pasa la URL al contenedor:
#   docker run -p 8099:8099 nexora-demo --m3u https://ejemplo.com/lista.m3u
#   docker run -p 8099:8099 nexora-demo --m3u lista.m3u --epg guia.xml.gz
#   docker run -p 8099:8099 nexora-demo --xtream host:8080 usuario clave
#   docker run -p 8099:8099 nexora-demo --vod-archive
CMD ["python3", "server.py", "--host", "0.0.0.0", "--port", "8099"]
