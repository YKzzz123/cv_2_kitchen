"""
帧处理工具模块
提供摄像头帧采集和处理功能
"""
import cv2
import numpy as np
from typing import Optional, Tuple


class FrameProcessor:
    """帧处理器类"""
    
    def __init__(self, camera_index: int = 0):
        """
        初始化帧处理器
        Args:
            camera_index: 摄像头索引
        """
        self.camera_index = camera_index
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_running = False
    
    def initialize_camera(self, width: int = 1280, height: int = 720, fps: int = 30) -> bool:
        """
        初始化摄像头
        Args:
            width: 图像宽度
            height: 图像高度
            fps: 帧率
        Returns:
            是否成功
        """
        try:
            # 尝试打开摄像头
            self.cap = cv2.VideoCapture(self.camera_index)
            
            if not self.cap.isOpened():
                # 尝试其他索引
                for idx in [1, 2]:
                    self.cap = cv2.VideoCapture(idx)
                    if self.cap.isOpened():
                        self.camera_index = idx
                        break
            
            if not self.cap.isOpened():
                print("无法打开摄像头")
                return False
            
            # 设置摄像头参数
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            self.cap.set(cv2.CAP_PROP_FPS, fps)
            
            self.is_running = True
            print(f"摄像头初始化成功（索引：{self.camera_index}）")
            return True
            
        except Exception as e:
            print(f"摄像头初始化错误: {e}")
            return False
    
    def capture_frame(self) -> Optional[np.ndarray]:
        """
        捕获一帧
        Returns:
            帧图像，失败返回None
        """
        if self.cap is None or not self.is_running:
            return None
        
        try:
            ret, frame = self.cap.read()
            if ret:
                return frame
            else:
                return None
        except Exception as e:
            print(f"捕获帧错误: {e}")
            return None
    
    def release(self):
        """释放摄像头资源"""
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.is_running = False
    
    def is_camera_available(self) -> bool:
        """
        检查摄像头是否可用
        Returns:
            是否可用
        """
        return self.cap is not None and self.cap.isOpened()
    
    def get_frame_size(self) -> Optional[Tuple[int, int]]:
        """
        获取当前帧尺寸
        Returns:
            (宽度, 高度)，失败返回None
        """
        if self.cap is None:
            return None
        
        try:
            width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            return (width, height)
        except:
            return None


