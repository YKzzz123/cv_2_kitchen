"""
Flask后端API服务器
整合所有服务，提供HTTP接口
"""
from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
import cv2
import numpy as np
import base64
import os
import tempfile
import logging
from typing import Dict, Optional

from services.voice_service import VoiceService
from services.vision_service import VisionService
from services.qa_service import QAService
from utils.context_manager import ContextManager
from utils.frame_processor import FrameProcessor

# 禁用Werkzeug的请求日志
log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

# 获取项目根目录（test4目录）
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, 'frontend')

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='')
CORS(app)  # 允许跨域请求

# 全局服务实例
voice_service: Optional[VoiceService] = None
vision_service: Optional[VisionService] = None
qa_service: Optional[QAService] = None
context_manager: Optional[ContextManager] = None
frame_processor: Optional[FrameProcessor] = None

# 配置
OCR_APP_ID = '89538cf575ab4e58b4169b206ec654f9'
OCR_API_KEY = 'Y40nvrTYOUrPHxKHlNKy1uvV'
OCR_SECRET_KEY = 'kDCBCSVusEawCChMk9irjHZ8GvTvAZns'
DEFAULT_YOLO_MODEL = 'yolov8s.pt'

# 实时检测状态
realtime_detection_running = False
current_frame_result: Optional[Dict] = None


def initialize_services():
    """初始化所有服务"""
    global voice_service, vision_service, qa_service, context_manager, frame_processor
    
    try:
        # 初始化语音服务
        print("正在初始化语音服务...")
        voice_service = VoiceService()
        print("✓ 语音服务初始化成功")
    except Exception as e:
        print(f"✗ 语音服务初始化失败: {e}")
        voice_service = None
    
    try:
        # 初始化视觉服务
        print("正在初始化视觉服务...")
        # 获取项目根目录（test4目录）
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(current_dir)  # 回到test4目录
        model_path = os.path.join(project_root, DEFAULT_YOLO_MODEL)
        
        # 如果模型文件不存在，尝试其他路径
        if not os.path.exists(model_path):
            model_path = os.path.join(current_dir, '..', DEFAULT_YOLO_MODEL)
            model_path = os.path.abspath(model_path)
        
        print(f"  使用模型路径: {model_path}")
        vision_service = VisionService(
            ocr_app_id=OCR_APP_ID,
            ocr_api_key=OCR_API_KEY,
            ocr_secret_key=OCR_SECRET_KEY,
            yolo_model_path=model_path
        )
        print("✓ 视觉服务初始化成功")
    except Exception as e:
        print(f"✗ 视觉服务初始化失败: {e}")
        print("  提示: 请检查OCR密钥配置和模型文件路径")
        vision_service = None
    
    try:
        # 初始化问答服务
        print("正在初始化问答服务...")
        qa_service = QAService()
        print("✓ 问答服务初始化成功")
    except Exception as e:
        print(f"✗ 问答服务初始化失败: {e}")
        qa_service = None
    
    try:
        # 初始化上下文管理器
        print("正在初始化上下文管理器...")
        context_manager = ContextManager(max_history=50)
        print("✓ 上下文管理器初始化成功")
    except Exception as e:
        print(f"✗ 上下文管理器初始化失败: {e}")
        context_manager = None
    
    try:
        # 初始化帧处理器
        print("正在初始化帧处理器...")
        frame_processor = FrameProcessor(camera_index=0)
        if frame_processor.initialize_camera():
            print("✓ 帧处理器初始化成功（摄像头已连接）")
        else:
            print("⚠ 帧处理器初始化完成（摄像头未连接，实时检测功能将不可用）")
    except Exception as e:
        print(f"✗ 帧处理器初始化失败: {e}")
        frame_processor = None


@app.route('/', methods=['GET'])
def index():
    """根路由 - 返回前端页面"""
    try:
        index_path = os.path.join(FRONTEND_DIR, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(FRONTEND_DIR, 'index.html')
        else:
            # 如果找不到前端文件，返回API信息
            return jsonify({
                'message': '超市场景视觉问答系统 API',
                'version': '1.0.0',
                'note': '前端文件未找到，请检查 frontend/index.html 是否存在',
                'endpoints': {
                    'health': '/api/health',
                    'voice_tts': '/api/voice/tts',
                    'analyze_frame': '/api/vision/analyze_frame',
                    'analyze_image': '/api/vision/analyze_image',
                    'ask_question': '/api/qa/ask',
                    'realtime_start': '/api/realtime/start',
                    'realtime_stop': '/api/realtime/stop',
                    'realtime_status': '/api/realtime/status'
                }
            })
    except Exception as e:
        return jsonify({
            'error': '无法加载前端页面',
            'message': str(e)
        }), 500


@app.route('/api', methods=['GET'])
def api_info():
    """API信息路由"""
    return jsonify({
        'message': '超市场景视觉问答系统 API',
        'version': '1.0.0',
        'endpoints': {
            'health': '/api/health',
            'voice_tts': '/api/voice/tts',
            'analyze_frame': '/api/vision/analyze_frame',
            'analyze_image': '/api/vision/analyze_image',
            'ask_question': '/api/qa/ask',
            'realtime_start': '/api/realtime/start',
            'realtime_stop': '/api/realtime/stop',
            'realtime_status': '/api/realtime/status'
        }
    })


@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查接口"""
    services_status = {
        'voice': voice_service is not None,
        'vision': vision_service is not None,
        'qa': qa_service is not None,
        'camera': frame_processor.is_camera_available() if frame_processor else False,
        'context': context_manager is not None
    }
    
    all_ok = all([
        voice_service is not None,
        vision_service is not None,
        qa_service is not None,
        context_manager is not None
    ])
    
    return jsonify({
        'status': 'ok' if all_ok else 'partial',
        'services': services_status,
        'message': '所有核心服务正常' if all_ok else '部分服务未初始化，请检查日志'
    })


@app.route('/api/voice/tts', methods=['POST'])
def text_to_speech():
    """文字转语音接口"""
    try:
        data = request.json
        text = data.get('text', '')
        speed = data.get('speed', 1.0)
        
        if not text:
            return jsonify({'error': '缺少text参数'}), 400
        
        # 设置语速
        voice_service.set_voice_speed(speed)
        
        # 生成语音
        audio_data = voice_service.text_to_speech(text)
        
        if not audio_data:
            return jsonify({'error': 'TTS生成失败'}), 500
        
        # 保存到临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as tmp_file:
            tmp_file.write(audio_data)
            tmp_path = tmp_file.name
        
        return send_file(tmp_path, mimetype='audio/mpeg', as_attachment=True, 
                        download_name='speech.mp3')
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/vision/analyze_frame', methods=['POST'])
def analyze_frame():
    """分析当前帧接口"""
    try:
        global current_frame_result
        
        if vision_service is None:
            return jsonify({'error': '视觉服务未初始化'}), 500
        
        if context_manager is None:
            return jsonify({'error': '上下文管理器未初始化'}), 500
        
        # 检查是否有前端传来的帧数据
        frame = None
        if request.json and request.json.get('frame_data'):
            # 从前端传来的base64数据解码
            frame_data = base64.b64decode(request.json['frame_data'])
            nparr = np.frombuffer(frame_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # 如果没有前端数据，使用后端摄像头
        if frame is None:
            if frame_processor is None or not frame_processor.is_camera_available():
                return jsonify({'error': '摄像头不可用'}), 400
            
            frame = frame_processor.capture_frame()
            if frame is None:
                return jsonify({'error': '无法捕获帧'}), 500
        
        # 获取conf和iou参数
        conf = request.json.get('conf', 0.25) if request.json else 0.25
        iou = request.json.get('iou', 0.45) if request.json else 0.45
        
        # 分析帧
        result = vision_service.analyze_frame(frame, conf_threshold=conf, iou_threshold=iou)
        current_frame_result = result
        
        # 生成带标注的图像
        detection_image = vision_service.get_annotated_image_base64(
            frame, 
            result.get('ocr_results', []), 
            result.get('yolo_results', [])
        )
        
        # 更新上下文管理器
        context_manager.set_current_frame_result(result)
        
        return jsonify({
            'success': True,
            'result': result,
            'detection_image': detection_image
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/vision/analyze_image', methods=['POST'])
def analyze_image():
    """分析上传的图片接口"""
    try:
        if vision_service is None:
            return jsonify({'error': '视觉服务未初始化'}), 500
        
        if context_manager is None:
            return jsonify({'error': '上下文管理器未初始化'}), 500
        
        if 'image' not in request.files:
            return jsonify({'error': '缺少image文件'}), 400
        
        # 输出关键调用信息
        print(f"[视觉分析] 图片上传分析")
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': '文件名为空'}), 400
        
        # 保存临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp_file:
            file.save(tmp_file.name)
            tmp_path = tmp_file.name
        
        try:
            # 读取图片
            image = cv2.imread(tmp_path)
            if image is None:
                return jsonify({'error': '无法读取图片文件'}), 400
            
            # 获取conf和iou参数（如果有）
            conf = request.form.get('conf', 0.25, type=float)
            iou = request.form.get('iou', 0.45, type=float)
            
            # 分析图片（使用指定的conf和iou）
            result = vision_service.analyze_frame(image, conf_threshold=conf, iou_threshold=iou)
            
            if 'error' in result:
                return jsonify({'error': result['error']}), 500
            
            # 生成带标注的图像
            detection_image = vision_service.get_annotated_image_base64(
                image,
                result.get('ocr_results', []),
                result.get('yolo_results', [])
            )
            
            # 更新上下文管理器
            context_manager.set_current_frame_result(result)
            
            # 输出关键调用信息
            ocr_count = len(result.get('ocr_results', []))
            yolo_count = len(result.get('yolo_results', []))
            print(f"[视觉分析] 完成 - OCR: {ocr_count}项, YOLO: {yolo_count}项")
            
            return jsonify({
                'success': True,
                'result': result,
                'detection_image': detection_image
            })
        finally:
            # 清理临时文件
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/vision/base64_image', methods=['POST'])
def analyze_base64_image():
    """分析base64编码的图片接口"""
    try:
        if vision_service is None:
            return jsonify({'error': '视觉服务未初始化'}), 500
        
        if context_manager is None:
            return jsonify({'error': '上下文管理器未初始化'}), 500
        
        data = request.json
        image_base64 = data.get('image', '')
        
        if not image_base64:
            return jsonify({'error': '缺少image参数'}), 400
        
        # 解码base64图片
        image_data = base64.b64decode(image_base64.split(',')[-1])
        nparr = np.frombuffer(image_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return jsonify({'error': '无法解码图片'}), 400
        
        # 分析帧
        result = vision_service.analyze_frame(frame)
        
        # 更新上下文管理器
        context_manager.set_current_frame_result(result)
        
        return jsonify({
            'success': True,
            'result': result
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/qa/ask', methods=['POST'])
def ask_question():
    """问答接口"""
    try:
        if qa_service is None:
            return jsonify({'error': '问答服务未初始化'}), 500
        
        if context_manager is None:
            return jsonify({'error': '上下文管理器未初始化'}), 500
        
        data = request.json
        question = data.get('question', '')
        
        if not question:
            return jsonify({'error': '缺少question参数'}), 400
        
        # 输出关键调用信息
        print(f"[问答] 用户提问: {question}")
        
        # 获取当前帧分析结果
        frame_result = context_manager.get_current_frame_result()
        current_frame = None
        
        if frame_result is None:
            # 如果没有当前帧结果，尝试捕获一帧
            if vision_service and frame_processor and frame_processor.is_camera_available():
                current_frame = frame_processor.capture_frame()
                if current_frame is not None:
                    frame_result = vision_service.analyze_frame(current_frame)
                    context_manager.set_current_frame_result(frame_result)
        
        if frame_result is None:
            return jsonify({
                'answer': '抱歉，当前没有可用的视觉分析结果，请先上传图片或启动实时检测。'
            })
        
        # 如果没有当前帧，尝试重新捕获（用于生成检测结果图）
        if current_frame is None and frame_processor and frame_processor.is_camera_available():
            current_frame = frame_processor.capture_frame()
        
        # 获取上下文历史
        recent_conversations = context_manager.get_recent_conversations(count=5)
        
        # 生成回答（传递vision_service和current_frame以便在需要时进行额外的OCR识别）
        answer = qa_service.generate_answer(question, frame_result, recent_conversations,
                                            vision_service=vision_service, current_frame=current_frame)
        
        # 生成检测结果图（如果有当前帧）
        detection_image = None
        if vision_service and current_frame is not None:
            detection_image = vision_service.get_annotated_image_base64(
                current_frame,
                frame_result.get('ocr_results', []),
                frame_result.get('yolo_results', [])
            )
        
        # 保存对话记录
        context_manager.add_conversation(question, answer, frame_result)
        
        # 输出关键调用信息
        print(f"[问答] 系统回答: {answer[:50]}..." if len(answer) > 50 else f"[问答] 系统回答: {answer}")
        
        return jsonify({
            'answer': answer,
            'question': question,
            'detection_image': detection_image,
            'ocr_results': frame_result.get('ocr_results', []),
            'yolo_results': frame_result.get('yolo_results', [])
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/realtime/start', methods=['POST'])
def start_realtime_detection():
    """启动实时检测"""
    try:
        global realtime_detection_running
        
        if frame_processor is None:
            return jsonify({'error': '帧处理器未初始化'}), 400
        
        if not frame_processor.is_camera_available():
            if not frame_processor.initialize_camera():
                return jsonify({'error': '无法初始化摄像头'}), 500
        
        realtime_detection_running = True
        print("[实时检测] 已启动")
        
        return jsonify({
            'success': True,
            'message': '实时检测已启动'
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/realtime/stop', methods=['POST'])
def stop_realtime_detection():
    """停止实时检测"""
    try:
        global realtime_detection_running
        realtime_detection_running = False
        print("[实时检测] 已停止")
        
        return jsonify({
            'success': True,
            'message': '实时检测已停止'
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/realtime/status', methods=['GET'])
def get_realtime_status():
    """获取实时检测状态"""
    return jsonify({
        'running': realtime_detection_running,
        'camera_available': frame_processor.is_camera_available() if frame_processor else False
    })


@app.route('/api/settings/yolo_model', methods=['POST'])
def set_yolo_model():
    """设置YOLO模型"""
    try:
        data = request.json
        model_name = data.get('model', 'yolov8s')
        
        if vision_service:
            vision_service.set_yolo_model(model_name)
            return jsonify({
                'success': True,
                'model': model_name
            })
        else:
            return jsonify({'error': '视觉服务未初始化'}), 500
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/settings/voice_speed', methods=['POST'])
def set_voice_speed():
    """设置语音语速"""
    try:
        data = request.json
        speed = float(data.get('speed', 1.0))
        
        if voice_service:
            voice_service.set_voice_speed(speed)
            return jsonify({
                'success': True,
                'speed': speed
            })
        else:
            return jsonify({'error': '语音服务未初始化'}), 500
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/settings/conf', methods=['POST'])
def set_conf():
    """设置置信度阈值"""
    try:
        data = request.json
        conf = float(data.get('conf', 0.25))
        
        # 置信度阈值会保存在前端，每次分析时传递
        return jsonify({
            'success': True,
            'conf': conf
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/settings/iou', methods=['POST'])
def set_iou():
    """设置IOU阈值"""
    try:
        data = request.json
        iou = float(data.get('iou', 0.45))
        
        # IOU阈值会保存在前端，每次分析时传递
        return jsonify({
            'success': True,
            'iou': iou
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/context/history', methods=['GET'])
def get_conversation_history():
    """获取对话历史"""
    try:
        count = request.args.get('count', 10, type=int)
        conversations = context_manager.get_recent_conversations(count=count)
        
        return jsonify({
            'conversations': conversations
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/context/clear', methods=['POST'])
def clear_context():
    """清空上下文"""
    try:
        context_manager.clear_history()
        return jsonify({'success': True})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    """404错误处理"""
    return jsonify({
        'error': 'Not Found',
        'message': '请求的URL不存在',
        'available_endpoints': [
            '/',
            '/api/health',
            '/api/voice/tts',
            '/api/vision/analyze_frame',
            '/api/vision/analyze_image',
            '/api/qa/ask',
            '/api/realtime/start',
            '/api/realtime/stop',
            '/api/realtime/status'
        ]
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """500错误处理"""
    return jsonify({
        'error': 'Internal Server Error',
        'message': str(error) if app.debug else '服务器内部错误'
    }), 500


if __name__ == '__main__':
    print("=" * 60)
    print("正在初始化服务...")
    print("=" * 60)
    
    try:
        initialize_services()
        print("\n服务初始化完成！")
        print("=" * 60)
        print("Flask服务器启动信息：")
        print(f"  🌐 前端界面: http://localhost:5000/")
        print(f"  📡 API地址: http://localhost:5000/api")
        print(f"  ❤️  健康检查: http://localhost:5000/api/health")
        print("=" * 60)
        print("\n💡 提示：")
        print("   - 在浏览器中访问 http://localhost:5000/ 即可使用系统")
        print("   - 无需单独打开 index.html 文件")
        print("=" * 60)
        print("\n启动服务器...\n")
        
        # 禁用Flask的默认日志输出和启动横幅
        import sys
        import werkzeug.serving
        
        # 禁用Werkzeug的请求日志
        werkzeug.serving.WSGIRequestHandler.log_request = lambda *args, **kwargs: None
        
        # 禁用Flask的启动横幅
        try:
            cli = sys.modules.get('flask.cli')
            if cli:
                cli.show_server_banner = lambda *x: None
        except:
            pass
        
        app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)
    except Exception as e:
        print(f"\n错误: 服务初始化失败")
        print(f"详情: {str(e)}")
        import traceback
        traceback.print_exc()

