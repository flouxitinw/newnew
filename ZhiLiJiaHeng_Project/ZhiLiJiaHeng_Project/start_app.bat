@echo off
echo [1/3] 正在激活法律AI虚拟环境...
call .\venv\Scripts\activate

echo [2/3] 正在启动 Streamlit 前端 (端口 8501)...
:: 使用 python -m 确保使用 venv 里的 streamlit
python -m streamlit run app.py --server.port 8501

echo [3/3] 程序已关闭。
pause