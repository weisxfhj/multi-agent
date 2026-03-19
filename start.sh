#!/bin/bash
# multi-agent-start.sh - 一键启动多助手系统

set -e

echo "=========================================="
echo "   Multi-Agent 协作系统启动脚本"
echo "=========================================="

# 检查ngrok是否安装
if ! command -v ngrok &> /dev/null; then
    echo "❌ ngrok 未安装"
    echo "请先安装: https://ngrok.com/download"
    exit 1
fi

# 检查token是否配置
if ! ngrok config check-token &> /dev/null; then
    echo "❌ ngrok token 未配置"
    echo "请运行: ngrok config add-authtoken 你的token"
    exit 1
fi

echo ""
echo "1️⃣  启动协调服务器..."
python coordinator.py &
COORDINATOR_PID=$!
sleep 2

echo ""
echo "2️⃣  启动 ngrok 隧道..."
ngrok http 8000 --log=stdout > /tmp/ngrok.log 2>&1 &
NGROK_PID=$!

sleep 3

# 获取ngrok URL
NGROK_URL=$(grep -o 'https://[^ ]*ngrok-free.app' /tmp/ngrok.log | head -1)

if [ -z "$NGROK_URL" ]; then
    echo "❌ 无法获取ngrok URL"
    cat /tmp/ngrok.log
    exit 1
fi

echo ""
echo "=========================================="
echo "✅ 系统启动成功！"
echo "=========================================="
echo ""
echo "📡 公网地址: $NGROK_URL"
echo ""
echo "其他电脑连接方式:"
echo "  python agent.py frontend $NGROK_URL/ws"
echo "  python agent.py backend $NGROK_URL/ws"
echo "  python agent.py database $NGROK_URL/ws"
echo ""
echo "📋 控制台: $NGROK_URL (打开console.html)"
echo ""
echo "按 Ctrl+C 停止所有服务"
echo "=========================================="

# 等待中断信号
wait
