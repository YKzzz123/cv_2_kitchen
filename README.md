# 超市场景视觉问答系统

## 系统概述

这是一个基于OCR和YOLO的智能视觉问答系统，专为超市场景设计。系统支持实时摄像头分析和图片上传分析，通过语音交互回答用户关于商品、价格、位置等问题。

## 系统架构

```
test4/
├── frontend/              # 前端界面
│   └── index.html        # Web前端主界面
├── backend/              # 后端服务
│   ├── services/         # 核心服务层
│   │   ├── voice_service.py      # 语音处理服务（ASR+TTS）
│   │   ├── vision_service.py     # 视觉分析服务（OCR+YOLO）
│   │   └── qa_service.py         # 问答匹配服务
│   ├── utils/            # 工具模块
│   │   ├── context_manager.py    # 上下文管理器
│   │   └── frame_processor.py    # 帧处理器
│   └── app.py           # Flask API服务器
├── models/              # 模型文件
│   ├── yolov8s.pt      # YOLOv8s模型
│   ├── yolo11n.pt      # YOLOv11n模型
│   └── best.pt         # 自定义训练模型
└── requirements.txt     # Python依赖
```

## 核心功能

### 1. 语音交互模块
- 麦克风录音（Web Speech API）
- 系统语音回答（edge-tts）
- 问答历史显示

### 2. 媒体上传模块
- 图片上传（点击或拖拽）
- 上传进度显示

### 3. 状态显示模块
- 实时检测状态（运行中/暂停）
- 网络连接状态

### 4. 基础设置模块
- YOLO模型选择（yolov8s/yolo11n/best）
- 语音语速调整

### 5. 视觉分析服务
- OCR识别（百度OCR API，权重>YOLO）
- YOLO目标检测（实时检测商品、货架、障碍物等）
- 结果融合（距离和方位判断）

### 6. 问答匹配服务
- 意图识别（规则匹配）
- 自然语言回答生成
- 上下文窗口管理

## 安装和运行

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置OCR密钥

编辑 `backend/app.py`，修改以下配置：
```python
OCR_APP_ID = 'your_app_id'
OCR_API_KEY = 'your_api_key'
OCR_SECRET_KEY = 'your_secret_key'
```

### 3. 启动后端服务器

```bash
cd backend
python app.py
```

服务器将在 `http://localhost:5000` 启动

### 4. 打开前端界面

在浏览器中打开 `frontend/index.html`，或使用本地服务器：
```bash
# 使用Python简单HTTP服务器
cd frontend
python -m http.server 8000
```

然后访问 `http://localhost:8000`

## API接口说明

### 健康检查
- `GET /api/health` - 检查服务状态

### 语音服务
- `POST /api/voice/tts` - 文字转语音
  - Body: `{"text": "文字内容", "speed": 1.0}`

### 视觉分析
- `POST /api/vision/analyze_frame` - 分析当前帧
- `POST /api/vision/analyze_image` - 分析上传图片
- `POST /api/vision/base64_image` - 分析base64图片

### 问答服务
- `POST /api/qa/ask` - 提问
  - Body: `{"question": "用户问题"}`

### 实时检测
- `POST /api/realtime/start` - 启动实时检测
- `POST /api/realtime/stop` - 停止实时检测
- `GET /api/realtime/status` - 获取检测状态

### 设置
- `POST /api/settings/yolo_model` - 设置YOLO模型
  - Body: `{"model": "yolov8s"}` (yolov8s/yolo11n/best)
- `POST /api/settings/voice_speed` - 设置语音语速
  - Body: `{"speed": 1.0}`

### 上下文管理
- `GET /api/context/history` - 获取对话历史
- `POST /api/context/clear` - 清空上下文

## 使用示例

### 问答示例

1. **当前画面有什么**
   - 用户："当前货架上有哪些商品？"
   - 系统："当前画面中识别到3种商品，分别是：1. 近处的中间：农夫山泉矿泉水（价签显示5元/瓶）；2. 中距离的左边：康师傅红烧牛肉面（价签显示4.5元/桶）；3. 远处的右边：旺仔牛奶（未识别到价签）"

2. **价格查询**
   - 用户："这个商品多少钱？"
   - 系统："OCR识别到当前聚焦商品的价签为12.9元/盒"

3. **文字识别**
   - 用户："这个上面写了什么？"
   - 系统："瓶子上写着农夫山泉，价签显示5元/瓶"

4. **位置查找**
   - 用户："找一下纸巾在哪里？"
   - 系统："当前帧未检测到纸巾，建议移动摄像头继续搜索"

## 技术特点

1. **OCR优先策略**：OCR结果权重高于YOLO检测结果
2. **距离和方位判断**：自动计算检测目标的位置和距离
3. **结果融合**：智能融合OCR和YOLO结果，提供更准确的回答
4. **上下文管理**：维护对话历史，支持上下文相关的问答
5. **实时处理**：支持实时摄像头帧分析和图片上传分析

## 注意事项

1. 需要Chrome浏览器支持Web Speech API
2. 需要配置百度OCR API密钥
3. 需要摄像头权限（实时检测功能）
4. 首次运行需要下载Whisper模型（ASR功能）

## 开发说明

系统采用模块化设计，各服务独立，便于维护和扩展：

- `voice_service.py`: 语音处理，支持Whisper ASR和edge-tts TTS
- `vision_service.py`: 视觉分析，整合OCR和YOLO
- `qa_service.py`: 问答匹配，基于规则和视觉结果生成回答
- `context_manager.py`: 上下文管理，维护对话和帧分析历史
- `frame_processor.py`: 帧处理，摄像头采集和预处理

## 许可证

MIT License


