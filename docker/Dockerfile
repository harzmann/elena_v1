FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends g++ libportaudio2 python3-tk && rm -rf /var/lib/apt/lists/*
WORKDIR /lab
COPY pc/requirements.txt /lab/pc/requirements.txt
RUN pip install --no-cache-dir -r /lab/pc/requirements.txt
COPY pc/ /lab/pc/
COPY firmware/include/ /lab/firmware/include/
COPY tests/ /lab/tests/
COPY docker/ /lab/docker/
ENV PYTHONPATH=/lab/pc:/lab/tests NOTRUF_NATIVE_DLL=/lab/core.so PYTHONUNBUFFERED=1
RUN g++ -std=c++17 -shared -fPIC -O2 -I /lab/firmware/include /lab/tests/native_core.cpp -o /lab/core.so
CMD ["python","/lab/docker/run_tests.py"]
