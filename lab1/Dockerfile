FROM python:3.11-alpine

WORKDIR /app

COPY server.py /app/
COPY client.py /app/

RUN chmod +x /app/server.py /app/client.py

RUN mkdir -p /app/content

EXPOSE 8000

CMD ["python", "server.py", "/app/content"]