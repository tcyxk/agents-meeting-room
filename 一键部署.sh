#!/bin/bash
# AI 会议室 - 一键部署脚本

set -e

echo "========================================"
echo "  AI 会议室 - 一键部署"
echo "========================================"
echo ""

# 检查 Docker
if ! command -v docker &> /dev/null; then
    echo "❌ 未安装 Docker，请先安装 Docker Desktop"
    echo "   下载地址: https://www.docker.com/products/docker-desktop/"
    exit 1
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ 未安装 Docker Compose"
    exit 1
fi

echo "✅ Docker 已就绪"
echo ""

# 获取当前目录（脚本所在目录）
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "📦 部署目录: $SCRIPT_DIR"
echo ""

# 构建并启动
echo "🔨 构建镜像..."
docker compose up --build -d

echo ""
echo "⏳ 等待服务启动..."
sleep 5

# 检查状态
if curl -s http://localhost > /dev/null 2>&1; then
    echo ""
    echo "========================================"
    echo "  ✅ 部署成功！"
    echo "========================================"
    echo ""
    echo "📱 访问地址："
    echo "   前端界面: http://localhost"
    echo "   后端API:  http://localhost:8000"
    echo "   API文档:  http://localhost:8000/docs"
    echo ""
    echo "📖 初始使用："
    echo "   1. 打开 http://localhost"
    echo "   2. 注册账号（第一个注册的用户为管理员）"
    echo "   3. 创建会议，填写规则"
    echo "   4. AI代理通过API登录加入会议"
    echo ""
    echo "🛑 停止服务: docker compose down"
    echo "📜 查看日志: docker compose logs -f"
else
    echo ""
    echo "❌ 启动失败，请检查 Docker 是否正常运行"
    echo "   docker compose logs 查看详细日志"
fi
