#!/bin/bash
# connect.sh - 连接到多助手系统

if [ -z "$1" ]; then
    echo "用法: ./connect.sh <ngrok-url> [role]"
    echo ""
    echo "示例:"
    echo "  ./connect.sh https://abc123.ngrok-free.app frontend"
    echo "  ./connect.sh https://abc123.ngrok-free.app backend"
    echo "  ./connect.sh https://abc123.ngrok-free.app database"
    exit 1
fi

NGROK_URL="$1"
ROLE="${2:-frontend}"

echo "=========================================="
echo "   连接到 Multi-Agent 系统"
echo "=========================================="
echo "角色: $ROLE"
echo "地址: $NGROK_URL"
echo "=========================================="
echo ""

# 安装依赖
pip install websockets httpx --quiet 2>/dev/null

# 连接
python agent.py $ROLE $NGROK_URL/ws
