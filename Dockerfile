FROM python:3.11-slim
WORKDIR /ledger
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY tailledger ./tailledger
COPY tests ./tests
COPY sample_data ./sample_data
CMD ["python", "-m", "tailledger"]
