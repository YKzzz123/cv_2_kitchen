"""
视觉分析服务模块
整合OCR和YOLO检测，提供统一的视觉分析接口
"""
import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional
from aip import AipOcr
from ultralytics import YOLO
import os


class VisionService:
    """视觉分析服务类"""
    
    def __init__(self, ocr_app_id: str, ocr_api_key: str, ocr_secret_key: str, 
                 yolo_model_path: str = "yolov8s.pt"):
        """
        初始化视觉分析服务
        Args:
            ocr_app_id: 百度OCR App ID
            ocr_api_key: 百度OCR API Key
            ocr_secret_key: 百度OCR Secret Key
            yolo_model_path: YOLO模型路径（yolov8s.pt, yolo11n.pt, best.pt）
        """
        # 初始化OCR客户端
        self.ocr_client = AipOcr(ocr_app_id, ocr_api_key, ocr_secret_key)
        self.ocr_client.setConnectionTimeoutInMillis(30000)
        self.ocr_client.setSocketTimeoutInMillis(60000)
        
        # 初始化YOLO模型
        self.yolo_model_path = yolo_model_path
        self.yolo_model = None
        self.load_yolo_model(yolo_model_path)
        
        # OCR权重（用于结果融合时优先考虑OCR结果）
        self.ocr_weight = 1.0
        self.yolo_weight = 0.8
    
    def load_yolo_model(self, model_path: str):
        """
        加载YOLO模型
        Args:
            model_path: 模型文件路径
        """
        try:
            # 检查模型文件是否存在
            if not os.path.exists(model_path):
                # 尝试在test4目录下查找（相对于当前文件）
                current_dir = os.path.dirname(os.path.abspath(__file__))
                project_root = os.path.dirname(os.path.dirname(current_dir))  # 回到test4目录
                test4_path = os.path.join(project_root, os.path.basename(model_path))
                if os.path.exists(test4_path):
                    model_path = test4_path
                else:
                    # 尝试直接使用文件名在当前目录查找
                    model_name = os.path.basename(model_path)
                    test4_path = os.path.join(project_root, model_name)
                    if os.path.exists(test4_path):
                        model_path = test4_path
                    else:
                        raise FileNotFoundError(f"模型文件不存在: {model_path}")
            
            self.yolo_model = YOLO(model_path)
            self.yolo_model_path = model_path
            print(f"YOLO模型加载成功: {model_path}")
        except Exception as e:
            print(f"YOLO模型加载失败: {e}")
            self.yolo_model = None
    
    def set_yolo_model(self, model_name: str):
        """
        切换YOLO模型
        Args:
            model_name: 模型名称（yolov8s, yolo11n, best）
        """
        model_map = {
            "yolov8s": "yolov8s.pt",
            "yolo11n": "yolo11n.pt",
            "best": "best.pt"
        }
        
        if model_name in model_map:
            # 获取项目根目录
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(os.path.dirname(current_dir))  # 回到test4目录
            model_path = os.path.join(project_root, model_map[model_name])
            self.load_yolo_model(model_path)
        else:
            print(f"未知的模型名称: {model_name}")
    
    def preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """
        帧预处理（去噪、缩放等）
        Args:
            frame: 原始帧
        Returns:
            预处理后的帧
        """
        try:
            # 转换为灰度图（用于OCR预处理）
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # 自适应直方图均衡化
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)
            
            # 中值滤波去噪
            denoised = cv2.medianBlur(enhanced, 3)
            
            # 转回BGR格式（YOLO需要彩色图）
            processed = cv2.cvtColor(denoised, cv2.COLOR_GRAY2BGR)
            return processed
        except Exception as e:
            print(f"帧预处理错误: {e}")
            return frame
    
    def image_to_bytes(self, image: np.ndarray) -> bytes:
        """
        将图像转换为字节数据（用于OCR）
        Args:
            image: 图像数组
        Returns:
            图像字节数据
        """
        try:
            # 确保是3通道彩色图
            if len(image.shape) == 2:
                image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
            
            success, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 90])
            if not success:
                return None
            return buffer.tobytes()
        except Exception as e:
            print(f"图像转字节错误: {e}")
            return None
    
    def ocr_recognize(self, image: np.ndarray, bbox: list = None) -> List[Dict]:
        """
        OCR识别
        Args:
            image: 图像数组
            bbox: 可选，指定区域 [x1, y1, x2, y2]，如果提供则只识别该区域
        Returns:
            OCR结果列表，每个元素包含 {'text': str, 'location': dict, 'confidence': float}
        """
        try:
            # 如果指定了bbox，裁剪该区域
            if bbox and len(bbox) == 4:
                x1, y1, x2, y2 = [int(v) for v in bbox]
                h, w = image.shape[:2]
                # 确保坐标在图像范围内
                x1 = max(0, min(x1, w))
                y1 = max(0, min(y1, h))
                x2 = max(0, min(x2, w))
                y2 = max(0, min(y2, h))
                
                if x2 > x1 and y2 > y1:
                    roi_image = image[y1:y2, x1:x2]
                else:
                    roi_image = image
            else:
                roi_image = image
            
            image_bytes = self.image_to_bytes(roi_image)
            if image_bytes is None:
                return []
            
            options = {
                "language_type": "CHN_ENG",
                "detect_direction": "true",
                "detect_language": "true",
                "probability": "true"
            }
            
            result = self.ocr_client.basicGeneral(image_bytes, options)
            
            if 'error_code' in result:
                print(f"OCR错误: {result.get('error_msg', '未知错误')}")
                return []
            
            ocr_results = []
            if 'words_result' in result:
                for item in result['words_result']:
                    location = item.get('location', {})
                    # 如果指定了bbox，需要调整location坐标（加上偏移量）
                    if bbox and len(bbox) == 4:
                        x1, y1 = int(bbox[0]), int(bbox[1])
                        if location:
                            location = {
                                'left': location.get('left', 0) + x1,
                                'top': location.get('top', 0) + y1,
                                'width': location.get('width', 0),
                                'height': location.get('height', 0)
                            }
                    
                    ocr_results.append({
                        'text': item.get('words', ''),
                        'location': location,
                        'confidence': item.get('probability', {}).get('average', 0.0) if isinstance(item.get('probability'), dict) else 0.0
                    })
            
            return ocr_results
        except Exception as e:
            print(f"OCR识别错误: {e}")
            return []
    
    def yolo_detect(self, image: np.ndarray, conf_threshold: float = 0.25, iou_threshold: float = 0.45) -> List[Dict]:
        """
        YOLO目标检测
        Args:
            image: 图像数组
            conf_threshold: 置信度阈值
            iou_threshold: IOU阈值
        Returns:
            检测结果列表，每个元素包含 {'class': str, 'confidence': float, 'bbox': list, 'center': tuple}
        """
        if self.yolo_model is None:
            return []
        
        try:
            results = self.yolo_model(image, conf=conf_threshold, iou=iou_threshold, verbose=False)
            
            detections = []
            if len(results) > 0 and results[0].boxes is not None:
                boxes = results[0].boxes
                names = results[0].names
                
                for i in range(len(boxes)):
                    box = boxes[i]
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    
                    # 计算中心点
                    center_x = (x1 + x2) / 2
                    center_y = (y1 + y2) / 2
                    
                    detections.append({
                        'class': names[cls_id],
                        'confidence': conf,
                        'bbox': [x1, y1, x2, y2],
                        'center': (center_x, center_y)
                    })
            
            return detections
        except Exception as e:
            print(f"YOLO检测错误: {e}")
            return []
    
    def analyze_frame(self, frame: np.ndarray, use_preprocess: bool = True, 
                     conf_threshold: float = 0.25, iou_threshold: float = 0.45) -> Dict:
        """
        分析单帧（OCR + YOLO融合）
        Args:
            frame: 原始帧
            use_preprocess: 是否使用预处理
            conf_threshold: YOLO置信度阈值
            iou_threshold: YOLO IOU阈值
        Returns:
            融合后的分析结果
        """
        # 预处理
        processed_frame = self.preprocess_frame(frame) if use_preprocess else frame
        
        # 并行执行OCR和YOLO
        ocr_results = self.ocr_recognize(processed_frame)
        yolo_results = self.yolo_detect(frame, conf_threshold=conf_threshold, iou_threshold=iou_threshold)  # YOLO使用原始帧
        
        # 获取图像尺寸
        h, w = frame.shape[:2]
        
        # 计算距离和方位（基于位置信息）
        frame_center = (w / 2, h / 2)
        
        # 为OCR结果添加位置信息
        for ocr_item in ocr_results:
            location = ocr_item.get('location', {})
            if location:
                # 计算OCR文字的中心位置
                ocr_center_x = (location.get('left', 0) + location.get('width', 0) / 2)
                ocr_center_y = (location.get('top', 0) + location.get('height', 0) / 2)
                ocr_item['center'] = (ocr_center_x, ocr_center_y)
                
                # 计算相对位置和距离
                dx = ocr_center_x - frame_center[0]
                dy = ocr_center_y - frame_center[1]
                distance = np.sqrt(dx**2 + dy**2)
                ocr_item['distance'] = distance
                ocr_item['direction'] = self._get_direction(dx, dy, w, h)
            else:
                ocr_item['center'] = None
                ocr_item['distance'] = None
                ocr_item['direction'] = None
        
        # 为YOLO结果添加位置信息
        for yolo_item in yolo_results:
            center_x, center_y = yolo_item['center']
            dx = center_x - frame_center[0]
            dy = center_y - frame_center[1]
            distance = np.sqrt(dx**2 + dy**2)
            yolo_item['distance'] = distance
            yolo_item['direction'] = self._get_direction(dx, dy, w, h)
        
        return {
            'ocr_results': ocr_results,
            'yolo_results': yolo_results,
            'frame_size': (w, h),
            'frame_center': frame_center
        }
    
    def _get_direction(self, dx: float, dy: float, width: int, height: int) -> str:
        """
        根据偏移量判断方位
        Args:
            dx: x方向偏移
            dy: y方向偏移
            width: 图像宽度
            height: 图像高度
        Returns:
            方位描述（如：左上方、中心、右下方等）
        """
        # 定义区域阈值（图像分为9个区域）
        w_threshold = width / 3
        h_threshold = height / 3
        
        # 判断水平方向
        if dx < -w_threshold:
            h_dir = "左边"
        elif dx > w_threshold:
            h_dir = "右边"
        else:
            h_dir = "中间"
        
        # 判断垂直方向
        if dy < -h_threshold:
            v_dir = "上方"
        elif dy > h_threshold:
            v_dir = "下方"
        else:
            v_dir = ""
        
        # 判断距离
        distance_ratio = np.sqrt(dx**2 + dy**2) / np.sqrt(width**2 + height**2)
        if distance_ratio < 0.2:
            dist_desc = "近处"
        elif distance_ratio < 0.5:
            dist_desc = "中距离"
        else:
            dist_desc = "远处"
        
        # 组合描述
        if v_dir:
            return f"{dist_desc}的{h_dir}{v_dir}"
        else:
            return f"{dist_desc}的{h_dir}"
    
    def analyze_uploaded_image(self, image_path: str) -> Dict:
        """
        分析上传的图片
        Args:
            image_path: 图片文件路径
        Returns:
            分析结果
        """
        try:
            image = cv2.imread(image_path)
            if image is None:
                return {'error': '无法读取图片文件'}
            
            return self.analyze_frame(image)
        except Exception as e:
            print(f"分析上传图片错误: {e}")
            return {'error': str(e)}
    
    def draw_detection_results(self, frame: np.ndarray, ocr_results: List[Dict], 
                              yolo_results: List[Dict]) -> np.ndarray:
        """
        在图像上绘制检测结果
        Args:
            frame: 原始图像
            ocr_results: OCR结果列表
            yolo_results: YOLO结果列表
        Returns:
            带标注的图像
        """
        annotated_frame = frame.copy()
        
        # 绘制YOLO检测框
        for yolo_item in yolo_results:
            bbox = yolo_item.get('bbox', [])
            if len(bbox) == 4:
                x1, y1, x2, y2 = [int(v) for v in bbox]
                class_name = yolo_item.get('class', '')
                confidence = yolo_item.get('confidence', 0.0)
                
                # 绘制边界框
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                
                # 绘制标签
                label = f"{class_name} {confidence:.2f}"
                label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)
                cv2.rectangle(annotated_frame, (x1, y1 - label_size[1] - 10), 
                            (x1 + label_size[0], y1), (0, 255, 0), -1)
                cv2.putText(annotated_frame, label, (x1, y1 - 5), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
        
        # 绘制OCR文字区域
        for ocr_item in ocr_results:
            location = ocr_item.get('location', {})
            if location:
                left = location.get('left', 0)
                top = location.get('top', 0)
                width = location.get('width', 0)
                height = location.get('height', 0)
                text = ocr_item.get('text', '')
                
                # 绘制文字区域框
                cv2.rectangle(annotated_frame, (left, top), 
                            (left + width, top + height), (255, 0, 0), 2)
                
                # 绘制文字内容
                if text:
                    label_size, _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                    cv2.rectangle(annotated_frame, (left, top - label_size[1] - 10), 
                                (left + label_size[0], top), (255, 0, 0), -1)
                    cv2.putText(annotated_frame, text, (left, top - 5), 
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        return annotated_frame
    
    def get_annotated_image_base64(self, frame: np.ndarray, ocr_results: List[Dict], 
                                   yolo_results: List[Dict]) -> str:
        """
        获取带标注图像的base64编码
        Args:
            frame: 原始图像
            ocr_results: OCR结果列表
            yolo_results: YOLO结果列表
        Returns:
            base64编码的图像字符串
        """
        import base64
        annotated_frame = self.draw_detection_results(frame, ocr_results, yolo_results)
        _, buffer = cv2.imencode('.jpg', annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
        image_base64 = base64.b64encode(buffer).decode('utf-8')
        return image_base64

