FROM runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive \
    HF_HUB_ENABLE_HF_TRANSFER=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update -qq && \
    apt-get install -y -qq ffmpeg git curl libegl1 libgl1 libgles2 libglib2.0-0 && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN git clone --depth 1 https://github.com/antgroup/ditto-talkinghead.git /app/ditto-talkinghead && \
    git clone --depth 1 https://github.com/KwaiVGI/LivePortrait.git /app/LivePortrait && \
    git clone --depth 1 https://github.com/TMElyralab/MuseTalk.git /app/MuseTalk

COPY handler.py /app/handler.py

CMD ["python3", "-u", "/app/handler.py"]
