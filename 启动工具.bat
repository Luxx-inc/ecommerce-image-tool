@echo off
title 图片识别上架工具
cd /d "%~dp0"
echo 正在启动图片识别上架工具...
python 启动上架工具.py
echo.
echo 服务已停止（关闭此窗口即可）。
pause
