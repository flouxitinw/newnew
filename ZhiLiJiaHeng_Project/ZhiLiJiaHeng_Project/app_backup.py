import streamlit as st
import requests
import json
import uuid
import re

# ==========================================
# 1. 核心配置
# ==========================================
# [A] 腾讯元器配置 (负责：法规检索、案例检索)
YUANQI_APP_KEY = "g0aUJzaJqgUgcavlhubDpCDFFGDpE0oC" 
YUANQI_ASSISTANT_ID = "2049793866544867136"
YUANQI_URL = "https://yuanqi.tencent.com/openapi/v1/agent/chat/completions"

# [B] 硅基流动配置 (负责：法规研究、合同生成/审查、文书起草)
# [B] 硅基流动配置 (负责：法规研究、合同生成/审查、文书起草)
SF_API_KEY = "sk-urkvkwbmrbckhdjshuiagvyiwnfrsgmwqgeorkrkayvlnniq" 
SF_URL = "https://api.siliconflow.cn/v1/chat/completions"
# 推荐模型：V3 适合起草，R1 适合深度研究（思考模型）
SF_MODEL = "deepseek-ai/DeepSeek-V3" 

st.set_page_config(page_title="小律同学 Pro", page_icon="⚖️", layout="wide")

# ==========================================
# 2. 核心 API 调用引擎
# ==========================================

# 引擎一：腾讯元器 (工作流模式)
def call_yuanqi_api(session_messages):
    headers = {
        "Authorization": f"Bearer {YUANQI_APP_KEY}",
        "Content-Type": "application/json"
    }
    formatted_messages = [{"role": m["role"], "content": [{"type": "text", "text": m["text"]}]} for m in session_messages]
    payload = {
        "assistant_id": YUANQI_ASSISTANT_ID,
        "user_id": st.session_state.user_id,
        "stream": False,
        "messages": formatted_messages
    }
    try:
        response = requests.post(YUANQI_URL, headers=headers, json=payload, timeout=60)
        res_data = response.json()
        content = res_data["choices"][0]["message"]["content"]
        return "".join([i.get("text", "") for i in content if i.get("type") == "text"]) if isinstance(content, list) else str(content)
    except: return "❌ 法律大数据检索暂时不可用，请稍后再试。"

# 引擎二：硅基流动 (DeepSeek 逻辑生成)
def call_deepseek_api(user_input, task_type):
    headers = {
        "Authorization": f"Bearer {SF_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # 根据功能定制系统提示词
    prompts = {
        "法规研究": "你是一名资深法学专家。请深度解析用户提出的法律难题，结合学理与实务，提供深度研判报告。",
        "合同生成": "你是一名资深法务。请根据用户需求，起草一份逻辑严密、条款完善的合同草案。请使用专业的合同用语。",
        "合同审查": "你是一名资深律师。请审查以下合同内容，列出所有法律风险点，并给出具体的修改建议。",
        "文书生成": "你是一名经验丰富的律师助理。请按照标准格式起草起诉状、答辩状、离婚协议书等法律文书。"
    }
    
    payload = {
        "model": SF_MODEL,
        "messages": [
            {"role": "system", "content": prompts.get(task_type, "你是一个专业的法律助手。")},
            {"role": "user", "content": user_input}
        ],
        "temperature": 0.3 # 法律任务建议低随机性
    }
    try:
        response = requests.post(SF_URL, headers=headers, json=payload, timeout=120)
        return response.json()["choices"][0]["message"]["content"]
    except Exception as e: return f"❌ DeepSeek 引擎响应失败: {str(e)}"

# ==========================================
# 3. 大模型驱动的意图识别路由 (LLM Router)
# ==========================================
def llm_router(user_input):
    headers = {
        "Authorization": f"Bearer {SF_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # 构建意图识别的专用 Prompt
    router_prompt = f"""
    你是一个法律意图识别专家。请将用户的问题分类到以下四个标签之一。
    要求：只输出标签名，不准输出任何解释或标点。
    
    分类标准：
    1. YUANQI：查法条原文、搜具体案例、具体的离婚财产精算咨询。
    2. DS_GEN：起草合同、生成起草协议书、起草起诉状。
    3. DS_REVIEW：审查合同内容、找合同陷阱、分析合同风险。
    4. DS_RESEARCH：深度研究法理、解析法律难题、学术性分析。
    
    用户问题："{user_input}"
    
    分类标签："""

    payload = {
        "model": "deepseek-ai/DeepSeek-V3", # 用V3即可，速度快
        "messages": [{"role": "user", "content": router_prompt}],
        "temperature": 0.0, # 设为0，保证分类极其稳定
        "max_tokens": 10
    }
    
    try:
        res = requests.post(SF_URL, headers=headers, json=payload, timeout=10)
        intent = res.json()["choices"][0]["message"]["content"].strip().upper()
        # 兜底逻辑：如果模型输出了多余文字，进行清洗
        for tag in ["YUANQI", "DS_GEN", "DS_REVIEW", "DS_RESEARCH"]:
            if tag in intent:
                return tag
        return "YUANQI" # 最终兜底走综合检索
    except:
        return "YUANQI" # 网络失败兜底走元器

# ==========================================
# 4. 前端交互与主循环
# ==========================================
if "messages" not in st.session_state: st.session_state.messages = []
if "user_id" not in st.session_state: st.session_state.user_id = f"user_{uuid.uuid4().hex[:8]}"

# 侧边栏：状态显示
with st.sidebar:
    st.title("⚖️ 小律同学 Pro")
    st.info("**系统引擎状态**\n\n✅ 腾讯元器 (得理库)\n\n✅ 硅基流动 (DeepSeek)")
    if st.button("🔄 开启新咨询"):
        st.session_state.messages = []
        st.rerun()

st.title("⚖️ 小律同学 —— 智慧法务作业平台")

# 模拟小理AI的功能卡片
if not st.session_state.messages:
    cols = st.columns(4)
    with cols[0]:
        if st.button("📜 法规研究"): st.session_state.pre_input = "我想深度研究居住权的法律适用问题"
    with cols[1]:
        if st.button("📝 合同生成"): st.session_state.pre_input = "帮我生成一份合伙协议草案"
    with cols[2]:
        if st.button("🔍 案例检索"): st.session_state.pre_input = "检索深圳关于婚内财产协议的案例"
    with cols[3]:
        if st.button("🛡️ 合同审查"): st.session_state.pre_input = "请帮我审查以下合同条款："

# 渲染历史
for i, m in enumerate(st.session_state.messages):
    with st.chat_message(m["role"]): st.markdown(m["text"])

# 处理用户输入
user_prompt = st.session_state.pop("pre_input") if "pre_input" in st.session_state else st.chat_input("在此描述您的需求...")

if user_prompt:
    st.session_state.messages.append({"role": "user", "text": user_prompt})
    with st.chat_message("user"): st.markdown(user_prompt)
    
    with st.chat_message("assistant"):
        # --- 核心修改：使用 LLM 路由器 ---
        with st.status("🧠 智能路由正在研判意图...", expanded=False) as status:
            intent = llm_router(user_prompt)
            status.update(label=f"🎯 识别到意图：{intent}", state="complete")
        
        # --- 根据识别到的 intent 执行后续逻辑 ---
        if intent == "YUANQI":
            with st.spinner("🔍 正在检索司法大数据..."):
                answer = call_yuanqi_api(st.session_state.messages)
        else:
            task_map = {"DS_GEN": "文书生成", "DS_REVIEW": "合同审查", "DS_RESEARCH": "法规研究"}
            task = task_map.get(intent, "法规研究")
            with st.spinner(f"🧠 DeepSeek 正在进行{task}..."):
                answer = call_silicon_engine(user_prompt, task)
        
        st.markdown(answer)
        st.session_state.messages.append({"role": "assistant", "text": answer})
        st.rerun()