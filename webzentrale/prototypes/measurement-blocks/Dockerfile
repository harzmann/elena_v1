# Copyright (c) 2026 Jörg Harzmann. Local test runner only; not a release/deploy image.
FROM elena-api:0.22.3
USER root
RUN pip install --no-cache-dir zstandard==0.26.0 pytest==9.0.2
COPY measurement_blocks /app/elena/measurement_blocks
COPY tests /prototype-tests
USER 10001:0
CMD ["python", "-m", "elena.measurement_blocks.benchmark", "--input", "/input/sample.jsonl.gz", "--output", "/output/capacity.json"]
