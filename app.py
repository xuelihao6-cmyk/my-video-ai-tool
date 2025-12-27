import streamlit as st
import cv2
import tempfile
import os
import requests
import base64
from scenedetect import VideoManager, SceneManager
from scenedetect.detectors import ContentDetector

# =================配置区域=================
# 这里配置你的 Nano Banana (或相关API) 的连接信息
API_URL = "https://api.nano-banana.com/v1/image-to-prompt"  # 示例地址，请替换为真实地址
API_KEY = "YOUR_API_KEY_HERE" # 如果需要API Key的话

def call_nano_banana_service(image_frame):
    """
    调用 Nano Banana 服务将图片转换为提示词。
    这里模拟了一个API调用过程。
    """
    try:
        # 1. 将 OpenCV 图像转换为字节流
        _, buffer = cv2.imencode('.jpg', image_frame)
        jpg_as_text = base64.b64encode(buffer).decode('utf-8')

        # 2. 构造请求 (根据实际 Nano Banana 的文档调整格式)
        payload = {
            "image": jpg_as_text,
            "model": "clip-interrogator-v1" # 假设的模型名称
        }
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }

        # --- 真实调用逻辑 (取消注释并根据文档修改) ---
        # response = requests.post(API_URL, json=payload, headers=headers)
        # if response.status_code == 200:
        #     return response.json().get("prompt", "未获取到提示词")
        # else:
        #     return f"API调用失败: {response.status_code}"
        
        # --- 模拟返回 (如果没有真实API，暂时用这个测试) ---
        return "这是一个模拟的AI提示词：高质量，动漫风格，杰作，一个年轻人在阳光下奔跑，新海诚风格，光影效果，8k分辨率。"

    except Exception as e:
        return f"处理出错: {str(e)}"

def extract_scenes(video_path):
    """
    智能检测视频中的镜头切换，并提取每个镜头的关键帧
    """
    video_manager = VideoManager([video_path])
    scene_manager = SceneManager()
    scene_manager.add_detector(ContentDetector(threshold=30.0)) # 敏感度可调

    video_manager.set_downscale_factor()
    video_manager.start()
    scene_manager.detect_scenes(frame_source=video_manager)
    scene_list = scene_manager.get_scene_list()
    
    # 获取每一段场景的中间帧或第一帧
    cap = cv2.VideoCapture(video_path)
    keyframes = []
    
    for i, scene in enumerate(scene_list):
        start_frame = scene[0].get_frames()
        end_frame = scene[1].get_frames()
        # 取中间帧，通常画面较稳定
        mid_frame = start_frame + (end_frame - start_frame) // 2
        
        cap.set(cv2.CAP_PROP_POS_FRAMES, mid_frame)
        ret, frame = cap.read()
        if ret:
            # OpenCV是BGR，转为RGB供显示
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            # 保存BGR格式用于API调用，RGB用于显示
            keyframes.append({
                "scene_id": i + 1,
                "timestamp": scene[0].get_timecode(),
                "image_display": frame_rgb, #用于界面显示
                "image_raw": frame          #用于API发送
            })
            
    cap.release()
    video_manager.release()
    return keyframes

# =================界面主逻辑=================

st.set_page_config(page_title="AI视频分镜拆解助手", layout="wide")

st.title("🎬 视频逐帧拆解 & AI提示词生成器")
st.markdown("上传视频，自动识别分镜，并调用 **Nano Banana** 生成对应提示词。")

st.markdown("---")

uploaded_file = st.file_uploader("请上传视频文件 (MP4, AVI, MOV)", type=["mp4", "avi", "mov"])

if uploaded_file is not None:
    # 保存临时文件
    tfile = tempfile.NamedTemporaryFile(delete=False) 
    tfile.write(uploaded_file.read())
    video_path = tfile.name

    st.info(f"正在分析视频分镜，请稍候... (文件名: {uploaded_file.name})")
    
    # 1. 提取关键帧
    with st.spinner('正在进行智能分镜检测...'):
        scenes_data = extract_scenes(video_path)
    
    st.success(f"检测到 {len(scenes_data)} 个关键分镜！")
    
    st.markdown("### 🕵️ 分镜拆解结果")

    # 2. 循环展示并生成提示词
    # 创建一个容器来放置结果
    for scene in scenes_data:
        with st.container():
            col1, col2 = st.columns([1, 2])
            
            with col1:
                st.image(scene["image_display"], caption=f"分镜 #{scene['scene_id']} - 时间点: {scene['timestamp']}", use_container_width=True)
            
            with col2:
                st.markdown(f"**分镜 #{scene['scene_id']} 分析**")
                
                # 创建一个唯一的按钮key
                btn_key = f"btn_{scene['scene_id']}"
                
                # 预设状态检查
                if btn_key not in st.session_state:
                    st.session_state[btn_key] = None

                # 自动或手动触发API
                # 这里做成点击生成，节省API额度。如果想全自动，直接调用即可。
                if st.button(f"🪄 生成提示词 (Nano Banana)", key=f"trigger_{scene['scene_id']}"):
                    with st.spinner("请求AI分析中..."):
                        prompt = call_nano_banana_service(scene["image_raw"])
                        st.session_state[btn_key] = prompt
                
                # 显示提示词结果
                if st.session_state[btn_key]:
                    st.text_area("AI 提示词 (Prompt):", value=st.session_state[btn_key], height=150, key=f"text_{scene['scene_id']}")
                    st.button("复制", key=f"copy_{scene['scene_id']}", help="请手动复制上方文本") # Streamlit原生暂不支持直接剪贴板，需JS hack，这里简化处理
            
            st.markdown("---")

    # 清理临时文件
    # os.remove(video_path) # 根据需求决定是否保留