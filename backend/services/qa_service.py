"""
问答匹配服务模块
处理用户提问，结合视觉分析结果生成自然语言回答
"""
import re
from typing import Dict, List, Optional, Tuple


class QAService:
    """问答匹配服务类"""
    
    def __init__(self):
        """初始化问答服务"""
        # 意图识别规则
        self.intent_patterns = {
            'current_items': [
                r'当前.*有什么',
                r'画面.*有什么',
                r'看到.*什么',
                r'有哪些.*商品',
                r'货架.*商品'
            ],
            'price_query': [
                r'多少钱',
                r'价格',
                r'这个.*多少钱',
                r'那个.*多少钱',
                r'价签'
            ],
            'text_on_object': [
                r'写了什么',
                r'上面.*写',
                r'瓶子上.*写',
                r'标签.*写',
                r'价签.*写'
            ],
            'hand_item': [
                r'手里.*什么',
                r'拿着.*什么',
                r'手.*拿'
            ],
            'front_items': [
                r'前面.*什么',
                r'前方.*什么',
                r'前面.*有'
            ],
            'find_item': [
                r'找.*在哪里',
                r'.*在哪里',
                r'哪里有.*',
                r'位置'
            ],
            'center_item': [
                r'这个.*什么',
                r'中间.*什么',
                r'中心.*什么'
            ]
        }
    
    def recognize_intent(self, question: str) -> str:
        """
        识别用户意图
        Args:
            question: 用户问题
        Returns:
            意图类型
        """
        question = question.strip()
        
        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if re.search(pattern, question, re.IGNORECASE):
                    return intent
        
        return 'general'  # 默认通用意图
    
    def generate_answer(self, question: str, vision_result: Dict, 
                       context_history: List[Dict] = None,
                       vision_service=None, current_frame=None) -> str:
        """
        生成回答
        Args:
            question: 用户问题
            vision_result: 视觉分析结果
            context_history: 上下文历史（可选）
        Returns:
            生成的回答文本
        """
        if context_history is None:
            context_history = []
        
        intent = self.recognize_intent(question)
        
        if 'error' in vision_result:
            return f"抱歉，视觉分析出现错误：{vision_result['error']}"
        
        ocr_results = vision_result.get('ocr_results', [])
        yolo_results = vision_result.get('yolo_results', [])
        
        # 根据意图生成回答
        if intent == 'current_items':
            return self._answer_current_items(ocr_results, yolo_results)
        elif intent == 'price_query':
            return self._answer_price_query(question, ocr_results, yolo_results)
        elif intent == 'text_on_object':
            return self._answer_text_on_object(question, ocr_results, yolo_results, 
                                             vision_service=vision_service, current_frame=current_frame)
        elif intent == 'hand_item':
            return self._answer_hand_item(ocr_results, yolo_results)
        elif intent == 'front_items':
            return self._answer_front_items(ocr_results, yolo_results)
        elif intent == 'find_item':
            return self._answer_find_item(question, ocr_results, yolo_results)
        elif intent == 'center_item':
            return self._answer_center_item(ocr_results, yolo_results)
        else:
            return self._answer_general(question, ocr_results, yolo_results)
    
    def _answer_current_items(self, ocr_results: List[Dict], yolo_results: List[Dict]) -> str:
        """回答当前画面有什么商品"""
        if not ocr_results and not yolo_results:
            return "当前画面中未识别到任何商品或文字信息。"
        
        answer_parts = []
        
        # 按距离和方位组织结果
        items_by_direction = {}
        
        # 处理OCR结果（优先）
        for ocr_item in ocr_results:
            text = ocr_item.get('text', '')
            direction = ocr_item.get('direction', '未知位置')
            
            if direction not in items_by_direction:
                items_by_direction[direction] = {'ocr': [], 'yolo': []}
            
            # 尝试提取商品名称和价格
            price_match = re.search(r'[\d.]+[元块]', text)
            if price_match:
                price = price_match.group()
                # 提取商品名称（价格前的文字）
                name = text[:price_match.start()].strip()
                if name:
                    items_by_direction[direction]['ocr'].append(f"{name}（价签显示{price}）")
                else:
                    items_by_direction[direction]['ocr'].append(f"商品（价签显示{price}）")
            else:
                items_by_direction[direction]['ocr'].append(text)
        
        # 处理YOLO结果
        for yolo_item in yolo_results:
            class_name = yolo_item.get('class', '')
            direction = yolo_item.get('direction', '未知位置')
            
            if direction not in items_by_direction:
                items_by_direction[direction] = {'ocr': [], 'yolo': []}
            
            items_by_direction[direction]['yolo'].append(class_name)
        
        # 生成回答
        total_items = len(ocr_results) + len(yolo_results)
        answer_parts.append(f"当前画面中识别到{total_items}种商品/物品，分别是：")
        
        item_list = []
        item_num = 1
        
        for direction, items in items_by_direction.items():
            for ocr_text in items['ocr']:
                item_list.append(f"{item_num}. {direction}：{ocr_text}")
                item_num += 1
            
            for yolo_class in items['yolo']:
                # 检查是否已有OCR结果覆盖
                if not any(yolo_class in ocr for ocr in items['ocr']):
                    item_list.append(f"{item_num}. {direction}：{yolo_class}（未识别到价签）")
                    item_num += 1
        
        if item_list:
            answer_parts.append("\n".join(item_list))
        else:
            answer_parts.append("未识别到具体商品信息。")
        
        return "\n".join(answer_parts)
    
    def _answer_price_query(self, question: str, ocr_results: List[Dict], 
                           yolo_results: List[Dict]) -> str:
        """回答价格查询"""
        # 优先查找中心区域的OCR结果
        center_ocr = []
        for item in ocr_results:
            direction = item.get('direction', '')
            if direction and isinstance(direction, str) and ('中心' in direction or direction.find('中心') >= 0):
                center_ocr.append(item)
            elif item.get('distance', float('inf')) < 100:
                center_ocr.append(item)
        
        if center_ocr:
            for ocr_item in center_ocr:
                text = ocr_item.get('text', '')
                price_match = re.search(r'[\d.]+[元块]', text)
                if price_match:
                    price = price_match.group()
                    return f"OCR识别到当前聚焦商品的价签为{price}。"
        
        # 查找所有OCR结果中的价格
        for ocr_item in ocr_results:
            text = ocr_item.get('text', '')
            price_match = re.search(r'[\d.]+[元块]', text)
            if price_match:
                price = price_match.group()
                direction = ocr_item.get('direction', '')
                return f"{direction}的商品价签显示{price}。"
        
        return "未识别到价格信息，请将商品价签对准摄像头。"
    
    def _answer_text_on_object(self, question: str, ocr_results: List[Dict], 
                              yolo_results: List[Dict]) -> str:
        """回答物体上的文字"""
        # 从问题中提取物体名称（如"Bottle上写了什么" -> "bottle"）
        question_lower = question.lower()
        object_name = None
        
        # 尝试从问题中提取物体名称
        # 匹配模式：如 "bottle上写了什么"、"瓶子上写了什么"、"这个上面写了什么"
        for yolo_item in yolo_results:
            class_name = yolo_item.get('class', '').lower()
            if class_name and class_name in question_lower:
                object_name = class_name
                break
        
        # 如果找到了物体名称，查找对应的YOLO检测结果
        if object_name and yolo_results:
            matching_yolo = [item for item in yolo_results 
                           if item.get('class', '').lower() == object_name]
            
            if matching_yolo:
                target_item = matching_yolo[0]  # 取第一个匹配的
                bbox = target_item.get('bbox', [])
                
                if len(bbox) == 4:
                    # 获取物体的bbox坐标
                    x1, y1, x2, y2 = bbox
                    
                    # 在该bbox区域内查找OCR文字
                    texts_in_bbox = []
                    for ocr_item in ocr_results:
                        location = ocr_item.get('location', {})
                        if location:
                            ocr_left = location.get('left', 0)
                            ocr_top = location.get('top', 0)
                            ocr_right = ocr_left + location.get('width', 0)
                            ocr_bottom = ocr_top + location.get('height', 0)
                            
                            # 检查OCR文字是否在物体bbox内（允许一定误差）
                            ocr_center_x = (ocr_left + ocr_right) / 2
                            ocr_center_y = (ocr_top + ocr_bottom) / 2
                            
                            # 如果OCR中心点在bbox内，或者OCR区域与bbox有重叠
                            if (x1 <= ocr_center_x <= x2 and y1 <= ocr_center_y <= y2) or \
                               (ocr_left < x2 and ocr_right > x1 and ocr_top < y2 and ocr_bottom > y1):
                                text = ocr_item.get('text', '')
                                if text:
                                    texts_in_bbox.append(text)
                    
                    if texts_in_bbox:
                        combined_text = "，".join(texts_in_bbox)
                        return f"{target_item.get('class', '物品')}上写着{combined_text}。"
                    else:
                        return f"在{target_item.get('class', '物品')}上未识别到文字信息。"
        
        # 如果没有找到特定物体，查找中心区域的物体
        center_yolo = []
        for item in yolo_results:
            direction = item.get('direction', '')
            if direction and isinstance(direction, str) and ('中心' in direction or direction.find('中心') >= 0):
                center_yolo.append(item)
            elif item.get('distance', float('inf')) < 150:
                center_yolo.append(item)
        
        if center_yolo and ocr_results:
            yolo_class = center_yolo[0].get('class', '物品')
            bbox = center_yolo[0].get('bbox', [])
            
            if len(bbox) == 4:
                x1, y1, x2, y2 = bbox
                texts_in_bbox = []
                for ocr_item in ocr_results:
                    location = ocr_item.get('location', {})
                    if location:
                        ocr_left = location.get('left', 0)
                        ocr_top = location.get('top', 0)
                        ocr_right = ocr_left + location.get('width', 0)
                        ocr_bottom = ocr_top + location.get('height', 0)
                        
                        ocr_center_x = (ocr_left + ocr_right) / 2
                        ocr_center_y = (ocr_top + ocr_bottom) / 2
                        
                        if (x1 <= ocr_center_x <= x2 and y1 <= ocr_center_y <= y2) or \
                           (ocr_left < x2 and ocr_right > x1 and ocr_top < y2 and ocr_bottom > y1):
                            text = ocr_item.get('text', '')
                            if text:
                                texts_in_bbox.append(text)
                
                if texts_in_bbox:
                    combined_text = "，".join(texts_in_bbox)
                    return f"{yolo_class}上写着{combined_text}。"
        
        # 如果都没有，返回中心区域的OCR结果
        center_ocr = []
        for item in ocr_results:
            direction = item.get('direction', '')
            if direction and isinstance(direction, str) and ('中心' in direction or direction.find('中心') >= 0):
                center_ocr.append(item)
            elif item.get('distance', float('inf')) < 100:
                center_ocr.append(item)
        
        if center_ocr:
            texts = [item.get('text', '') for item in center_ocr if item.get('text')]
            if texts:
                combined_text = "，".join(texts)
                return f"识别到的文字内容：{combined_text}。"
        
        return "未识别到文字信息。"
    
    def _answer_hand_item(self, ocr_results: List[Dict], yolo_results: List[Dict]) -> str:
        """回答手里拿的是什么"""
        # 查找中心区域（假设手里拿的物品在画面中心）
        center_yolo = []
        for item in yolo_results:
            direction = item.get('direction', '')
            if direction and isinstance(direction, str) and ('中心' in direction or direction.find('中心') >= 0):
                center_yolo.append(item)
            elif item.get('distance', float('inf')) < 100:
                center_yolo.append(item)
        
        center_ocr = []
        for item in ocr_results:
            direction = item.get('direction', '')
            if direction and isinstance(direction, str) and ('中心' in direction or direction.find('中心') >= 0):
                center_ocr.append(item)
            elif item.get('distance', float('inf')) < 100:
                center_ocr.append(item)
        
        if center_yolo:
            item_class = center_yolo[0].get('class', '物品')
            # 查找价格信息
            if center_ocr:
                for ocr_item in center_ocr:
                    text = ocr_item.get('text', '')
                    price_match = re.search(r'[\d.]+[元块]', text)
                    if price_match:
                        price = price_match.group()
                        return f"你手里的是{item_class}，价签显示{price}。"
            
            return f"你手里的是{item_class}。"
        
        return "未识别到手中物品，请将物品对准画面中心。"
    
    def _answer_front_items(self, ocr_results: List[Dict], yolo_results: List[Dict]) -> str:
        """回答前面有什么"""
        # 按左右分区组织结果
        left_items = []
        center_items = []
        right_items = []
        
        # 处理OCR结果
        for ocr_item in ocr_results:
            direction = ocr_item.get('direction', '')
            text = ocr_item.get('text', '')
            
            if direction and isinstance(direction, str):
                if '左边' in direction:
                    left_items.append(text)
                elif '右边' in direction:
                    right_items.append(text)
                else:
                    center_items.append(text)
            else:
                center_items.append(text)
        
        # 处理YOLO结果
        for yolo_item in yolo_results:
            direction = yolo_item.get('direction', '')
            class_name = yolo_item.get('class', '')
            
            if direction and isinstance(direction, str):
                if '左边' in direction:
                    left_items.append(class_name)
                elif '右边' in direction:
                    right_items.append(class_name)
                else:
                    center_items.append(class_name)
            else:
                center_items.append(class_name)
        
        answer_parts = []
        if left_items:
            answer_parts.append(f"左边是{', '.join(left_items)}")
        if center_items:
            answer_parts.append(f"中间是{', '.join(center_items)}")
        if right_items:
            answer_parts.append(f"右边是{', '.join(right_items)}")
        
        if answer_parts:
            return "；".join(answer_parts) + "。"
        else:
            return "前方未识别到物品。"
    
    def _answer_find_item(self, question: str, ocr_results: List[Dict], 
                         yolo_results: List[Dict]) -> str:
        """回答查找物品位置"""
        # 从问题中提取要查找的物品名称
        item_keywords = []
        for yolo_item in yolo_results:
            item_keywords.append(yolo_item.get('class', ''))
        
        # 简单的关键词匹配
        question_lower = question.lower()
        found_items = []
        
        for keyword in item_keywords:
            if keyword in question_lower or question_lower in keyword:
                # 查找该物品的检测结果
                matching_yolo = [item for item in yolo_results 
                               if item.get('class', '') == keyword]
                if matching_yolo:
                    item = matching_yolo[0]
                    direction = item.get('direction', '未知位置')
                    found_items.append(f"{keyword}在{direction}")
        
        if found_items:
            return "，".join(found_items) + "。"
        else:
            return "当前帧未检测到该物品，建议移动摄像头继续搜索。"
    
    def _answer_center_item(self, ocr_results: List[Dict], yolo_results: List[Dict]) -> str:
        """回答中心物品"""
        center_yolo = []
        for item in yolo_results:
            direction = item.get('direction', '')
            if direction and isinstance(direction, str) and ('中心' in direction or direction.find('中心') >= 0):
                center_yolo.append(item)
            elif item.get('distance', float('inf')) < 100:
                center_yolo.append(item)
        
        center_ocr = []
        for item in ocr_results:
            direction = item.get('direction', '')
            if direction and isinstance(direction, str) and ('中心' in direction or direction.find('中心') >= 0):
                center_ocr.append(item)
            elif item.get('distance', float('inf')) < 100:
                center_ocr.append(item)
        
        if center_yolo:
            item_class = center_yolo[0].get('class', '物品')
            if center_ocr:
                texts = [item.get('text', '') for item in center_ocr if item.get('text')]
                if texts:
                    combined_text = "，".join(texts)
                    return f"这是{item_class}，上面写着{combined_text}。"
            return f"这是{item_class}。"
        
        return "画面中心未识别到物品。"
    
    def _answer_general(self, question: str, ocr_results: List[Dict], 
                       yolo_results: List[Dict]) -> str:
        """通用回答"""
        if not ocr_results and not yolo_results:
            return "当前画面中未识别到任何信息。"
        
        # 通用回答：根据检测结果生成简洁的回答
        answer_parts = []
        
        # 统计检测到的物品
        if yolo_results:
            item_count = len(yolo_results)
            if item_count > 0:
                # 按类别分组
                item_classes = {}
                for item in yolo_results:
                    class_name = item.get('class', '')
                    if class_name:
                        if class_name not in item_classes:
                            item_classes[class_name] = []
                        item_classes[class_name].append(item)
                
                # 生成描述
                if len(item_classes) == 1:
                    class_name = list(item_classes.keys())[0]
                    count = len(item_classes[class_name])
                    if count == 1:
                        answer_parts.append(f"检测到1个{class_name}")
                    else:
                        answer_parts.append(f"检测到{count}个{class_name}")
                else:
                    class_list = []
                    for class_name, items in item_classes.items():
                        count = len(items)
                        if count == 1:
                            class_list.append(f"1个{class_name}")
                        else:
                            class_list.append(f"{count}个{class_name}")
                    answer_parts.append(f"检测到{', '.join(class_list)}")
        
        # 如果有OCR结果，简要提及
        if ocr_results:
            text_count = len([item for item in ocr_results if item.get('text')])
            if text_count > 0:
                answer_parts.append(f"识别到{text_count}处文字信息")
        
        if answer_parts:
            return "；".join(answer_parts) + "。"
        else:
            return "当前画面中未识别到任何信息。"


