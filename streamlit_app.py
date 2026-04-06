import streamlit as st
import google.generativeai as genai
import pandas as pd
import io
import os
import re
import json
import requests
from gtts import gTTS

# 自作ファイルのインポート
import prompts
import styles
import logic

# --- 0. 外部連携・ログ保存ロジック ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def save_learning_log(material, q_num, input_method, eval_res, comment, hint_type="なし"):
    """添削ログをGASへ送信"""
    GAS_URL = "https://script.google.com/macros/s/AKfycbwrFl1ycgXqU0x8ZGks5gcZwHHz53MFgJG-CJaspO9Oh81sRpkh1-jECIpYIxY4kw9j/exec"
    payload = {
        "material": material,
        "question_number": str(q_num),
        "input_method": input_method,
        "evaluation": eval_res,
        "commentary": comment.replace("**", ""),
        "hint_used": hint_type
    }
    try:
        requests.post(GAS_URL, json=payload, timeout=10)
        return True
    except: return False

def save_chat_log(q_num, user_name, user_question, ai_response):
    """【英語の質問】をスプレッドシートへ送信"""
    CHAT_GAS_URL = "https://script.google.com/macros/s/AKfycbwrFl1ycgXqU0x8ZGks5gcZwHHz53MFgJG-CJaspO9Oh81sRpkh1-jECIpYIxY4kw9j/exec"
    payload = {
        "question_number": str(q_num),
        "user_name": user_name,
        "message": f"質問: {user_question} / 回答: {ai_response}"
    }
    try:
        requests.post(CHAT_GAS_URL, json=payload, timeout=10)
        return True
    except: return False

def save_support_log(q_num, user_name, message):
    """【不具合・サポート報告】を管理用シートへ送信"""
    SUPPORT_GAS_URL = "https://script.google.com/macros/s/AKfycby2lfuhobWaKh0u5MLDJf2yYdcqIVK-jqgcT027eyRb9WDQPWEkAj1BsPnfq-aJzRaK/exec"
    payload = {
        "question_number": str(q_num),
        "user_name": f"【サポート】{user_name}",
        "message": message
    }
    try:
        requests.post(SUPPORT_GAS_URL, json=payload, timeout=10)
        return True
    except: return False

# --- 1. 教材設定 ---
st.sidebar.title("📖 教材選択")
app_mode = st.sidebar.radio("教材選択", ["基礎シリーズ 英語②T_重要文例", "基礎シリーズ 英語②標準_重要文例"], key="mode_s", label_visibility="collapsed")
csv_filename = "questions_t.csv" if app_mode == "基礎シリーズ 英語②T_重要文例" else "questions_std.csv"
menu_bg_color = "#ffe0cc" if app_mode == "基礎シリーズ 英語②T_重要文例" else "#e0f7fa"

st.sidebar.markdown("---")
with st.sidebar.expander("❓ 使い方ガイド", expanded=False):
   
    st.markdown("""
    <div class="japanese-text" style="font-size: 0.9rem;">
    
    ### 🚀 3ステップ学習
    1. **講を選ぶ**: メニューからチェックボックスで選択。
    2. **解答する**: 解答欄に<b>音声</b>や<b>手書き</b>で入力。
    3. **採点**: 「採点を実行」で即座に添削。
    
    ### 📝 評価の基準
    - <span style="color:red; font-weight:bold;">優</span>：模範解答と違っても正しい英文なら🎈
    - <span style="color:red; font-weight:bold;">良</span>：マイナーなケアレスミスがある😅
    - <span style="color:red; font-weight:bold;">可</span>：単語レベルの使い間違いなどがある😯            
    - <span style="color:red; font-weight:bold;">不可</span>：時制や文構造の誤りがある😢
    
    ### 💡 コツ
    - **音声入力**: マイクボタンを押し、英語を話すように入力するのが最も「サクサク」進めます。
    - **質問**: 解説で分からない点はチャットで即質問！英語で質問してもいいよ！
    </div>
    """, unsafe_allow_html=True)
# --- 2. セッション管理 ---
if 'is_learning' not in st.session_state:
    st.session_state.update({
        'is_learning': False, 'q_idx': 0, 'feedback': None,
        'chat_history': [], 'filtered_df': None, 'last_mode': app_mode, 
        'show_balloons': False, 'hint_used': "なし"
    })

# 教材が切り替わった時に状態を完全リセット
if st.session_state.last_mode != app_mode:
    st.session_state.update({
        'is_learning': False, 'q_idx': 0, 'feedback': None, 
        'chat_history': [], 'last_mode': app_mode, 'filtered_df': None
    })
    st.rerun()

current_bg = "#ffffff" if st.session_state.is_learning else menu_bg_color
st.set_page_config(page_title=app_mode, layout="centered")
styles.apply_custom_css(main_color=current_bg)

gemini_key = os.environ.get("GEMINI_API_KEY")
if gemini_key:
    genai.configure(api_key=gemini_key)

@st.cache_data
def load_and_sort_csv(path):
    try:
        df_raw = pd.read_csv(path, dtype={'no': str, 'kou': str}, skipinitialspace=True)
        def natural_keys_tuple(text):
            return tuple([int(c) if c.isdigit() else c.lower() for c in re.split(r'(\d+)', str(text))])
        df_raw['sort_kou'] = df_raw['kou'].apply(natural_keys_tuple)
        df_raw['sort_no'] = df_raw['no'].apply(natural_keys_tuple)
        return df_raw
    except: return pd.DataFrame()

df = load_and_sort_csv(os.path.join(BASE_DIR, csv_filename))

# --- 3. メニュー画面 ---
if not st.session_state.is_learning:
    styles.show_header(app_mode, "Ver 8.2", main_color=menu_bg_color)
    st.markdown("##### 📋 メニュー")
    kou_options = sorted(df['kou'].unique().tolist(), key=lambda x: int(re.sub(r'\D', '', str(x))) if re.sub(r'\D', '', str(x)) else 0)
    selected = []
    with st.expander("講を選択してください", expanded=False):
        if 'selected_kous' not in st.session_state:
            st.session_state.selected_kous = {k: False for k in kou_options}
        for kou_opt in kou_options:
            if st.checkbox(kou_opt, key=f"kou_check_{kou_opt}", value=st.session_state.selected_kous.get(kou_opt, False)):
                selected.append(kou_opt)
                st.session_state.selected_kous[kou_opt] = True
            else:
                st.session_state.selected_kous[kou_opt] = False   
    order_choice = st.radio("出題順", ["番号順", "ランダム"])
    
    if st.button("▶️ 学習開始") and selected:
        temp_df = df[df['kou'].isin(selected)].copy()
        if not temp_df.empty:
            if order_choice == "ランダム": temp_df = temp_df.sample(frac=1)
            else: temp_df = temp_df.sort_values(by=['sort_kou', 'sort_no'])
            st.session_state.filtered_df = temp_df.reset_index(drop=True)
            # ここで過去の添削結果を必ずクリアする
            st.session_state.update({
                'is_learning': True,
                'q_idx': 0,
                'feedback': None,
                'chat_history': [],
                'show_balloons': False
            })
            st.rerun()

    st.markdown("<br><hr>", unsafe_allow_html=True)
    st.info("💡 **開発者からのメッセージ**\n\n「改善点、不具合、感想などを問題ページ下のサポートから送っていたいただけると幸いです。」")
    st.stop()

# --- 4. 学習画面 ---
if st.session_state.is_learning:
    current_q = st.session_state.filtered_df.iloc[st.session_state.q_idx]
    ans_key = f"ans_data_{st.session_state.q_idx}"
    if ans_key not in st.session_state: st.session_state[ans_key] = ""

    clean_kou = str(current_q['kou']).replace('第', '').replace('講', '')
    st.subheader(f"（第{clean_kou}講）問{current_q['no']}")
    st.markdown(f'<div class="japanese-text" style="font-size: 1.25rem; margin-bottom: 20px; font-weight: bold;">{current_q["japanese"]}</div>', unsafe_allow_html=True)

    with st.form(key=f"ans_form_{st.session_state.q_idx}", clear_on_submit=True):
        # リターンキーによる誤送信を防ぐため、text_areaを使用
        user_answer = st.text_area("解答欄", placeholder="🎤口頭英作 or ✍️タブレットペン", height=100)
        submit_grad = st.form_submit_button("📝 採点を実行")

    if submit_grad and user_answer:
        st.session_state[ans_key] = user_answer
        with st.status("河合塾の採点基準で添削中...", expanded=True) as status: #
            model = logic.get_working_model()
            formatted_prompt = prompts.GRADING_PROMPT.format(
                japanese_problem=current_q['japanese'],
                model_answer=current_q['english'],
                user_answer=user_answer
            )
            res = model.generate_content(formatted_prompt)
            raw_fb = res.text.replace("**", "").strip()
            st.session_state.feedback = raw_fb
            
            eval_match = re.search(r"評価：\s*([優良可不]+)", raw_fb)
            eval_char = eval_match.group(1) if eval_match else "不可"
            if "優" in eval_char: st.session_state.show_balloons = True
            
            save_learning_log(app_mode, current_q['no'], "手書き/音声", eval_char, raw_fb, st.session_state.get('hint_used', 'なし'))
            status.update(label="採点完了！", state="complete", expanded=False)
            import time
            time.sleep(0.5)
        st.rerun()

    # 添削結果の表示
    if st.session_state.get('feedback'):
        if st.session_state.show_balloons: st.balloons(); st.session_state.show_balloons = False
        fb = st.session_state.feedback
        try:
            e_part = re.search(r"評価：\s*(.*)", fb)
            a_part = re.search(r"あなたの解答：\s*(.*)", fb)
            c_part = re.search(r"解説：\s*(.*)", fb)
            
            eval_txt = e_part.group(1).strip() if e_part else "不可"
            ans_txt = a_part.group(1).strip() if a_part else st.session_state.get(ans_key, "")
            comp_txt = c_part.group(1).strip() if c_part else "解説を生成できませんでした。"

            feedback_html = f"""
            <div class="feedback-box japanese-text">
                <b>評価：</b> <span style="color:red; font-weight:bold;">{eval_txt}</span>
                <b>あなたの解答：</b> <span class="english-text" style="color:#1565c0; font-size:1.3rem; font-weight:bold;">{ans_txt}</span>
                <b>解説：</b> {comp_txt}
            </div>
            """
            st.markdown(feedback_html, unsafe_allow_html=True)
        except:
            st.markdown(f'<div class="feedback-box japanese-text">{fb}</div>', unsafe_allow_html=True)
        
        # 模範解答は解説枠の外に表示し、読み上げボタンをつける
        clean_model_ans = str(current_q['english'])
        st.markdown(f"<div class='english-text' style='color:#2e7d32; font-size:1.4rem; margin:10px 0;'>{clean_model_ans}</div>", unsafe_allow_html=True)
        if st.button("🔊 模範解答を聴く", key=f"ap_{st.session_state.q_idx}"):
            # TTSを最優先とする
            tts = gTTS(text=clean_model_ans, lang='en'); fp = io.BytesIO(); tts.write_to_fp(fp); st.audio(fp.getvalue())

    # --- ヒント・チャット ---
    with st.expander("💡 ヒントを見る"):
        hc = st.radio("ヒントの種類", ["なし", "頭3語", "全文", "音声"], horizontal=True, key=f"hint_r_{st.session_state.q_idx}")
        if hc == "頭3語": st.write(f"書き出し: {' '.join(str(current_q['english']).split()[:3])}...")
        elif hc == "全文": st.write(f"全文: {current_q['english']}")
        elif hc == "音声":
            tts = gTTS(text=str(current_q['english']), lang='en'); fp = io.BytesIO(); tts.write_to_fp(fp); st.audio(fp.getvalue())

    st.markdown('<hr><div class="japanese-text" style="font-weight:bold; margin-bottom:5px;">💬 質問（日英対応）</div>', unsafe_allow_html=True)
    for m in st.session_state.chat_history:
        label = "👤 あなた" if m['role']=='user' else "👨‍🏫 先生"
        color = "#1565c0" if m['role']=='user' else "#2e7d32"
        st.markdown(f"<div class='chat-msg'><span style='color:{color}; font-weight:bold;'>{label}:</span><br>{m['content']}</div>", unsafe_allow_html=True)
    
    with st.form(key=f"chat_form_{st.session_state.q_idx}", clear_on_submit=True):
        c_in = st.text_area("質問を入力...", height=80)
        submit_chat = st.form_submit_button("送信 🚀")
    
    # 【修正箇所】タイポを修正：c_in:s → c_in, appzend → append
    if submit_chat and c_in:
        st.session_state.chat_history.append({"role": "user", "content": c_in})
        with st.status("考えてます...") as status: #
            model = logic.get_working_model()
            ans = model.generate_content(prompts.CHAT_PROMPT.format(model_answer=current_q['english'], japanese_translation=current_q['japanese'], user_answer=st.session_state.get(ans_key, ""), feedback=st.session_state.feedback, chat_input=c_in))
            clean_ans = ans.text.replace('"', '').replace('**', '').strip()
            st.session_state.chat_history.append({"role": "assistant", "content": clean_ans})
            save_chat_log(current_q['no'], "生徒", c_in, clean_ans)
            status.update(label="回答完了！", state="complete")
        st.rerun() 

    # --- ナビゲーション ---
    st.markdown("<br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1: 
        if st.session_state.q_idx > 0 and st.button("⬅️ 前へ", use_container_width=True):
            st.session_state.update({'feedback':None, 'chat_history':[], 'q_idx':st.session_state.q_idx-1}); st.rerun()
    with col2: 
        if st.button("🏠 メニュー", use_container_width=True): st.session_state.is_learning=False; st.rerun()
    with col3: 
        if st.session_state.q_idx < len(st.session_state.filtered_df)-1 and st.button("次へ ➡️", use_container_width=True):
            st.session_state.update({'feedback':None, 'chat_history':[], 'q_idx':st.session_state.q_idx+1}); st.rerun()

with st.expander("🎧 サポート・改善点や不具合報告"):
        # clear_on_submit=True で送信後に自動で空欄になります
        with st.form("support_form", clear_on_submit=True):
            un_val = st.text_input("お名前")
            msg_val = st.text_area("内容")
            submitted = st.form_submit_button("送信📤")
            
            if submitted:
                if msg_val:
                    with st.spinner("送信中..."):
                        # logic.py の send_email を呼び出す
                        # fb_keyの代わりに直接 "" (空) を入れることでエラーを回避します
                        success = logic.send_email(
                            current_q['no'], 
                            st.session_state.get(ans_key, ""), 
                            "", 
                            msg_val, 
                            un_val
                        )
                    if success:
                        st.success("送信完了📩 ありがとうございます😊")
                    else:
                        st.error("送信に失敗しました。")
                else:
                    st.warning("内容を入力してください。")