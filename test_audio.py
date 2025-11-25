#!/usr/bin/env python3
"""
音声デバイステストスクリプト
ラズパイの音声入出力をテストします
"""

import pyaudio
import wave
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_audio_devices():
    """利用可能な音声デバイスをテスト"""
    print("=== 音声デバイステスト ===")
    
    audio = pyaudio.PyAudio()
    
    print(f"PyAudio バージョン: {pyaudio.get_portaudio_version_text()}")
    print(f"利用可能デバイス数: {audio.get_device_count()}")
    print()
    
    # デバイス一覧表示
    print("利用可能な音声デバイス:")
    for i in range(audio.get_device_count()):
        device_info = audio.get_device_info_by_index(i)
        print(f"  {i}: {device_info['name']}")
        print(f"     入力チャンネル: {device_info['maxInputChannels']}")
        print(f"     出力チャンネル: {device_info['maxOutputChannels']}")
        print(f"     デフォルトサンプルレート: {device_info['defaultSampleRate']}")
        print()
    
    audio.terminate()

def test_recording():
    """録音テスト"""
    print("=== 録音テスト ===")
    print("3秒間録音します...")
    
    CHUNK = 1024
    FORMAT = pyaudio.paInt16
    CHANNELS = 1
    RATE = 16000
    RECORD_SECONDS = 3
    WAVE_OUTPUT_FILENAME = "test_recording.wav"
    
    audio = pyaudio.PyAudio()
    
    try:
        stream = audio.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=RATE,
            input=True,
            frames_per_buffer=CHUNK
        )
        
        print("録音開始...")
        frames = []
        
        for i in range(0, int(RATE / CHUNK * RECORD_SECONDS)):
            data = stream.read(CHUNK)
            frames.append(data)
            
        print("録音完了")
        
        stream.stop_stream()
        stream.close()
        
        # WAVファイルに保存
        wf = wave.open(WAVE_OUTPUT_FILENAME, 'wb')
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(audio.get_sample_size(FORMAT))
        wf.setframerate(RATE)
        wf.writeframes(b''.join(frames))
        wf.close()
        
        print(f"録音ファイルを保存しました: {WAVE_OUTPUT_FILENAME}")
        return True
        
    except Exception as e:
        print(f"録音エラー: {e}")
        return False
    finally:
        audio.terminate()

def test_playback():
    """再生テスト"""
    print("=== 再生テスト ===")
    
    WAVE_INPUT_FILENAME = "test_recording.wav"
    
    try:
        # 録音したファイルを再生
        wf = wave.open(WAVE_INPUT_FILENAME, 'rb')
        
        audio = pyaudio.PyAudio()
        
        stream = audio.open(
            format=audio.get_format_from_width(wf.getsampwidth()),
            channels=wf.getnchannels(),
            rate=wf.getframerate(),
            output=True
        )
        
        print("録音したファイルを再生しています...")
        
        data = wf.readframes(1024)
        while data:
            stream.write(data)
            data = wf.readframes(1024)
            
        stream.stop_stream()
        stream.close()
        audio.terminate()
        wf.close()
        
        print("再生完了")
        return True
        
    except Exception as e:
        print(f"再生エラー: {e}")
        return False

def test_latency():
    """音声レイテンシテスト"""
    print("=== レイテンシテスト ===")
    
    CHUNK = 512  # 小さなチャンクでレイテンシ測定
    FORMAT = pyaudio.paInt16
    CHANNELS = 1
    RATE = 16000
    
    audio = pyaudio.PyAudio()
    
    try:
        # 入力ストリーム
        input_stream = audio.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=RATE,
            input=True,
            frames_per_buffer=CHUNK
        )
        
        # 出力ストリーム
        output_stream = audio.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=RATE,
            output=True,
            frames_per_buffer=CHUNK
        )
        
        print("5秒間のリアルタイム音声パススルーテスト...")
        print("話してください（入力がそのまま出力されます）")
        
        start_time = time.time()
        while time.time() - start_time < 5.0:
            data = input_stream.read(CHUNK, exception_on_overflow=False)
            output_stream.write(data)
            
        input_stream.stop_stream()
        output_stream.stop_stream()
        input_stream.close()
        output_stream.close()
        
        print("レイテンシテスト完了")
        return True
        
    except Exception as e:
        print(f"レイテンシテストエラー: {e}")
        return False
    finally:
        audio.terminate()

def main():
    """メインテスト関数"""
    print("AI Talking Robot 音声テストを開始します")
    print("=" * 50)
    
    # デバイス一覧表示
    test_audio_devices()
    
    # 録音テスト
    if test_recording():
        # 再生テスト
        test_playback()
    
    # レイテンシテスト
    test_latency()
    
    print("=" * 50)
    print("テスト完了")

if __name__ == "__main__":
    main()