# AI談話ロボット (Raspberry Pi)

Google STT → ChatGPT → Fish Audio TTS を組み合わせた、低レイテンシなAI談話ロボットシステムです。Fish Audio MCPを活用してストリーミングによる高速音声合成を実現しています。

## 🚀 特徴

- **低レイテンシ設計**: MCP (Model Context Protocol) とストリーミングによる高速レスポンス
- **ラズパイ最適化**: リソース制約下での効率的な動作
- **モジュラー設計**: 各コンポーネントが独立して動作
- **リアルタイム音声処理**: 音声認識から応答生成、音声合成まで一貫したストリーミング処理

## 📋 システム要件

- Raspberry Pi 4 (4GB RAM以上推奨)
- Python 3.8以上
- USBマイク・スピーカー
- インターネット接続

## 🛠️ セットアップ

### 1. 基本セットアップ

```bash
# プロジェクトをクローンまたはダウンロード
cd raspi_test

# セットアップスクリプトを実行
chmod +x setup.sh
./setup.sh
```

### 2. 環境変数の設定

`.env.example`を`.env`にコピーして、必要なAPIキーを設定してください:

```bash
cp .env.example .env
nano .env
```

必要な設定項目:
- `GOOGLE_APPLICATION_CREDENTIALS`: Google Cloudの認証ファイルパス
- `OPENAI_API_KEY`: OpenAI APIキー
- `FISH_AUDIO_API_KEY`: Fish Audio APIキー
- `FISH_AUDIO_MCP_URL`: Fish Audio MCPサーバーのURL

### 3. Google Cloud認証

1. Google Cloud Consoleで Speech-to-Text APIを有効化
2. サービスアカウントキーをダウンロード
3. ファイルパスを`.env`の`GOOGLE_APPLICATION_CREDENTIALS`に設定

### 4. Fish Audio MCP設定

Fish Audio MCPサーバーを起動するか、適切なエンドポイントを`.env`で設定してください。

## 🎯 使用方法

### ロボットの起動

```bash
./run.sh
```

### 基本的な対話フロー

1. ロボットが起動すると、ウェイクワード検出モードに入ります
2. 「こんにちは」「おはよう」などを話しかけてください
3. 認識されると会話モードに入ります
4. 自然に話しかけてください
5. 「終了」「バイバイ」などで会話を終了できます

### 音声テスト

システムの音声機能をテストするには:

```bash
python3 test_audio.py
```

## 📁 プロジェクト構造

```
raspi_test/
├── main.py                 # メインアプリケーション
├── config.py              # 設定管理
├── requirements.txt       # Python依存関係
├── .env.example          # 環境変数テンプレート
├── setup.sh              # セットアップスクリプト
├── run.sh                # 起動スクリプト
├── test_audio.py         # 音声テストスクリプト
└── modules/
    ├── stt.py            # Google STTモジュール
    ├── chatgpt.py        # ChatGPT連携モジュール
    ├── fish_tts.py       # Fish Audio TTS & MCPモジュール
    └── audio_handler.py  # 音声入出力管理
```

## ⚙️ カスタマイズ

### レスポンス速度の調整

`config.py`でパフォーマンス設定を調整できます:

```python
# レスポンス最適化
MAX_CONCURRENT_REQUESTS = 2      # 同時リクエスト数
STREAM_BUFFER_SIZE = 4096        # ストリームバッファサイズ
OPENAI_MODEL = "gpt-4o-mini"     # 使用するGPTモデル
```

### 音声認識設定

Voice Activity Detection (VAD) の閾値を調整:

```python
# audio_handler.py または main.py
audio.set_vad_threshold(1500)    # 環境に応じて調整
audio.set_silence_duration(2.0)  # 無音検出時間
```

## 🔧 トラブルシューティング

### 音声デバイスが認識されない

```bash
# デバイス一覧を確認
arecord -l
aplay -l

# ALSA設定の確認
cat /proc/asound/cards
```

### API接続エラー

1. `.env`ファイルの設定を確認
2. インターネット接続を確認
3. APIキーの有効性を確認

### MCP接続エラー

1. Fish Audio MCPサーバーの起動を確認
2. URLとポート番号を確認
3. ファイアウォール設定を確認

### メモリ不足

ラズパイでメモリ不足が発生する場合:

1. 同時リクエスト数を削減: `MAX_CONCURRENT_REQUESTS = 1`
2. 会話履歴を短縮: `ChatGPTHandler.add_to_history()`の履歴上限を調整
3. モデル選択を軽量化: `OPENAI_MODEL = "gpt-3.5-turbo"`

## 📊 パフォーマンス最適化

### ストリーミング設定

- **enable_streaming**: TTS/ChatGPTのストリーミング有効/無効
- **enable_quick_response**: クイックレスポンスモード
- **MCP connection**: Fish Audio MCPによる低レイテンシTTS

### ラズパイ最適化のヒント

1. **CPUリミット**: 重い処理は制限して他のプロセスをブロックしない
2. **メモリ管理**: 会話履歴を適切な長さに維持
3. **ネットワーク最適化**: 接続プールの再利用
4. **音声バッファ**: 適切なチャンクサイズでレイテンシを最小化

## 🤝 貢献

バグ報告や機能提案は、GitHubのIssuesでお願いします。

## 📄 ライセンス

MIT License

## 🔗 関連リンク

- [Google Cloud Speech-to-Text](https://cloud.google.com/speech-to-text)
- [OpenAI API](https://openai.com/api/)
- [Fish Audio](https://fish.audio/)
- [PyAudio Documentation](https://pypi.org/project/PyAudio/)