FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch
RUN pip install --no-cache-dir -r requirements.txt
COPY sklearn-pin.txt /tmp/sklearn-pin.txt
RUN python -m pip install --no-cache-dir --no-deps -r /tmp/sklearn-pin.txt
COPY . .
CMD ["python", "fog_node_runtime.py"]
