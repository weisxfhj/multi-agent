# Multi-Agent System Dockerfile

FROM python:3.11-slim

WORKDIR /app

# 安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制代码
COPY *.py .

# 暴露端口
EXPOSE 8000

# 默认命令：启动协调服务器
CMD ["python", "coordinator.py"]
