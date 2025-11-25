#!/bin/bash
# AI Talking Robot セットアップスクリプト for Raspberry Pi

echo "AI Talking Robot セットアップを開始します..."

# システムアップデート
echo "システムをアップデート中..."
sudo apt update && sudo apt upgrade -y

# 必要なシステムパッケージをインストール
echo "必要なパッケージをインストール中..."
sudo apt install -y \
    python3-pip \
    python3-venv \
    python3-dev \
    portaudio19-dev \
    alsa-utils \
    pulseaudio \
    git \
    curl \
    wget

# Python仮想環境を作成
echo "Python仮想環境を作成中..."
python3 -m venv venv
source venv/bin/activate

# Python依存関係をインストール
echo "Python依存関係をインストール中..."
pip install --upgrade pip
pip install -r requirements.txt

# 音声デバイスの設定確認
echo "音声デバイスを確認中..."
arecord -l
aplay -l

# Google Cloud認証設定の確認
if [ ! -f .env ]; then
    echo ".envファイルを作成してください:"
    cp .env.example .env
    echo "必要なAPIキーを.envファイルに設定してください"
fi

# Fish Audio MCP サーバーのセットアップ（例）
# 実際のFish Audio MCPサーバーの設定に合わせて調整が必要
echo "MCP設定を確認中..."
echo "Fish Audio MCPサーバーが起動していることを確認してください"

# 音声テスト
echo "音声テストを実行中..."
python3 test_audio.py

# 権限設定
chmod +x run.sh
chmod +x main.py

echo ""
echo "セットアップが完了しました！"
echo ""
echo "次の手順:"
echo "1. .envファイルに必要なAPIキーを設定してください"
echo "2. Google Cloud認証ファイルを適切な場所に配置してください"
echo "3. Fish Audio MCPサーバーが起動していることを確認してください"
echo "4. ./run.sh でロボットを起動してください"
echo ""