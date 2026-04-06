import sys
import io
import csv
import os
import subprocess
import random
import re
import tkinter as tk
from tkinter import messagebox, font, scrolledtext
from google import genai
from google.genai import types
from gtts import gTTS

# 日本語表示対策
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

class EnglishApp:
    def __init__(self, root):
        self.root = root
        self.root.title("基礎S_英語表現T_重要文例Lab")
        self.root.geometry("750x850") 
        
        self.bg_color = "#B3E5FC"
        self.root.configure(bg=self.bg_color)

        # --- 自動住所取得の設定 ---
        # このファイル（test_gemini.py）がある場所を特定します
        current_dir = os.path.dirname(os.path.abspath(__file__))
        self.csv_path = os.path.join(current_dir, 'questions.csv')
        # ------------------------

        self.API_KEY = os.environ.get("GEMINI_API_KEY", "")
        self.client = genai.Client(api_key=self.API_KEY)
        
        self.all_questions = self.load_csv()
        self.quiz_questions = []
        self.current_index = 0

        self.setup_ui()

    def load_csv(self):
        questions = []
        if not os.path.exists(self.csv_path):
            messagebox.showerror("エラー", f"ファイルが見つかりません：\n{self.csv_path}\n\nプログラムと同じフォルダに 'questions.csv' を置いてください。")
            return []
            
        try:
            with open(self.csv_path, mode='r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader):
                    row['id'] = i + 1
                    questions.append(row)
        except Exception as e:
            messagebox.showerror("エラー", f"CSVの読み込みに失敗しました：\n{e}")
        return questions

    def setup_ui(self):
        self.title_font = font.Font(family="Helvetica", size=22, weight="bold")
        self.main_font = font.Font(family="Helvetica", size=16)
        self.small_font = font.Font(family="Helvetica", size=12)

        self.container = tk.Frame(self.root, bg=self.bg_color)
        self.container.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        # 設定画面
        self.config_frame = tk.LabelFrame(self.container, text="学習設定", bg=self.bg_color, font=self.small_font)
        self.config_frame.pack(pady=20, padx=20)
        range_frame = tk.Frame(self.config_frame, bg=self.bg_color)
        range_frame.pack(pady=10, padx=20)
        tk.Label(range_frame, text="範囲:", bg=self.bg_color).pack(side=tk.LEFT)
        self.start_range = tk.Entry(range_frame, width=5); self.start_range.insert(0, "1"); self.start_range.pack(side=tk.LEFT, padx=5)
        tk.Label(range_frame, text="～", bg=self.bg_color).pack(side=tk.LEFT)
        self.end_range = tk.Entry(range_frame, width=5); self.end_range.insert(0, str(len(self.all_questions))); self.end_range.pack(side=tk.LEFT, padx=5)
        self.var_random = tk.BooleanVar()
        tk.Checkbutton(self.config_frame, text="問題をランダムにする", variable=self.var_random, bg=self.bg_color).pack()
        tk.Button(self.config_frame, text="学習開始", command=self.start_quiz, font=self.main_font, width=15).pack(pady=20)

        # メイン画面
        self.main_frame = tk.Frame(self.container, bg=self.bg_color)
        tk.Label(self.main_frame, text="基礎S_英語表現T_重要文例Lab", font=self.title_font, bg=self.bg_color, fg="#004D61").pack(pady=10)
        self.label_jp = tk.Label(self.main_frame, text="", font=self.main_font, bg=self.bg_color, wraplength=650)
        self.label_jp.pack(pady=10)

        self.entry_ans = tk.Text(self.main_frame, font=self.main_font, height=2, width=50)
        self.entry_ans.pack(pady=10)
        self.entry_ans.bind("<Return>", lambda e: self.check_answer_event(e))

        # 消音ボタン
        self.var_mute = tk.BooleanVar()
        tk.Checkbutton(self.main_frame, text="音声を流さない（ミュート）", variable=self.var_mute, bg=self.bg_color, font=self.small_font).pack()

        # ボタンエリア
        btn_area = tk.Frame(self.main_frame, bg=self.bg_color)
        btn_area.pack(pady=10)
        tk.Button(btn_area, text="採点", command=self.check_answer, width=8).pack(side=tk.LEFT, padx=3)
        tk.Button(btn_area, text="ヒント", command=self.give_hint, width=8).pack(side=tk.LEFT, padx=3)
        tk.Button(btn_area, text="再生", command=self.replay_audio, width=8).pack(side=tk.LEFT, padx=3)
        tk.Button(btn_area, text="スキップ", command=self.next_question, width=8).pack(side=tk.LEFT, padx=3)
        self.btn_next = tk.Button(btn_area, text="次へ進む", command=self.next_question, width=10, state=tk.DISABLED)
        self.btn_next.pack(side=tk.LEFT, padx=3)

        self.text_result = scrolledtext.ScrolledText(self.main_frame, font=("Helvetica", 14), height=14, width=65, wrap=tk.WORD)
        self.text_result.pack(pady=10)

        query_frame = tk.Frame(self.main_frame, bg=self.bg_color)
        query_frame.pack(pady=10, fill=tk.X)
        self.entry_query = tk.Entry(query_frame, width=55)
        self.entry_query.pack(pady=5); self.entry_query.bind("<Return>", lambda e: self.ask_question())
        tk.Button(query_frame, text="質問する", command=self.ask_question).pack()

    def start_quiz(self):
        try:
            s = int(self.start_range.get()) - 1; e = int(self.end_range.get())
            self.quiz_questions = self.all_questions[s:e]
            if self.var_random.get(): random.shuffle(self.quiz_questions)
            self.current_index = 0
            self.config_frame.pack_forget(); self.main_frame.pack(); self.show_question()
        except: messagebox.showerror("エラー", "範囲指定を確認してください。")

    def show_question(self):
        if self.current_index < len(self.quiz_questions):
            q = self.quiz_questions[self.current_index]
            self.label_jp.config(text=f"No.{q['id']}: {q.get('japanese') or q.get('日本語')}")
            self.entry_ans.delete("1.0", tk.END); self.text_result.delete("1.0", tk.END)
            self.btn_next.config(state=tk.DISABLED); self.entry_ans.focus_set()
        else:
            messagebox.showinfo("終了", "お疲れ様でした！")
            self.main_frame.pack_forget(); self.config_frame.pack(pady=20)

    def replay_audio(self):
        if self.quiz_questions:
            q = self.quiz_questions[self.current_index]
            model_ans = q.get('english') or q.get('英語')
            self.play_google_tts(model_ans)

    def give_hint(self):
        q = self.quiz_questions[self.current_index]
        model_ans = q.get('english') or q.get('英語')
        hint_text = " ".join(model_ans.split()[:3]) + " ..."
        self.text_result.delete("1.0", tk.END)
        self.text_result.insert(tk.END, f"【ヒント】\n出だし: {hint_text}\n")

    def clean_text(self, text):
        text = re.sub(r'[*#\-_]{2,}', '', text)
        text = text.replace('「', '').replace('」', '')
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def check_answer_event(self, event):
        self.check_answer(); return "break"

    def check_answer(self):
        student_ans = self.entry_ans.get("1.0", tk.END).strip()
        if not student_ans: return
        self.text_result.delete("1.0", tk.END); self.text_result.insert(tk.END, "採点中...\n"); self.root.update()
        q = self.quiz_questions[self.current_index]; model_ans = q.get('english') or q.get('英語')
        try:
            sys_inst = (
                f"英語講師。モデル回答：{model_ans}。意味が通じれば100点、90点未満なら解説。 "
                "英文に「」や**などは厳禁。読みやすい自然な文章で回答し、不必要な改行も避けてください。"
            )
            res = self.client.models.generate_content(
                model='gemini-2.5-flash',
                config=types.GenerateContentConfig(system_instruction=sys_inst, temperature=0.3),
                contents=f"生徒回答：{student_ans}"
            )
            self.text_result.delete("1.0", tk.END)
            self.text_result.insert(tk.END, self.clean_text(res.text))
            self.play_google_tts(model_ans)
            self.btn_next.config(state=tk.NORMAL)
        except Exception as e: self.text_result.insert(tk.END, f"エラー: {e}")

    def play_google_tts(self, text):
        if self.var_mute.get(): return
        try:
            tts = gTTS(text=text, lang='en')
            temp_file = "google_voice.mp3"
            tts.save(temp_file)
            
            try:
                from playsound import playsound
                playsound(temp_file)
            except ImportError:
                messagebox.showwarning("音声再生エラー", "playsoundライブラリが見つかりません。`pip install playsound` でインストールしてください。")
                # Fallback for macOS if playsound is not installed, though not cross-platform
                subprocess.run(['afplay', temp_file]) 
            if os.path.exists(temp_file): os.remove(temp_file)
        except Exception as e:
            messagebox.showerror("音声再生エラー", f"音声ファイルの生成または再生中にエラーが発生しました: {e}")

    def ask_question(self):
        query = self.entry_query.get()
        if not query: return
        self.text_result.insert(tk.END, f"\n--- 質問：{query} ---\n"); self.root.update()
        response = self.client.models.generate_content(
            model='gemini-2.5-flash',
            config=types.GenerateContentConfig(system_instruction="質問回答担当。記号や「」は使わずテキストのみ。"),
            contents=f"文脈：{self.text_result.get('1.0', tk.END)}\n質問：{query}"
        )
        self.text_result.insert(tk.END, f"回答：{self.clean_text(response.text)}\n")
        self.entry_query.delete(0, tk.END)

    def next_question(self):
        self.current_index += 1; self.show_question()

if __name__ == "__main__":
    root = tk.Tk(); app = EnglishApp(root); root.mainloop()