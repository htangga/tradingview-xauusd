FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY analysis.py server.py ./

# MCP server berjalan lewat stdio, jalankan container dengan `docker run -i`
CMD ["python", "server.py"]
