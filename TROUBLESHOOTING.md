# 故障排除指南

## 常见错误：404 Not Found

如果遇到 "The requested URL was not found on the server" 错误，请按以下步骤排查：

### 1. 检查服务器是否启动

**问题**：后端服务器未运行

**解决方法**：
```bash
# 检查服务器是否在运行
# 应该能看到类似以下输出：
# 服务初始化完成！
# Flask服务器启动信息：
#   地址: http://localhost:5000
```

**验证方法**：
- 在浏览器中访问：`http://localhost:5000/`
- 应该看到JSON格式的API信息
- 访问：`http://localhost:5000/api/health`
- 应该看到服务状态信息

### 2. 检查端口是否被占用

**问题**：5000端口被其他程序占用

**解决方法**：
```bash
# Windows: 查看端口占用
netstat -ano | findstr :5000

# Linux/Mac: 查看端口占用
lsof -i :5000

# 如果端口被占用，可以：
# 1. 关闭占用端口的程序
# 2. 或者修改 app.py 中的端口号
```

### 3. 检查API地址配置

**问题**：前端配置的API地址不正确

**解决方法**：
1. 打开 `frontend/index.html`
2. 找到这一行：
   ```javascript
   const API_BASE_URL = 'http://localhost:5000/api';
   ```
3. 确保地址和端口与后端服务器一致

### 4. 检查CORS设置

**问题**：跨域请求被阻止

**解决方法**：
- 确保 `backend/app.py` 中有：
  ```python
  from flask_cors import CORS
  CORS(app)
  ```

### 5. 检查路由路径

**问题**：请求的URL路径不正确

**正确的API路径**：
- 根路径：`http://localhost:5000/`
- 健康检查：`http://localhost:5000/api/health`
- 问答接口：`http://localhost:5000/api/qa/ask`
- 图片分析：`http://localhost:5000/api/vision/analyze_image`
- 实时检测：`http://localhost:5000/api/realtime/start`

### 6. 检查服务初始化

**问题**：服务初始化失败导致路由不可用

**解决方法**：
1. 查看后端控制台输出
2. 检查是否有初始化错误
3. 常见问题：
   - OCR密钥未配置
   - 模型文件路径错误
   - 依赖包未安装

### 7. 使用浏览器开发者工具调试

**步骤**：
1. 按 F12 打开开发者工具
2. 切换到 "Network"（网络）标签
3. 查看失败的请求
4. 检查：
   - 请求URL是否正确
   - 请求方法（GET/POST）是否正确
   - 响应状态码和错误信息

### 8. 测试API连接

**使用curl测试**：
```bash
# 测试健康检查
curl http://localhost:5000/api/health

# 测试根路径
curl http://localhost:5000/

# 测试问答接口
curl -X POST http://localhost:5000/api/qa/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"测试"}'
```

### 9. 检查防火墙设置

**问题**：防火墙阻止了连接

**解决方法**：
- Windows: 允许Python通过防火墙
- Linux: 检查iptables设置
- Mac: 检查系统偏好设置中的防火墙

### 10. 重新启动服务器

如果以上方法都不行，尝试：
1. 完全关闭后端服务器（Ctrl+C）
2. 重新运行 `start_server.bat` 或 `start_server.sh`
3. 查看完整的启动日志
4. 确认所有服务都初始化成功

## 其他常见问题

### 问题：摄像头无法打开
- 检查摄像头是否被其他程序占用
- 检查系统摄像头权限
- 尝试修改 `frame_processor.py` 中的摄像头索引

### 问题：OCR识别失败
- 检查OCR API密钥是否正确
- 检查网络连接
- 查看后端日志了解详细错误

### 问题：模型加载失败
- 确认模型文件存在于test4目录
- 检查模型文件是否完整
- 查看后端日志了解详细错误

### 问题：前端无法连接后端
- 确认后端服务器正在运行
- 检查API地址配置
- 检查浏览器控制台错误信息

## 获取帮助

如果问题仍未解决：
1. 查看后端控制台的完整错误信息
2. 查看浏览器控制台（F12）的错误信息
3. 检查 `README.md` 和 `CONFIG.md` 文档
4. 确认所有依赖都已正确安装


