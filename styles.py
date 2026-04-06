import streamlit as st

def apply_custom_css(main_color="#ffffff"):
    st.markdown(f"""
    <style>
    /* 1. フォント設定 */
    .japanese-text, .stMarkdown p, label, .feedback-box, .chat-msg {{
        font-family: "MS PMincho", "MS Mincho", "serif" !important;
    }}
    .english-text {{
        font-family: "Century", "Century Schoolbook", "serif" !important;
    }}

    .stApp {{
        background-color: {main_color};
    }}

    /* 2. 添削ボックス & チャットボックスの統一スタイル */
    .feedback-box, .chat-msg {{
        background-color: white;
        padding: 12px 20px;
        border-radius: 12px;
        margin: 8px auto;
        max-width: 98%;
        line-height: 1.4;
        font-size: 1.1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        white-space: pre-wrap;
    }}
    
    .feedback-box {{
        border-left: 10px solid #ffa726; /* 枠線を少し太くして強調 */
        border-top: 1px solid #eee;
        border-right: 1px solid #eee;
        border-bottom: 1px solid #eee;
    }}
    
    .chat-msg {{
        border-left: 8px solid #64b5f6; /* チャットは青系の枠で区別 */
        background-color: #fcfcfc;
    }}

    /* 3. タイトル演出 */
    .title-container {{
        position: relative;
        background-color: white;
        padding: 10px 25px;
        border-radius: 15px;
        text-align: center;
        margin-bottom: 20px;
        z-index: 10;
        overflow: visible;
    }}

    .title-container::before {{
        content: "";
        position: absolute;
        top: -4px; left: -4px; right: -4px; bottom: -4px;
        border: 4px solid gold;
        border-radius: 18px;
        opacity: 0;
        animation: border-draw-v76 2.5s linear forwards;
        z-index: -1;
    }}

    .title-container::after {{
        content: "✨";
        position: absolute;
        top: -15px; left: -15px; right: -15px; bottom: -15px;
        display: flex;
        justify-content: space-around;
        align-items: center;
        font-size: 80px;
        color: gold;
        opacity: 0;
        z-index: 20;
        text-shadow: -40px -40px 60px gold, 40px -40px 60px silver;
        animation: sparkle-explosion-v76 2.5s ease-out forwards;
        animation-delay: 2.5s;
        pointer-events: none;
    }}

    @keyframes border-draw-v76 {{
        0% {{ opacity: 0; clip-path: inset(0 100% 100% 0); }}
        10% {{ opacity: 1; }}
        25% {{ clip-path: inset(0 0 100% 0); }}
        50% {{ clip-path: inset(0 0 0 0); }}
        100% {{ opacity: 1; clip-path: inset(0 0 0 0); }}
    }}

    @keyframes sparkle-explosion-v76 {{
        0% {{ opacity: 0; transform: scale(0) rotate(0deg); }}
        10% {{ opacity: 1; transform: scale(1.2) rotate(180deg); }}
        40% {{ opacity: 1; transform: scale(1.0) rotate(360deg); }}
        100% {{ opacity: 0; transform: scale(0) rotate(720deg); }}
    }}

    div[data-testid="stExpander"] {{
        background-color: white !important;
        border: 1px solid #ddd !important;
        border-radius: 10px;
        margin-bottom: 10px;
    }}

    .stButton>button {{
        border-radius: 20px;
        border: 1px solid #ffa726;
        background-color: white;
    }}

    audio {{
        height: 45px;  /* ここで高さを調整します（35px〜45pxがおすすめ） */
        width: 100%;
        margin-top: 10px;
    }}
    </style>
    """, unsafe_allow_html=True)

def show_header(title, version, main_color):
    st.markdown(f"""
    <div class="title-container">
        <h2 style="margin:0; color:#444; font-family: 'MS PMincho', serif; font-size: 1.6rem; position:relative; z-index:15;">{title}</h2>
        <p style="margin:5px 0 0 0; color:#888; font-size: 0.8rem; position:relative; z-index:15;">{version}</p>
    </div>
    """, unsafe_allow_html=True)