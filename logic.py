import os
import streamlit as st
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold
import requests
import smtplib
from email.mime.text import MIMEText

# --- [修正ポイント] パスワードの空白を自動で取り除く設定 ---
def get_env_or_secret(key, default=""):
    """OSの環境変数を最優先し、サーバーでもエラーを出さない安全な取得関数"""
    val = os.environ.get(key)
    if val:
        # パスワードの場合のみ、混入したスペースを完全に除去する
        if key == "EMAIL_PASSWORD":
            return val.replace(" ", "").replace("\u3000", "")
        return val
    
    try:
        val = st.secrets.get(key, default)
        if key == "EMAIL_PASSWORD" and isinstance(val, str):
            return val.replace(" ", "").replace("\u3000", "")
        return val
    except:
        return default

# Gemini APIキーの設定
gemini_key = get_env_or_secret("GEMINI_API_KEY")
if gemini_key:
    genai.configure(api_key=gemini_key)

def get_working_model():
    """最新のFlashモデルを取得し、安全設定をオフにして柔軟な添削を可能にします。"""
    safety = {
        HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
    }
    try:
        models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
        target = next((m for m in models if "flash" in m.lower()), "gemini-1.5-flash")
        return genai.GenerativeModel(model_name=target, safety_settings=safety)
    except:
        return genai.GenerativeModel('gemini-1.5-flash', safety_settings=safety)

def send_email(q_id, user_ans, fb, msg, user_name="生徒"):
    """
    サポート報告を「スプレッドシート記録（GAS）」と「メール直接送信」の二段構えで実行
    """
    # --- A. スプレッドシート記録 ---
    SUPPORT_URL = get_env_or_secret("SUPPORT_GAS_URL")
    payload = {
        "user_name": user_name,
        "question_number": str(q_id),
        "message": msg,
    }
    
    gas_success = False
    if SUPPORT_URL:
        try:
            response = requests.post(SUPPORT_URL, json=payload, timeout=15)
            gas_success = (response.status_code == 200)
        except:
            gas_success = False

    # --- B. メール直接送信 ---
    try:
        # 送信元を直接指定（これで環境変数のエラーを回避します）
        sender = "chokuju1224@gmail.com"
        password = get_env_or_secret("EMAIL_PASSWORD")
        recipient = "chokuju1224@gmail.com"

        if not password:
            st.error("エラー：Google CloudのEMAIL_PASSWORDが読み込めていません。")
            return gas_success

        subject = f"【重要文例】サポート報告: {user_name}"
        body = f"名前: {user_name}\n問題番号: {q_id}\n内容: {msg}\n\n生徒の解答: {user_ans}"

        email_msg = MIMEText(body)
        email_msg["Subject"] = subject
        email_msg["From"] = sender
        email_msg["To"] = recipient

        # Gmailサーバーを使って直接送信
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, password)
            server.send_message(email_msg)
        
        return True
    except Exception as e:
        st.error(f"メール送信エラー: {e}")
        return gas_success

def save_learning_log(material, q_num, method, eval_res, comment):
    LOG_URL = get_env_or_secret("GAS_URL")
    payload = {
        "material": material,
        "question_number": str(q_num),
        "input_method": method,
        "evaluation": eval_res,
        "commentary": comment
    }
    try:
        if LOG_URL:
            requests.post(LOG_URL, json=payload, timeout=5)
    except:
        pass

def save_chat_log(q_num, user_name, user_question, ai_response):
    CHAT_URL = get_env_or_secret("CHAT_GAS_URL")
    payload = {
        "question_number": str(q_num),
        "user_name": user_name,
        "message": f"質問：{user_question} / 回答：{ai_response}"
    }
    try:
        if CHAT_URL:
            requests.post(CHAT_URL, json=payload, timeout=10)
    except:
        pass

def save_support_log(q_num, user_name, message):
    SUPPORT_URL = get_env_or_secret("SUPPORT_GAS_URL")
    payload = {
        "question_number": str(q_num),
        "user_name": user_name,
        "message": message
    }
    try:
        if SUPPORT_URL:
            requests.post(SUPPORT_URL, json=payload, timeout=10)
    except:
        pass