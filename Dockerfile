FROM python:3.12-slim
WORKDIR /app
COPY . /app
ENV PYTHONUNBUFFERED=1
EXPOSE 8755
# El bot corre dentro del contenedor; el estado y la Q-Table viven en /app/state
VOLUME ["/app/state"]
CMD ["python3", "web/app.py", "--host", "0.0.0.0", "--port", "8755"]
