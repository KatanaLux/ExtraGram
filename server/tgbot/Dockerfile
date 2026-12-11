FROM python:3.12-slim
RUN pip install --no-cache-dir requests phonenumbers
WORKDIR /app
COPY bot.py /app/bot.py
CMD ["python", "-u", "/app/bot.py"]
