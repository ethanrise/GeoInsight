#!/bin/bash
# 启动 Web 界面

cd "$(dirname "$0")/.."

echo "🚀 启动 GeoInsight Search Web 界面..."
echo "📍 访问地址：http://localhost:7860"
echo ""
echo "💡 提示：如果提示缺少 gradio，请先安装："
echo "   pip install gradio matplotlib pandas"
echo ""

python3 webapp/app.py
