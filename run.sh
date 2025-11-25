#!/bin/bash
# AI Talking Robot 起動スクリプト

# 色付きメッセージ用の設定
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}AI Talking Robot を起動中...${NC}"

# 仮想環境をアクティベート
if [ -d "venv" ]; then
    source venv/bin/activate
    echo -e "${GREEN}Python仮想環境をアクティベートしました${NC}"
else
    echo -e "${RED}エラー: venv が見つかりません。setup.sh を実行してください${NC}"
    exit 1
fi

# 環境変数の確認
if [ ! -f ".env" ]; then
    echo -e "${RED}エラー: .envファイルが見つかりません${NC}"
    echo -e "${YELLOW}.env.exampleをコピーして必要な設定を行ってください${NC}"
    exit 1
fi

# Google Cloud認証の確認
if [ -z "$GOOGLE_APPLICATION_CREDENTIALS" ]; then
    echo -e "${YELLOW}警告: GOOGLE_APPLICATION_CREDENTIALS が設定されていません${NC}"
fi

# 音声デバイスの確認
echo -e "${BLUE}音声デバイスの確認中...${NC}"
if ! arecord -l | grep -q "card"; then
    echo -e "${RED}エラー: 録音デバイスが見つかりません${NC}"
    echo "音声デバイスを接続してから再試行してください"
    exit 1
fi

if ! aplay -l | grep -q "card"; then
    echo -e "${RED}エラー: 再生デバイスが見つかりません${NC}"
    echo "音声デバイスを接続してから再試行してください"
    exit 1
fi

# プロセス終了時の処理
cleanup() {
    echo -e "\n${YELLOW}AI Talking Robot を終了中...${NC}"
    # バックグラウンドプロセスを終了
    jobs -p | xargs -r kill
    exit 0
}

# シグナルハンドラーを設定
trap cleanup SIGINT SIGTERM

# メインプログラムを起動
echo -e "${GREEN}ロボットを起動します...${NC}"
echo -e "${BLUE}終了するには Ctrl+C を押してください${NC}"
echo ""

# Pythonプログラムを実行
python3 main.py

# 終了処理
cleanup