FROM python:3.12-slim
WORKDIR /app
COPY agent.py app.py ./
COPY data ./data
ENV PORT=8080 PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["python3", "app.py"]
