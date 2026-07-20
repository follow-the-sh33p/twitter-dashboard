import streamlit as st
import google.generativeai as genai
import json
import os
import datetime
from dotenv import load_dotenv
from pathlib import Path
import calendar as cal_module
from xquik_import import (
    ExportImportError,
    load_xquik_learning_logs,
    merge_learning_logs,
)

# ─────────────────────────────────────────
# 初期設定
# ─────────────────────────────────────────
load_dotenv()

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

FILES = {
    "history":   DATA_DIR / "history.json",
    "favorites": DATA_DIR / "favorites.json",
    "memo":      DATA_DIR / "memo.json",
    "calendar":  DATA_DIR / "calendar.json",
    "templates": DATA_DIR / "templates.json",
    "settings":  DATA_DIR / "settings.json",
    "learning":  DATA_DIR / "learning.json",
}

def load_json(key):
    path = FILES[key]
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def load_json_dict(key):
    path = FILES[key]
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_json(key, data):
    with open(FILES[key], "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_settings():
    return load_json_dict("settings")

def save_settings(data):
    save_json("settings", data)

# ─────────────────────────────────────────
# Gemini API
# ─────────────────────────────────────────
def get_gemini_client():
    settings = get_settings()
    api_key = settings.get("gemini_api_key", "") or os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        return None
    genai.configure(api_key=api_key)
    return genai.GenerativeModel("models/gemini-2.5-flash-lite")

def is_online():
    try:
        import urllib.request
        urllib.request.urlopen("https://www.google.com", timeout=3)
        return True
    except:
        return False

def call_gemini(prompt: str) -> str:
    model = get_gemini_client()
    if model is None:
        return "⚠️ Gemini APIキーが設定されていません。設定タブから入力してください。"
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        err = str(e)
        if "1076" in err or "quota" in err.lower():
            return f"⚠️ APIクォータエラー(1076)：しばらく待ってから再試行してください。\n{err}"
        return f"⚠️ APIエラー：{err}"

# ─────────────────────────────────────────
# ページ設定
# ─────────────────────────────────────────
st.set_page_config(
    page_title="X投稿ダッシュボード",
    page_icon="🐦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+JP:wght@400;500;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Noto Sans JP', 'Inter', sans-serif;
    }

    .stApp {
        background: #0f1117;
        color: #e8eaf0;
    }

    .stTabs [data-baseweb="tab-list"] {
        background: #1a1d27;
        border-radius: 12px;
        padding: 4px;
        gap: 4px;
        border: 1px solid #2a2d3a;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent;
        color: #8b8fa8;
        border-radius: 8px;
        font-weight: 500;
        font-size: 14px;
        padding: 8px 16px;
        border: none;
    }
    .stTabs [aria-selected="true"] {
        background: #1d9bf0 !important;
        color: #ffffff !important;
    }

    .card {
        background: #1a1d27;
        border: 1px solid #2a2d3a;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 16px;
    }
    .card-title {
        font-size: 13px;
        font-weight: 600;
        color: #8b8fa8;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 10px;
    }
    .card-value {
        font-size: 28px;
        font-weight: 700;
        color: #e8eaf0;
    }

    .badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
        margin: 2px;
    }
    .badge-blue  { background: #1d3a5f; color: #1d9bf0; }
    .badge-green { background: #1a3a2a; color: #00ba7c; }
    .badge-red   { background: #3a1a1a; color: #f4212e; }
    .badge-gold  { background: #3a2e1a; color: #ffd700; }
    .badge-purple { background: #2a1a3a; color: #a855f7; }

    .tweet-box {
        background: #111827;
        border: 1px solid #2a2d3a;
        border-left: 3px solid #1d9bf0;
        border-radius: 10px;
        padding: 16px;
        margin: 10px 0;
        font-size: 15px;
        line-height: 1.7;
        color: #e8eaf0;
        white-space: pre-wrap;
    }

    .phase-badge-1 {
        display: inline-block;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 13px;
        font-weight: 700;
        background: #1d3a5f;
        color: #1d9bf0;
        margin-bottom: 8px;
    }
    .phase-badge-2 {
        display: inline-block;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 13px;
        font-weight: 700;
        background: #1a3a2a;
        color: #00ba7c;
        margin-bottom: 8px;
    }

    .learning-box {
        background: #111827;
        border: 1px solid #2a2d3a;
        border-left: 3px solid #a855f7;
        border-radius: 10px;
        padding: 16px;
        margin: 10px 0;
        font-size: 14px;
        line-height: 1.8;
        color: #e8eaf0;
    }

    .score-bar-bg {
        background: #2a2d3a;
        border-radius: 4px;
        height: 8px;
        margin: 6px 0;
    }
    .score-bar-fill {
        border-radius: 4px;
        height: 8px;
    }

    .dot-online  { color: #00ba7c; font-size: 10px; }
    .dot-offline { color: #f4212e; font-size: 10px; }

    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
        border: 1px solid #2a2d3a;
        background: #1a1d27;
        color: #e8eaf0;
        transition: all 0.2s;
    }
    .stButton > button:hover {
        background: #1d9bf0;
        border-color: #1d9bf0;
        color: white;
    }

    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea,
    .stSelectbox > div > div {
        background: #111827 !important;
        border: 1px solid #2a2d3a !important;
        color: #e8eaf0 !important;
        border-radius: 8px !important;
    }

    hr { border-color: #2a2d3a; }

    .stSuccess { background: #1a3a2a; border-color: #00ba7c; }
    .stWarning { background: #3a2e1a; border-color: #ffd700; }
    .stError   { background: #3a1a1a; border-color: #f4212e; }

    [data-testid="stMetric"] {
        background: #1a1d27;
        border: 1px solid #2a2d3a;
        border-radius: 10px;
        padding: 16px;
    }
    [data-testid="stMetricValue"] { color: #1d9bf0; font-weight: 700; }

    .char-ok   { color: #00ba7c; font-weight: 700; }
    .char-warn { color: #ffd700; font-weight: 700; }
    .char-over { color: #f4212e; font-weight: 700; }

    .factcheck-ok   { background: #1a3a2a; border: 1px solid #00ba7c; border-radius: 8px; padding: 12px; margin-top: 8px; }
    .factcheck-warn { background: #3a2e1a; border: 1px solid #ffd700; border-radius: 8px; padding: 12px; margin-top: 8px; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────
# ヘッダー
# ─────────────────────────────────────────
online = is_online()
status_icon = "🟢" if online else "🔴"
status_text = "オンライン" if online else "オフライン"

col_h1, col_h2 = st.columns([4, 1])
with col_h1:
    st.markdown("## 🐦 X 投稿ダッシュボード")
with col_h2:
    st.markdown(f"<div style='text-align:right;padding-top:20px;color:#8b8fa8;font-size:13px;'>{status_icon} {status_text}</div>", unsafe_allow_html=True)

st.markdown("---")

# ─────────────────────────────────────────
# タブ（学習ログを追加）
# ─────────────────────────────────────────
tabs = st.tabs(["📊 ダッシュボード", "✍️ 投稿作成", "📅 カレンダー", "📒 ネタメモ帳", "🧠 学習ログ", "⚙️ 設定"])

# ═══════════════════════════════════════════
# TAB 1: ダッシュボード
# ═══════════════════════════════════════════
with tabs[0]:
    st.markdown("### 📊 今日のダッシュボード")

    settings = get_settings()
    blog_url  = settings.get("blog_url", "")
    character = settings.get("character", "")
    genre     = settings.get("genre", "Python・AI・科学・日記")
    phase     = settings.get("phase", "1")

    # フェーズ表示
    if phase == "1":
        st.markdown("<span class='phase-badge-1'>📈 フェーズ1：フォロワー獲得モード</span>", unsafe_allow_html=True)
    else:
        st.markdown("<span class='phase-badge-2'>🔗 フェーズ2：ブログ誘導モード</span>", unsafe_allow_html=True)

    # 投稿頻度トラッカー
    history = load_json("history")
    today   = datetime.date.today()
    week_ago = today - datetime.timedelta(days=6)
    week_dates = [(week_ago + datetime.timedelta(days=i)).isoformat() for i in range(7)]
    week_counts = []
    for d in week_dates:
        count = sum(1 for h in history if h.get("date","").startswith(d))
        week_counts.append(count)

    total_week   = sum(week_counts)
    total_all    = len(history)
    favorites    = load_json("favorites")
    total_fav    = len(favorites)
    learning_logs = load_json("learning")

    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        st.metric("今週の投稿数", f"{total_week} 件")
    with m2:
        st.metric("累計投稿数", f"{total_all} 件")
    with m3:
        st.metric("お気に入り保存", f"{total_fav} 件")
    with m4:
        memo_list = load_json("memo")
        st.metric("ネタメモ数", f"{len(memo_list)} 件")
    with m5:
        st.metric("学習ログ数", f"{len(learning_logs)} 件")

    # 投稿頻度グラフ
    st.markdown("#### 📈 直近7日間の投稿頻度")
    import pandas as pd
    df_chart = pd.DataFrame({"投稿数": week_counts}, index=[d[5:] for d in week_dates])
    st.bar_chart(df_chart, color="#1d9bf0")

    st.markdown("---")

    # AI分析セクション（リアルトレンドではなくテーマ提案に変更）
    st.markdown("#### 🔍 今週の投稿テーマ提案")
    st.caption("※ AIが「このジャンルで継続的に反応を得やすいテーマ」を提案します。リアルタイムのXトレンドではありません。")

    if not online:
        st.warning("⚠️ オフラインのため、AI分析は利用できません。")
    else:
        col_btn1, col_btn2 = st.columns([1, 3])
        with col_btn1:
            analyze_btn = st.button("🔄 テーマ提案を取得", use_container_width=True)

        if analyze_btn or st.session_state.get("dashboard_result"):
            if analyze_btn:
                phase_context = (
                    "現在はフォロワー獲得フェーズ（フェーズ1）です。ブログへの誘導は不要で、X単体で価値のある投稿を重視してください。"
                    if phase == "1" else
                    "現在はブログ誘導フェーズ（フェーズ2）です。投稿からブログへ自然に誘導できるテーマを優先してください。"
                )
                with st.spinner("AIがテーマを分析中..."):
                    prompt = f"""
あなたはSNS成長支援の専門家です。
ブログジャンル：{genre}
{phase_context}

以下の項目を日本語で提案してください。
各セクションは見出し付きで、箇条書きで簡潔に。

## 1. このジャンルで継続的に反応を得やすい投稿テーマ（5個）
各テーマには「なぜ反応されやすいか」を一言添えること。

## 2. 投稿に最適な時間帯（理由付きで3つ）
一般的なSNSユーザーの行動パターンに基づいて提案すること。

## 3. フォロワーを増やすための今週の行動指針（3つ）
投稿だけでなく、リプライや交流についても含めること。

## 4. 「学習記録」として投稿しやすいネタ例（3つ）
Python初心者が経験しやすいこと・気づきやすいことを具体的に。

## 5. 今週使うべきハッシュタグ（5個）
理由も一言添えること。
"""
                    result = call_gemini(prompt)
                    st.session_state["dashboard_result"] = result

            if st.session_state.get("dashboard_result"):
                st.markdown(f"""<div class='card'>{st.session_state['dashboard_result']}</div>""", unsafe_allow_html=True)

    st.markdown("---")

    # 週次レポート
    st.markdown("#### 📋 週次レポート")
    if not online:
        st.warning("⚠️ オフラインのため週次レポートは利用できません。")
    else:
        if st.button("📊 今週のレポートを生成", use_container_width=False):
            recent_posts = [h for h in history if h.get("date","") >= week_ago.isoformat()]
            post_texts   = "\n".join([f"- {h.get('text','')[:50]}" for h in recent_posts[:10]])
            recent_logs  = [l for l in learning_logs if l.get("date","") >= week_ago.isoformat()]
            log_summary  = "\n".join([f"- {l.get('learned','')[:40]}" for l in recent_logs[:5]])
            with st.spinner("レポート生成中..."):
                prompt = f"""
SNSマーケター視点で週次レポートを作成してください。
ブログジャンル：{genre}
今週の投稿数：{total_week}件
今週の学習ログ数：{len(recent_logs)}件

投稿内容サンプル：
{post_texts if post_texts else '（投稿履歴なし）'}

学習ログサンプル：
{log_summary if log_summary else '（学習ログなし）'}

以下の形式で：
## 今週の振り返り
## 良かった点
## 改善点
## 来週の投稿戦略（具体的に3つ）
## 来週のおすすめネタ（3つ）
"""
                report = call_gemini(prompt)
                st.markdown(f"<div class='card'>{report}</div>", unsafe_allow_html=True)

# ═══════════════════════════════════════════
# TAB 2: 投稿作成
# ═══════════════════════════════════════════
with tabs[1]:
    st.markdown("### ✍️ 投稿文案を作成")

    settings  = get_settings()
    blog_url  = settings.get("blog_url", "")
    character = settings.get("character", "")
    genre     = settings.get("genre", "")
    sns_list  = settings.get("sns_targets", ["X (Twitter)"])
    x_api_key = settings.get("x_api_key", "")
    phase     = settings.get("phase", "1")

    # フェーズ表示
    if phase == "1":
        st.markdown("<span class='phase-badge-1'>📈 フェーズ1：フォロワー獲得モード（ブログ誘導なし）</span>", unsafe_allow_html=True)
    else:
        st.markdown("<span class='phase-badge-2'>🔗 フェーズ2：ブログ誘導モード</span>", unsafe_allow_html=True)
    st.caption("フェーズの切り替えは設定タブから行えます。")

    col_left, col_right = st.columns([3, 2])

    with col_left:
        # 投稿モード選択
        post_mode = st.selectbox(
            "📌 投稿モードを選択",
            ["学習記録（今日学んだこと・ハマったこと）", "Tips（知って得する知識）", "共感・問いかけ（あるある・質問）", "ブログ記事連動（記事の要約＋誘導）"],
            help="モードによってAIの文章スタイルが変わります"
        )

        # テンプレート選択
        templates = load_json("templates")
        template_names = ["テンプレートなし"] + [t.get("name","") for t in templates]
        selected_tpl = st.selectbox("📋 テンプレートから開始", template_names)

        default_topic = ""
        if selected_tpl != "テンプレートなし":
            tpl = next((t for t in templates if t.get("name") == selected_tpl), None)
            if tpl:
                default_topic = tpl.get("content", "")

        # 学習ログから引用する機能
        learning_logs = load_json("learning")
        if learning_logs:
            log_options = ["学習ログから選ばない"] + [f"{l.get('date','')} - {l.get('learned','')[:30]}..." for l in reversed(learning_logs[-10:])]
            selected_log = st.selectbox("🧠 学習ログから引用", log_options)
            if selected_log != "学習ログから選ばない":
                idx = log_options.index(selected_log) - 1
                selected_log_data = list(reversed(learning_logs[-10:]))[idx]
                default_topic = f"""【今日学んだこと】{selected_log_data.get('learned', '')}
【ハマったこと・解決したこと】{selected_log_data.get('struggled', '')}
【一番の気づき】{selected_log_data.get('insight', '')}"""

        topic = st.text_area(
            "投稿したいトピックや内容のメモ",
            value=default_topic,
            height=120,
            placeholder="例：リスト内包表記を初めて使った。forループより短く書けることがわかった。最初は読みにくかったけど慣れてきた。"
        )

        col_opt1, col_opt2 = st.columns(2)
        with col_opt1:
            add_url = st.checkbox("ブログURLを末尾に添付", value=False)
            if phase == "1" and add_url:
                st.caption("⚠️ フェーズ1ではURL添付はアルゴリズム上不利になる場合があります")
        with col_opt2:
            num_patterns = st.selectbox("生成パターン数", [3, 5], index=0)

        generate_btn = st.button("🪄 文案を生成する", use_container_width=True, type="primary")

    with col_right:
        st.markdown("<div class='card'><div class='card-title'>💡 モード別のコツ</div>", unsafe_allow_html=True)

        if "学習記録" in post_mode:
            st.markdown("""
- **具体的な体験**を書く（「〜できた」「〜でハマった」）
- **解決した方法**まで書くと価値が上がる
- 「初心者あるある」は共感を呼びやすい
- でっち上げの数字・情報は絶対に使わない
""")
        elif "Tips" in post_mode:
            st.markdown("""
- **自分が実際に知っていること**だけ書く
- 「知らなかった頃の自分」に向けて書く
- 具体的なコード例や手順があると強い
- 正確性が不安なら生成後にファクトチェックを使う
""")
        elif "共感" in post_mode:
            st.markdown("""
- **「あるある」「わかる」**を引き出す書き方
- 疑問形で終わるとリプライが来やすい
- Python学習中の人が感じる感情に寄り添う
- 正解がない話題は気軽に投稿できる
""")
        else:
            st.markdown("""
- 記事の「一番おいしい部分」だけ切り出す
- リンクだけ貼るのはNG・価値を先に提供する
- 「詳しくは→」は自然な流れで添える
- フェーズ2でのみ推奨
""")
        st.markdown("</div>", unsafe_allow_html=True)

        # テンプレート保存
        with st.expander("📋 現在の内容をテンプレート保存"):
            tpl_name = st.text_input("テンプレート名")
            if st.button("保存する"):
                if tpl_name and topic:
                    templates = load_json("templates")
                    templates.append({"name": tpl_name, "content": topic, "created": today.isoformat()})
                    save_json("templates", templates)
                    st.success(f"「{tpl_name}」を保存しました！")
                    st.rerun()

    # 生成実行
    if generate_btn and topic:
        if not online:
            st.error("⚠️ オフラインのため生成できません。")
        else:
            url_text = f"\n{blog_url}" if add_url and blog_url else ""

            # モード別プロンプト設定
            if "学習記録" in post_mode:
                mode_instruction = """
投稿モード：学習記録型
- 「今日〜ができた」「〜でハマった」という一人称の体験談として書く
- 読んだ人が「わかる！」「自分も同じだった」と感じる表現を使う
- 解決策や気づきがあれば必ず含める
- トピックに書かれていない情報・数字・コードは絶対に作り上げない
- 共感を呼ぶ「初心者あるある」の表現を活用する
"""
            elif "Tips" in post_mode:
                mode_instruction = """
投稿モード：Tips型
- 「知って得する情報」として書く
- トピックに含まれる具体的な情報をそのまま活かす
- でっち上げの数字・手順・コードは絶対に使わない
- 「知らなかった頃の自分」に向けた語り口にする
- 情報の正確性を最優先にする（不確かな情報は含めない）
"""
            elif "共感" in post_mode:
                mode_instruction = """
投稿モード：共感・問いかけ型
- Python学習中の人が「わかる！」と感じる内容にする
- 疑問形や「〜な人いる？」という表現でエンゲージメントを高める
- 正解がない話題・感情の話を中心にする
- 作り話や誇張はしない
"""
            else:
                mode_instruction = f"""
投稿モード：ブログ記事連動型
- 記事の一番価値ある部分を切り出して投稿する
- リンクだけ貼るのではなく、投稿単体でも価値を提供する
- 「詳しくはブログで」という流れを自然に作る
- ブログURL：{blog_url if blog_url else '（未設定）'}
"""

            phase_instruction = (
                "フェーズ1（フォロワー獲得）：ブログへの誘導は不要。X上で価値が完結する投稿を作る。外部リンクは含めない。"
                if phase == "1" else
                "フェーズ2（ブログ誘導）：投稿単体でも価値を提供しつつ、自然にブログへ誘導する流れを作る。"
            )

            with st.spinner("文案を生成中..."):
                prompt = f"""
あなたは日本語X(Twitter)の投稿専門家です。
ブログジャンル：{genre}
キャラクター・トーン：{character if character else 'フレンドリーで親しみやすい。難しい技術用語は噛み砕いて説明する。絵文字を1〜2個使う。'}

{mode_instruction}

{phase_instruction}

以下のトピックについて、X投稿文案を{num_patterns}パターン作成してください。

トピック：
{topic}

絶対に守るルール：
- 各パターンは必ず140文字以内（URLを除く）
- トピックに書かれていない事実・数字・手順を作り上げない
- 日本語で自然な口調
- ハッシュタグを2〜3個含める
- 1文は30文字以内を目安に
- 宣伝っぽい言い回しをしない

出力形式：
【パターン1】
（本文）
#ハッシュタグ1 #ハッシュタグ2

【パターン2】
...
"""
                raw = call_gemini(prompt)
                st.session_state["generated_tweets"] = raw
                st.session_state["url_to_add"] = url_text
                st.session_state["last_topic"] = topic

    elif generate_btn and not topic:
        st.warning("トピックを入力してください。")

    # 生成結果の表示
    if st.session_state.get("generated_tweets"):
        raw  = st.session_state["generated_tweets"]
        url_suffix = st.session_state.get("url_to_add", "")

        st.markdown("---")
        st.markdown("#### 📝 生成された文案")

        import re
        patterns = re.split(r'【パターン\d+】', raw)
        patterns = [p.strip() for p in patterns if p.strip()]

        history_list = load_json("history")
        favorites_list = load_json("favorites")

        for i, pat in enumerate(patterns):
            full_text = pat + url_suffix
            char_count = len(full_text)

            if char_count <= 120:
                char_class = "char-ok"
                char_label = "✅"
            elif char_count <= 140:
                char_class = "char-warn"
                char_label = "⚠️"
            else:
                char_class = "char-over"
                char_label = "❌"

            st.markdown(f"<div class='tweet-box'>{full_text}</div>", unsafe_allow_html=True)

            col_c, col_score, col_copy, col_fav, col_hist, col_fact = st.columns([1, 2, 1, 1, 1, 1])

            with col_c:
                st.markdown(f"<span class='{char_class}'>{char_label} {char_count}/140</span>", unsafe_allow_html=True)

            with col_score:
                score = 0
                checks = []
                if any(c in pat for c in ["？", "?", "ですか", "ますか"]):
                    score += 20; checks.append("疑問形✓")
                if any(c.isdigit() for c in pat):
                    score += 20; checks.append("数字✓")
                if any(w in pat for w in ["実は", "知ってた", "衝撃", "驚き", "やばい", "すごい", "できた", "ハマった", "わかった"]):
                    score += 20; checks.append("共感語✓")
                if "#" in pat:
                    score += 20; checks.append("ハッシュタグ✓")
                if char_count <= 120:
                    score += 20; checks.append("文字数最適✓")

                bar_color = "#00ba7c" if score >= 60 else "#ffd700" if score >= 40 else "#f4212e"
                st.markdown(
                    f"<div style='font-size:12px;color:#8b8fa8;'>スコア: <b style='color:{bar_color}'>{score}/100</b> "
                    f"{'・'.join(checks)}</div>",
                    unsafe_allow_html=True
                )

            with col_copy:
                if st.button("📋 コピー", key=f"copy_{i}"):
                    st.code(full_text, language=None)
                    st.info("↑ 上のテキストを選択してコピーしてください")

            with col_fav:
                if st.button("⭐ お気に入り", key=f"fav_{i}"):
                    favorites_list.append({
                        "text": full_text,
                        "date": today.isoformat(),
                        "score": score
                    })
                    save_json("favorites", favorites_list)
                    st.success("保存しました！")

            with col_hist:
                if st.button("📌 履歴保存", key=f"hist_{i}"):
                    history_list.append({
                        "text": full_text,
                        "date": today.isoformat(),
                        "score": score,
                        "topic": st.session_state.get("last_topic", "")
                    })
                    save_json("history", history_list)
                    st.success("保存しました！")

            with col_fact:
                if st.button("🔍 確認", key=f"fact_{i}"):
                    if online:
                        with st.spinner("ファクトチェック中..."):
                            fact_prompt = f"""
以下のX投稿文を技術的・事実的な観点でチェックしてください。

投稿文：
{pat}

チェック項目：
1. 技術的な誤りや不正確な情報はないか
2. 誇張・でっち上げと思われる表現はないか
3. 初心者が誤解しそうな表現はないか

出力形式：
【判定】問題なし／要修正／要注意
【コメント】（2〜3行で簡潔に）
【修正提案】（問題がある場合のみ）
"""
                            fact_result = call_gemini(fact_prompt)
                            st.session_state[f"fact_{i}"] = fact_result
                    else:
                        st.error("オフラインのため利用できません。")

            if st.session_state.get(f"fact_{i}"):
                result_text = st.session_state[f"fact_{i}"]
                css_class = "factcheck-ok" if "問題なし" in result_text else "factcheck-warn"
                st.markdown(f"<div class='{css_class}'>{result_text}</div>", unsafe_allow_html=True)

            st.markdown("---")

        if x_api_key:
            st.markdown("#### 🚀 X APIで直接投稿")
            st.info("X APIキーが設定されています。自動投稿機能は将来のアップデートで追加予定です。")
        else:
            st.markdown(
                "<div style='color:#8b8fa8;font-size:13px;'>💡 X Developer Accountを取得してAPIキーを設定すると、直接投稿が可能になります。</div>",
                unsafe_allow_html=True
            )

    # お気に入り一覧
    st.markdown("---")
    with st.expander("⭐ お気に入り一覧"):
        favs = load_json("favorites")
        if not favs:
            st.info("お気に入りはまだありません。")
        else:
            for idx, fav in enumerate(reversed(favs)):
                st.markdown(f"<div class='tweet-box'>{fav.get('text','')}</div>", unsafe_allow_html=True)
                col_fa, col_fd, col_fdel = st.columns([2, 2, 1])
                with col_fa:
                    st.caption(f"📅 {fav.get('date','')}　スコア: {fav.get('score',0)}/100")
                with col_fdel:
                    if st.button("🗑️", key=f"del_fav_{idx}"):
                        favs.pop(len(favs) - 1 - idx)
                        save_json("favorites", favs)
                        st.rerun()

    with st.expander("📜 投稿履歴"):
        hist = load_json("history")
        if not hist:
            st.info("履歴はまだありません。")
        else:
            for idx, h in enumerate(reversed(hist)):
                st.markdown(f"<div class='tweet-box'>{h.get('text','')}</div>", unsafe_allow_html=True)
                col_ha, col_hd = st.columns([3, 1])
                with col_ha:
                    st.caption(f"📅 {h.get('date','')}　スコア: {h.get('score',0)}/100　テーマ: {h.get('topic','')[:30]}")
                with col_hd:
                    if st.button("🗑️ 削除", key=f"del_hist_{idx}"):
                        hist.pop(len(hist) - 1 - idx)
                        save_json("history", hist)
                        st.rerun()

# ═══════════════════════════════════════════
# TAB 3: カレンダー
# ═══════════════════════════════════════════
with tabs[2]:
    st.markdown("### 📅 投稿カレンダー")

    cal_data = load_json_dict("calendar") if isinstance(load_json("calendar"), list) else load_json_dict("calendar")
    if not isinstance(cal_data, dict):
        cal_data = {}

    today = datetime.date.today()
    col_cy, col_cm = st.columns([2, 2])
    with col_cy:
        year = st.number_input("年", min_value=2024, max_value=2030, value=today.year)
    with col_cm:
        month = st.number_input("月", min_value=1, max_value=12, value=today.month)

    cal_matrix = cal_module.monthcalendar(int(year), int(month))
    day_names  = ["月", "火", "水", "木", "金", "土", "日"]

    st.markdown("#### 投稿スケジュール")

    cols = st.columns(7)
    for i, d in enumerate(day_names):
        color = "#1d9bf0" if i < 5 else "#f4212e" if i == 6 else "#ffd700"
        cols[i].markdown(f"<div style='text-align:center;font-weight:700;color:{color};'>{d}</div>", unsafe_allow_html=True)

    for week in cal_matrix:
        cols = st.columns(7)
        for i, day in enumerate(week):
            if day == 0:
                cols[i].markdown("")
                continue
            date_key  = f"{int(year):04d}-{int(month):02d}-{day:02d}"
            has_post  = date_key in cal_data
            is_today  = (day == today.day and int(month) == today.month and int(year) == today.year)

            bg    = "#1d3a5f" if has_post else "#1d2a1d" if is_today else "#1a1d27"
            border = "2px solid #1d9bf0" if is_today else "1px solid #2a2d3a"
            dot   = "🔵" if has_post else ""

            if cols[i].button(f"{day}{dot}", key=f"cal_{date_key}"):
                st.session_state["selected_cal_date"] = date_key

    selected = st.session_state.get("selected_cal_date")
    if selected:
        st.markdown(f"---\n#### 📌 {selected} の投稿予定")
        existing = cal_data.get(selected, [])

        new_plan = st.text_area("投稿内容・メモを追加", height=80, placeholder="例：14:00 - PythonのTips投稿、夜 - AI記事シェア")
        col_add, col_clear = st.columns([1, 1])
        with col_add:
            if st.button("✅ 追加", key="cal_add"):
                if new_plan:
                    if selected not in cal_data:
                        cal_data[selected] = []
                    cal_data[selected].append({"text": new_plan, "time": datetime.datetime.now().isoformat()})
                    save_json("calendar", cal_data)
                    st.success("追加しました！")
                    st.rerun()
        with col_clear:
            if st.button("🗑️ この日の予定を削除", key="cal_clear"):
                if selected in cal_data:
                    del cal_data[selected]
                    save_json("calendar", cal_data)
                    st.success("削除しました")
                    st.rerun()

        if existing:
            for item in existing:
                if isinstance(item, dict):
                    st.markdown(f"- {item.get('text','')}")
                else:
                    st.markdown(f"- {item}")

# ═══════════════════════════════════════════
# TAB 4: ネタメモ帳
# ═══════════════════════════════════════════
with tabs[3]:
    st.markdown("### 📒 ブログ・ツイートネタメモ帳")

    CATEGORIES = ["Python", "AI・機械学習", "科学", "IT時事", "日記・備忘録", "その他"]

    col_ml, col_mr = st.columns([3, 2])

    with col_ml:
        memo_title    = st.text_input("ネタタイトル", placeholder="例：リスト内包表記でハマったこと")
        memo_body     = st.text_area("詳細メモ", height=100, placeholder="気になった点、記事にしたいポイントなど...")
        memo_category = st.selectbox("カテゴリ", CATEGORIES)
        memo_type     = st.radio("種別", ["ブログ記事ネタ", "Xツイートネタ", "両方"], horizontal=True)

        col_ma, col_mb = st.columns(2)
        with col_ma:
            if st.button("📝 メモを追加", use_container_width=True, type="primary"):
                if memo_title:
                    memos = load_json("memo")
                    memos.append({
                        "title": memo_title,
                        "body": memo_body,
                        "category": memo_category,
                        "type": memo_type,
                        "date": today.isoformat(),
                        "done": False
                    })
                    save_json("memo", memos)
                    st.success(f"「{memo_title}」を追加しました！")
                    st.rerun()
                else:
                    st.warning("タイトルを入力してください。")

        with col_mb:
            if st.button("🤖 AIでネタ提案", use_container_width=True):
                if not online:
                    st.error("オフラインのため利用できません。")
                else:
                    settings = get_settings()
                    genre = settings.get("genre", "Python・AI・科学・日記")
                    with st.spinner("ネタ提案中..."):
                        prompt = f"""
ブログジャンル：{genre}
今日の日付：{today.strftime('%Y年%m月%d日')}
対象読者：Python初心者・プログラミング学習中の人

このブログ・Xアカウントにぴったりの記事・投稿ネタを5つ提案してください。
「自分もPythonを学習中」という立場から発信できる内容を優先してください。

各ネタは：
- タイトル案（クリックされやすい・共感を呼ぶ）
- 一言説明（なぜ今書くべきか・なぜ初心者目線が活きるか）
- カテゴリ（Python/AI・機械学習/科学/IT時事/日記）
- 種別（Xツイートネタ/ブログ記事ネタ/両方）

箇条書きで。
"""
                        suggestions = call_gemini(prompt)
                        st.session_state["memo_suggestions"] = suggestions

    with col_mr:
        if st.session_state.get("memo_suggestions"):
            st.markdown("<div class='card'><div class='card-title'>💡 AIのネタ提案</div>", unsafe_allow_html=True)
            st.markdown(st.session_state["memo_suggestions"])
            st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### 📋 メモ一覧")

    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        filter_cat  = st.selectbox("カテゴリで絞り込み", ["すべて"] + CATEGORIES)
    with col_f2:
        filter_type = st.selectbox("種別で絞り込み", ["すべて", "ブログ記事ネタ", "Xツイートネタ", "両方"])
    with col_f3:
        filter_done = st.selectbox("ステータス", ["未完了のみ", "完了のみ", "すべて"])

    memos = load_json("memo")
    filtered = memos
    if filter_cat != "すべて":
        filtered = [m for m in filtered if m.get("category") == filter_cat]
    if filter_type != "すべて":
        filtered = [m for m in filtered if m.get("type") == filter_type]
    if filter_done == "未完了のみ":
        filtered = [m for m in filtered if not m.get("done", False)]
    elif filter_done == "完了のみ":
        filtered = [m for m in filtered if m.get("done", False)]

    if not filtered:
        st.info("メモがありません。")
    else:
        for idx, memo in enumerate(reversed(filtered)):
            real_idx = len(memos) - 1 - memos[::-1].index(memo)
            done     = memo.get("done", False)

            with st.container():
                col_m1, col_m2, col_m3, col_m4, col_m5 = st.columns([3, 1, 1, 1, 1])
                with col_m1:
                    title_text = f"~~{memo.get('title','')}~~" if done else memo.get("title","")
                    st.markdown(f"**{title_text}**")
                    if memo.get("body"):
                        st.caption(memo.get("body","")[:80] + ("..." if len(memo.get("body","")) > 80 else ""))
                with col_m2:
                    cat = memo.get("category","")
                    badge_color = {
                        "Python":"badge-blue","AI・機械学習":"badge-gold","科学":"badge-green",
                        "IT時事":"badge-red","日記・備忘録":"badge-blue","その他":"badge-blue"
                    }.get(cat,"badge-blue")
                    st.markdown(f"<span class='badge {badge_color}'>{cat}</span>", unsafe_allow_html=True)
                    st.caption(memo.get("date",""))
                with col_m3:
                    label = "↩️ 戻す" if done else "✅ 完了"
                    if st.button(label, key=f"memo_done_{idx}"):
                        memos[real_idx]["done"] = not done
                        save_json("memo", memos)
                        st.rerun()
                with col_m4:
                    # 投稿作成タブへの連携ボタン
                    if st.button("✍️ 投稿化", key=f"memo_post_{idx}"):
                        st.session_state["memo_to_post"] = memo.get("title","") + "\n" + memo.get("body","")
                        st.success("投稿作成タブのトピック欄に設定しました！「投稿作成」タブを開いてください。")
                with col_m5:
                    if st.button("🗑️", key=f"memo_del_{idx}"):
                        memos.pop(real_idx)
                        save_json("memo", memos)
                        st.rerun()
                st.markdown("<hr style='margin:6px 0;border-color:#2a2d3a;'>", unsafe_allow_html=True)

# ═══════════════════════════════════════════
# TAB 5: 学習ログ
# ═══════════════════════════════════════════
with tabs[4]:
    st.markdown("### 🧠 学習ログ")
    st.caption("Google AI Studio / Gemini での学習内容を記録し、X投稿のネタに変換します。")

    # 推奨プロンプト表示
    with st.expander("📋 Google AI / Gemini で使える「学習まとめプロンプト」"):
        st.markdown("学習が終わったら、以下のプロンプトをそのままコピーしてGemini/AI Studioに貼り付けてください。")
        st.code("""今日の学習内容を以下の形式でまとめてください。

【今日学んだこと】（1行・具体的に）
【ハマったこと・解決したこと】（あれば・なければ「なし」）
【一番の気づき】（初心者目線で・1〜2行）
【Xに投稿するなら】（140文字以内・体験談として・ハッシュタグ2〜3個付き）

出力はこの4項目だけにしてください。余分な説明は不要です。""", language=None)
        st.info("💡 このプロンプトをAI Studioのシステムプロンプトに登録しておくと、毎回貼らずに済みます。")

    st.markdown("---")
    st.markdown("#### 📝 学習ログを記録する")

    with st.expander("📥 Xquik/TweetClawエクスポートから取り込む"):
        st.caption("確認済みのX投稿を学習ログとして取り込み、投稿作成タブの引用元にできます。CSV、JSON、JSONL、NDJSONに対応しています。")
        tweetclaw_file = st.file_uploader(
            "Xquik/TweetClawエクスポート",
            type=["csv", "json", "jsonl", "ndjson"],
            key="tweetclaw_learning_upload"
        )
        if tweetclaw_file is not None:
            try:
                imported_logs = load_xquik_learning_logs(
                    tweetclaw_file.name,
                    tweetclaw_file.getvalue(),
                )
            except ExportImportError as e:
                imported_logs = []
                st.error(f"読み込みに失敗しました: {e}")

            if imported_logs:
                st.success(f"{len(imported_logs)}件の投稿を学習ログ候補として読み込みました。")
                preview = imported_logs[0]
                st.markdown(f"**プレビュー:** {preview.get('ai_draft', '')[:140]}")
                if st.button("学習ログに追加", key="tweetclaw_learning_save"):
                    logs = load_json("learning")
                    logs, added = merge_learning_logs(logs, imported_logs)
                    save_json("learning", logs)
                    st.success(f"{added}件を追加しました。")
                    st.rerun()
            elif tweetclaw_file is not None:
                st.warning("取り込める投稿テキストが見つかりませんでした。")

    col_ll, col_lr = st.columns([3, 2])

    with col_ll:
        st.markdown("**Google AI / Geminiの出力をそのまま貼り付け（または手動入力）**")

        learned  = st.text_area("今日学んだこと", height=70, placeholder="例：Pythonのリスト内包表記を初めて使った。forループより短く書けることがわかった。")
        struggled = st.text_area("ハマったこと・解決したこと", height=70, placeholder="例：最初は読み方がわからなかったが、「式 for 変数 in リスト」の順番で読むとわかった。")
        insight  = st.text_area("一番の気づき", height=70, placeholder="例：Pythonは「短く書ける」より「読みやすく書ける」ことの方が大事だと気づいた。")
        ai_draft = st.text_area("AIが提案した投稿文（あれば）", height=70, placeholder="AIが出力した投稿案をここに貼り付けると、投稿作成タブでそのまま使えます。")

        log_date = st.date_input("学習日", value=today)

        col_ls1, col_ls2 = st.columns(2)
        with col_ls1:
            if st.button("💾 学習ログを保存", use_container_width=True, type="primary"):
                if learned:
                    logs = load_json("learning")
                    logs.append({
                        "date": log_date.isoformat(),
                        "learned": learned,
                        "struggled": struggled,
                        "insight": insight,
                        "ai_draft": ai_draft,
                        "created": datetime.datetime.now().isoformat()
                    })
                    save_json("learning", logs)
                    st.success("学習ログを保存しました！")
                    st.rerun()
                else:
                    st.warning("「今日学んだこと」を入力してください。")

        with col_ls2:
            if st.button("✍️ 投稿文を生成する", use_container_width=True):
                if not online:
                    st.error("オフラインのため利用できません。")
                elif not learned:
                    st.warning("「今日学んだこと」を入力してください。")
                else:
                    settings = get_settings()
                    character = settings.get("character", "")
                    with st.spinner("投稿文を生成中..."):
                        prompt = f"""
あなたは日本語X(Twitter)の投稿専門家です。
キャラクター：{character if character else 'フレンドリーで親しみやすい。Python学習中の初心者目線。絵文字を1〜2個使う。'}

以下の学習記録をもとに、X投稿文案を3パターン作成してください。

【今日学んだこと】{learned}
【ハマったこと・解決したこと】{struggled if struggled else 'なし'}
【一番の気づき】{insight if insight else 'なし'}

絶対に守るルール：
- 各パターンは140文字以内
- 上記の学習記録に書かれていない情報・数字・コードは作り上げない
- 一人称の体験談として書く（「〜できた」「〜でハマった」）
- 読んだ人が「わかる！」と感じる表現を使う
- ハッシュタグを2〜3個含める（#Python #Python初心者 #プログラミング学習 など）
- 宣伝っぽい言い回しをしない

出力形式：
【パターン1】
（本文）
#ハッシュタグ

【パターン2】
...
"""
                        result = call_gemini(prompt)
                        st.session_state["learning_generated"] = result

    with col_lr:
        st.markdown("<div class='card'><div class='card-title'>💡 学習ログ活用のコツ</div>", unsafe_allow_html=True)
        st.markdown("""
**毎日の流れ（推奨）**

1. Pythonを学ぶ
2. Gemini/AI Studioで質問・整理
3. まとめプロンプトで4項目を出力
4. ここに貼り付けて保存
5. 投稿文を生成→Xに投稿

**ポイント**
- 「学んだこと」は小さくてもOK
- ハマった経験は特に価値が高い
- 毎日続けることが最重要
- AIが作った文でも自分の言葉で確認してから投稿する
""")
        st.markdown("</div>", unsafe_allow_html=True)

    # 生成結果表示
    if st.session_state.get("learning_generated"):
        st.markdown("---")
        st.markdown("#### 📝 生成された投稿文案")
        raw = st.session_state["learning_generated"]

        import re
        patterns = re.split(r'【パターン\d+】', raw)
        patterns = [p.strip() for p in patterns if p.strip()]

        for i, pat in enumerate(patterns):
            char_count = len(pat)
            if char_count <= 120:
                char_class = "char-ok"; char_label = "✅"
            elif char_count <= 140:
                char_class = "char-warn"; char_label = "⚠️"
            else:
                char_class = "char-over"; char_label = "❌"

            st.markdown(f"<div class='tweet-box'>{pat}</div>", unsafe_allow_html=True)
            col_lc1, col_lc2, col_lc3 = st.columns([1, 1, 2])
            with col_lc1:
                st.markdown(f"<span class='{char_class}'>{char_label} {char_count}/140</span>", unsafe_allow_html=True)
            with col_lc2:
                if st.button("📋 コピー", key=f"log_copy_{i}"):
                    st.code(pat, language=None)
                    st.info("↑ 上のテキストを選択してコピーしてください")
            with col_lc3:
                if st.button("⭐ お気に入りに保存", key=f"log_fav_{i}"):
                    favs = load_json("favorites")
                    favs.append({"text": pat, "date": today.isoformat(), "score": 0})
                    save_json("favorites", favs)
                    st.success("保存しました！")
            st.markdown("---")

    # 学習ログ一覧
    st.markdown("#### 📚 学習ログ一覧")
    logs = load_json("learning")
    if not logs:
        st.info("学習ログはまだありません。上のフォームから記録してみましょう。")
    else:
        for idx, log in enumerate(reversed(logs)):
            with st.expander(f"📅 {log.get('date','')}　{log.get('learned','')[:40]}..."):
                st.markdown(f"**今日学んだこと：** {log.get('learned','')}")
                if log.get('struggled'):
                    st.markdown(f"**ハマったこと：** {log.get('struggled','')}")
                if log.get('insight'):
                    st.markdown(f"**気づき：** {log.get('insight','')}")
                if log.get('ai_draft'):
                    st.markdown(f"**AIの投稿案：**")
                    st.markdown(f"<div class='learning-box'>{log.get('ai_draft','')}</div>", unsafe_allow_html=True)

                col_ld1, col_ld2 = st.columns([1, 4])
                with col_ld1:
                    if st.button("🗑️ 削除", key=f"log_del_{idx}"):
                        real_idx = len(logs) - 1 - idx
                        logs.pop(real_idx)
                        save_json("learning", logs)
                        st.rerun()
                with col_ld2:
                    if st.button("✍️ この記録から投稿作成", key=f"log_post_{idx}"):
                        st.session_state["memo_to_post"] = f"【今日学んだこと】{log.get('learned','')}\n【ハマったこと】{log.get('struggled','')}\n【気づき】{log.get('insight','')}"
                        st.success("投稿作成タブのトピック欄に設定しました！「投稿作成」タブを開いてください。")

# ═══════════════════════════════════════════
# TAB 6: 設定
# ═══════════════════════════════════════════
with tabs[5]:
    st.markdown("### ⚙️ 設定")

    settings = get_settings()

    # ── フェーズ設定 ──
    st.markdown("#### 📈 現在のフェーズ設定")
    st.caption("フォロワー数の状況に合わせて手動で切り替えてください。")

    current_phase = settings.get("phase", "1")
    col_ph1, col_ph2 = st.columns(2)
    with col_ph1:
        phase_select = st.radio(
            "現在のフェーズ",
            ["フェーズ1：フォロワー獲得モード（ブログ誘導なし）", "フェーズ2：ブログ誘導モード"],
            index=0 if current_phase == "1" else 1
        )
    with col_ph2:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("**フェーズ1**（〜フォロワー300人目安）")
        st.markdown("X単体で価値が完結する投稿を重視。ブログ誘導なし。まずは「この人は○○の人」と認識されることを目指す。")
        st.markdown("---")
        st.markdown("**フェーズ2**（フォロワー300人〜）")
        st.markdown("投稿でブログへ自然に誘導。「詳しくはブログで」の流れを作る。")
        st.markdown("</div>", unsafe_allow_html=True)

    new_phase = "1" if "フェーズ1" in phase_select else "2"

    st.markdown("---")

    # ── Gemini API ──
    st.markdown("#### 🤖 Gemini API設定")
    col_api1, col_api2 = st.columns([3, 1])
    with col_api1:
        gemini_key = st.text_input(
            "Gemini APIキー",
            value=settings.get("gemini_api_key", ""),
            type="password",
            placeholder="AIza..."
        )
    with col_api2:
        st.markdown("<div style='padding-top:28px;'>", unsafe_allow_html=True)
        if st.button("🔌 接続確認", use_container_width=True):
            if not gemini_key:
                st.error("APIキーを入力してください。")
            else:
                with st.spinner("接続確認中..."):
                    try:
                        genai.configure(api_key=gemini_key)
                        test_model    = genai.GenerativeModel("models/gemini-2.5-flash-lite")
                        test_response = test_model.generate_content("テスト接続。「OK」とだけ返してください。")
                        if test_response.text:
                            st.success(f"✅ 接続成功！（応答：{test_response.text.strip()[:20]}）")
                        else:
                            st.warning("⚠️ 応答が空です。")
                    except Exception as e:
                        err = str(e)
                        if "1076" in err or "quota" in err.lower():
                            st.error(f"❌ クォータエラー(1076)：APIの使用制限に達しています。しばらく待ってください。\n{err}")
                        elif "API_KEY_INVALID" in err:
                            st.error("❌ APIキーが無効です。正しいキーを入力してください。")
                        else:
                            st.error(f"❌ 接続失敗：{err}")
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("---")

    # ── ブログ設定 ──
    st.markdown("#### 📝 ブログ設定")
    blog_url = st.text_input(
        "ブログURL",
        value=settings.get("blog_url", ""),
        placeholder="https://yourblog.com"
    )
    genre = st.text_input(
        "ブログジャンル",
        value=settings.get("genre", ""),
        placeholder="Python・AI・科学・日記など"
    )

    st.markdown("---")

    # ── キャラクター・トーン設定 ──
    st.markdown("#### 🎭 キャラクター・トーン設定")
    st.caption("AIが文案を生成する際の口調・キャラクターを自由に設定してください。")
    character = st.text_area(
        "キャラクター設定（プロンプト）",
        value=settings.get("character", ""),
        height=120,
        placeholder="例：フレンドリーで親しみやすい口調。難しい技術用語は噛み砕いて説明する。語尾に「〜ですね」「〜ですよ」をよく使う。絵文字を適度に使う。"
    )

    st.markdown("---")

    # ── SNS設定 ──
    st.markdown("#### 📡 投稿先SNS（将来の拡張用）")
    sns_options = ["X (Twitter)", "Threads", "BlueSky", "その他"]
    sns_targets = st.multiselect(
        "利用予定のSNS",
        sns_options,
        default=settings.get("sns_targets", ["X (Twitter)"])
    )

    st.markdown("---")

    # ── X API設定 ──
    st.markdown("#### 🐦 X (Twitter) API設定（将来用）")
    st.info("💡 X Developer Accountを取得したら、ここにAPIキーを入力することで自動投稿が使えるようになります。")

    with st.expander("X APIキーを入力する（任意）"):
        x_api_key    = st.text_input("API Key",            value=settings.get("x_api_key",""),    type="password")
        x_api_secret = st.text_input("API Secret",         value=settings.get("x_api_secret",""), type="password")
        x_acc_token  = st.text_input("Access Token",       value=settings.get("x_acc_token",""),  type="password")
        x_acc_secret = st.text_input("Access Token Secret",value=settings.get("x_acc_secret",""), type="password")

        if x_api_key:
            st.success("✅ X APIキーが設定されています。投稿作成タブで直接投稿が利用可能になります。")

    st.markdown("---")

    # ── 保存 ──
    if st.button("💾 設定を保存", type="primary", use_container_width=False):
        new_settings = {
            "gemini_api_key": gemini_key,
            "blog_url":       blog_url,
            "genre":          genre,
            "character":      character,
            "sns_targets":    sns_targets,
            "phase":          new_phase,
            "x_api_key":     x_api_key    if 'x_api_key'    in dir() else "",
            "x_api_secret":  x_api_secret if 'x_api_secret' in dir() else "",
            "x_acc_token":   x_acc_token  if 'x_acc_token'  in dir() else "",
            "x_acc_secret":  x_acc_secret if 'x_acc_secret' in dir() else "",
        }
        save_settings(new_settings)
        st.success("✅ 設定を保存しました！")
        st.rerun()

    st.markdown("---")

    # ── データ管理 ──
    st.markdown("#### 🗄️ データ管理")
    col_d1, col_d2 = st.columns(2)
    with col_d1:
        with st.expander("⚠️ 全データをリセット"):
            st.warning("投稿履歴・お気に入り・メモ・カレンダー・学習ログが全て削除されます。")
            if st.button("🗑️ 全データを削除する", type="secondary"):
                for key in ["history","favorites","memo","calendar","templates","learning"]:
                    save_json(key, [] if key != "calendar" else {})
                st.success("削除しました。")
                st.rerun()
    with col_d2:
        st.markdown("<div class='card'><div class='card-title'>📊 データ使用量</div>", unsafe_allow_html=True)
        for key, path in FILES.items():
            if path.exists() and key != "settings":
                size = path.stat().st_size
                st.caption(f"{key}: {size:,} bytes")
        st.markdown("</div>", unsafe_allow_html=True)

# ─────────────────────────────────────────
# フッター
# ─────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<div style='text-align:center;color:#8b8fa8;font-size:12px;padding:8px;'>"
    "🐦 X投稿ダッシュボード　|　Powered by Gemini AI　|　v2.0.0"
    "</div>",
    unsafe_allow_html=True
)
