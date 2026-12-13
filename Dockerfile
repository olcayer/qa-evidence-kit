FROM python:3.12-slim
WORKDIR /app
COPY qa_evidence /app/qa_evidence
USER 65534:65534
ENTRYPOINT ["python", "-m", "qa_evidence"]
