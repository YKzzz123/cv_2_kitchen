# 配置说明

## 1. OCR配置

编辑 `backend/app.py`，修改以下配置：

```python
OCR_APP_ID = 'your_app_id'
OCR_API_KEY = 'your_api_key'
OCR_SECRET_KEY = 'your_secret_key'
```

获取百度OCR API密钥：
1. 访问 https://cloud.baidu.com/
2. 注册/登录账号
3. 创建应用，选择"文字识别"服务
4. 获取 App ID、API Key 和 Secret Key

## 2. 前端API地址配置

编辑 `frontend/index.html`，修改API地址（如果需要）：

```javascript
const API_BASE_URL = 'http://localhost:5000/api';
```

如果后端运行在其他地址或端口，请相应修改。

## 3. 模型文件位置

确保以下模型文件位于 `test4/` 目录下：
- `yolov8s.pt` - YOLOv8s模型
- `yolo11n.pt` - YOLOv11n模型  
- `best.pt` - 自定义训练模型

## 4. 摄像头配置

系统会自动检测可用的摄像头（索引0或1）。如果需要使用其他摄像头，编辑 `backend/utils/frame_processor.py`：

```python
frame_processor = FrameProcessor(camera_index=0)  # 修改为你的摄像头索引
```

## 5. 依赖安装

确保已安装所有依赖：

```bash
pip install -r requirements.txt
```

注意：首次运行Whisper ASR功能时，会自动下载模型文件（约500MB-1GB）。

## 6. 浏览器要求

- 推荐使用 Chrome 浏览器
- 需要允许麦克风权限（语音识别功能）
- 需要允许摄像头权限（实时检测功能）

## 7. 运行步骤

1. 安装依赖：`pip install -r requirements.txt`
2. 配置OCR密钥（编辑 `backend/app.py`）
3. 启动后端：运行 `start_server.bat`（Windows）或 `start_server.sh`（Linux/Mac）
4. 打开前端：在浏览器中打开 `frontend/index.html`

## 8. 常见问题

### 问题1：无法连接服务器
- 检查后端是否已启动
- 检查防火墙设置
- 确认API地址配置正确

### 问题2：摄像头无法打开
- 检查摄像头是否被其他程序占用
- 尝试修改摄像头索引
- 检查系统摄像头权限

### 问题3：OCR识别失败
- 检查OCR API密钥是否正确
- 检查网络连接
- 查看后端日志了解详细错误信息

### 问题4：YOLO模型加载失败
- 确认模型文件存在于test4目录
- 检查模型文件是否完整
- 查看后端日志了解详细错误信息


