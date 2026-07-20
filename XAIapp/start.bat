@echo off
chcp 65001 > nul
title X投稿ダッシュボード

echo ================================================
echo   X 投稿ダッシュボード を起動しています...
echo ================================================
echo.

:: ライブラリの確認・インストール
echo [1/2] 必要なライブラリを確認中...
pip install -r requirements.txt -q
if errorlevel 1 (
    echo [ERROR] ライブラリのインストールに失敗しました。
    echo Pythonとネットワーク接続を確認してから再実行してください。
    pause
    exit /b 1
)
echo.

:: アプリ起動
echo [2/2] アプリを起動中... ブラウザが自動で開きます
echo.
echo アプリを終了するには、このウィンドウを閉じてください。
echo.
streamlit run app.py --server.headless false

pause
