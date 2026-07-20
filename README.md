# 🐦 X 投稿ダッシュボード

Gemini AIを使ったX(Twitter)投稿支援ツールです。

---

## 🚀 セットアップ手順

### 1. フォルダをPCに配置
このフォルダをどこか好きな場所に置いてください。
例：`C:\Users\あなたの名前\Desktop\twitter_dashboard\`

### 2. ライブラリのインストール（初回のみ）
コマンドプロンプトまたはCursorのターミナルで：
```
pip install streamlit google-generativeai python-dotenv pandas
```

### 3. 起動
`start.bat` をダブルクリックするだけ！
ブラウザが自動で開きます。

---

## ⚙️ 初期設定

起動後、**設定タブ**を開いて：
1. **Gemini APIキー** を入力 → 「接続確認」ボタンで動作確認
2. **ブログURL** を入力（投稿末尾に自動添付されます）
3. **ブログジャンル** を確認・修正
4. **キャラクター設定** を自分好みに記述
5. **設定を保存** ボタンをクリック

---

## 📋 機能一覧

| タブ | 機能 |
|------|------|
| 📊 ダッシュボード | トレンド分析・投稿時間・戦略・週次レポート・投稿頻度グラフ |
| ✍️ 投稿作成 | 文案生成・文字数カウント・ハッシュタグ・スコアリング・履歴保存・お気に入り |
| 📅 カレンダー | 投稿スケジュール管理 |
| 📒 ネタメモ帳 | ブログ・ツイートネタ管理・カテゴリ分類・AIネタ提案 |
| ⚙️ 設定 | APIキー管理・キャラクター設定・将来のX API設定 |

---

## 📥 Xquik/TweetClawエクスポートの取り込み

学習ログタブから、[Xquik](https://xquik.com) APIのレスポンスまたは
[TweetClaw](https://github.com/Xquik-dev/tweetclaw)で確認したX投稿データを
CSV、JSON、JSONL、NDJSON形式で取り込めます。

取り込んだ投稿は学習ログとして保存され、投稿作成タブの
「学習ログから引用」で再利用できます。自動投稿は行わず、投稿前に内容を
確認するための文脈として扱います。

対応する主な列名:

- 本文: `text`, `full_text`, `tweet_text`, `content`, `body`
- 日付: `created_at`, `createdAt`, `timestamp`, `date`
- 投稿者: `author_username`, `username`, `screen_name`, `author`

Xquik is an independent third-party service. Not affiliated with X Corp.
"Twitter" and "X" are trademarks of X Corp.

---

## 🔮 将来の拡張

X Developer Accountを取得したら：
1. 設定タブの「X API設定」にキーを入力
2. 保存するだけで自動投稿機能が解放されます

---

## 📁 ファイル構成

```
twitter_dashboard/
├── app.py              ← メインアプリ
├── start.bat           ← 起動ファイル（ダブルクリック）
├── requirements.txt    ← 必要ライブラリ
├── .env.example        ← APIキーサンプル。exampleを消してください。
├── README.md           ← この説明書
└── data/               ← 自動生成される保存データフォルダ
```

---

## ❓ よくあるエラー

**「streamlit は認識されていません」**
→ `pip install streamlit` を実行してください

**「1076エラー / quota」**
→ Gemini APIの無料枠の上限に達しています。しばらく待ってから再試行してください

**ブラウザが開かない**
→ ブラウザで `http://localhost:8501` を手動で開いてください
