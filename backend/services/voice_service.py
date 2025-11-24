"""
语音处理服务模块
提供ASR（语音转文字）和TTS（文字转语音）功能
"""
import os
import tempfile
import subprocess
import edge_tts
import asyncio
from typing import Optional, Tuple


class VoiceService:
    """语音处理服务类"""
    
    def __init__(self):
        """初始化语音服务"""
        self.voice_name = "zh-CN-XiaoxiaoNeural"  # 默认中文语音
        self.rate = "+0%"  # 默认语速
        
    def set_voice_speed(self, speed: float):
        """
        设置语音语速
        Args:
            speed: 语速倍数，范围建议0.5-2.0
        """
        # edge-tts语速格式：+50%表示加快50%，-50%表示减慢50%
        speed_percent = int((speed - 1.0) * 100)
        self.rate = f"{speed_percent:+d}%"
    
    def set_voice(self, voice_name: str):
        """
        设置语音类型
        Args:
            voice_name: 语音名称，如 "zh-CN-XiaoxiaoNeural"
        """
        self.voice_name = voice_name
    
    async def text_to_speech_async(self, text: str) -> bytes:
        """
        异步文字转语音
        Args:
            text: 要转换的文字
        Returns:
            音频数据的字节流
        """
        try:
            communicate = edge_tts.Communicate(
                text=text,
                voice=self.voice_name,
                rate=self.rate
            )
            audio_data = b""
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_data += chunk["data"]
            return audio_data
        except Exception as e:
            print(f"TTS错误: {e}")
            return b""
    
    def text_to_speech(self, text: str) -> bytes:
        """
        同步文字转语音（封装异步方法）
        Args:
            text: 要转换的文字
        Returns:
            音频数据的字节流
        """
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(self.text_to_speech_async(text))
    
    def save_audio_to_file(self, audio_data: bytes, output_path: str) -> bool:
        """
        保存音频数据到文件
        Args:
            audio_data: 音频字节数据
            output_path: 输出文件路径
        Returns:
            是否成功
        """
        try:
            with open(output_path, "wb") as f:
                f.write(audio_data)
            return True
        except Exception as e:
            print(f"保存音频文件错误: {e}")
            return False
    
    def speech_to_text_whisper(self, audio_file_path: str) -> Optional[str]:
        """
        使用Whisper进行语音转文字
        Args:
            audio_file_path: 音频文件路径
        Returns:
            识别出的文字，失败返回None
        """
        try:
            # 使用whisper命令行工具（需要先安装：pip install openai-whisper）
            # 或者使用whisper库的Python API
            import whisper
            
            model = whisper.load_model("base")  # 使用base模型，可根据需要调整
            result = model.transcribe(audio_file_path, language="zh")
            return result["text"].strip()
        except ImportError:
            print("警告: whisper未安装，请运行: pip install openai-whisper")
            return None
        except Exception as e:
            print(f"ASR错误: {e}")
            return None
    
    def speech_to_text_whisper_api(self, audio_data: bytes) -> Optional[str]:
        """
        使用Whisper API进行语音转文字（从字节数据）
        Args:
            audio_data: 音频字节数据
        Returns:
            识别出的文字，失败返回None
        """
        try:
            # 创建临时文件
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_file:
                tmp_file.write(audio_data)
                tmp_path = tmp_file.name
            
            try:
                result = self.speech_to_text_whisper(tmp_path)
                return result
            finally:
                # 清理临时文件
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
        except Exception as e:
            print(f"ASR处理错误: {e}")
            return None


