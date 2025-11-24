"""
上下文管理器模块
管理对话历史和帧分析结果
"""
from typing import List, Dict, Optional
from datetime import datetime
import json


class ContextManager:
    """上下文管理器类"""
    
    def __init__(self, max_history: int = 50):
        """
        初始化上下文管理器
        Args:
            max_history: 最大历史记录数
        """
        self.max_history = max_history
        self.conversation_history: List[Dict] = []
        self.frame_results: List[Dict] = []  # 存储帧分析结果
        self.current_frame_result: Optional[Dict] = None  # 当前帧的分析结果
    
    def add_conversation(self, question: str, answer: str, 
                        frame_result: Optional[Dict] = None):
        """
        添加对话记录
        Args:
            question: 用户问题
            answer: 系统回答
            frame_result: 对应的帧分析结果（可选）
        """
        conversation = {
            'timestamp': datetime.now().isoformat(),
            'question': question,
            'answer': answer,
            'frame_result': frame_result
        }
        
        self.conversation_history.append(conversation)
        
        # 限制历史记录数量
        if len(self.conversation_history) > self.max_history:
            self.conversation_history.pop(0)
    
    def get_recent_conversations(self, count: int = 10) -> List[Dict]:
        """
        获取最近的对话记录
        Args:
            count: 获取的记录数
        Returns:
            对话记录列表
        """
        return self.conversation_history[-count:]
    
    def set_current_frame_result(self, frame_result: Dict):
        """
        设置当前帧的分析结果
        Args:
            frame_result: 帧分析结果
        """
        self.current_frame_result = frame_result
        
        # 同时保存到历史记录
        self.frame_results.append(frame_result)
        if len(self.frame_results) > self.max_history:
            self.frame_results.pop(0)
    
    def get_current_frame_result(self) -> Optional[Dict]:
        """
        获取当前帧的分析结果
        Returns:
            当前帧分析结果
        """
        return self.current_frame_result
    
    def get_latest_frame_result(self) -> Optional[Dict]:
        """
        获取最新的帧分析结果
        Returns:
            最新的帧分析结果
        """
        if self.frame_results:
            return self.frame_results[-1]
        return None
    
    def clear_history(self):
        """清空历史记录"""
        self.conversation_history.clear()
        self.frame_results.clear()
        self.current_frame_result = None
    
    def export_history(self, file_path: str):
        """
        导出历史记录到文件
        Args:
            file_path: 文件路径
        """
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump({
                    'conversations': self.conversation_history,
                    'frame_results': self.frame_results
                }, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"导出历史记录错误: {e}")
    
    def import_history(self, file_path: str):
        """
        从文件导入历史记录
        Args:
            file_path: 文件路径
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.conversation_history = data.get('conversations', [])
                self.frame_results = data.get('frame_results', [])
                if self.frame_results:
                    self.current_frame_result = self.frame_results[-1]
        except Exception as e:
            print(f"导入历史记录错误: {e}")


