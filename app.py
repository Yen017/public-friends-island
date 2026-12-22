import os
import json
import sqlite3
from datetime import datetime, timezone, timedelta
from flask import Flask, request, jsonify, send_from_directory


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "friends.db")

app = Flask(__name__)

DEFAULT_FRIENDS_LETTER = (
    "這是 Friends Island 公開範本版的共用示範信件。\n"
    "正式部署時，可透過後台編輯或自行替換內容。"
)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS friends (
            user_id TEXT PRIMARY KEY,
            sort_order INTEGER DEFAULT 99,
            display_name TEXT NOT NULL,
            emoji TEXT DEFAULT '🌴',
            default_appearance TEXT NOT NULL,
            custom_appearance TEXT NOT NULL,
            daily_action TEXT DEFAULT '',
            bio TEXT DEFAULT '',
            yen_note TEXT DEFAULT '',
            quiz_question TEXT DEFAULT '',
            quiz_answer TEXT DEFAULT '',
            quiz_keywords TEXT DEFAULT '[]',
            quiz_hint TEXT DEFAULT '',
            quiz_attempts INTEGER DEFAULT 0,
            quiz_completed INTEGER DEFAULT 0,
            skill_type TEXT DEFAULT '',
            unlock_rules TEXT DEFAULT '{}',
            action_logs TEXT DEFAULT '{}',
            letter_unlocked INTEGER DEFAULT 0,
            secret_letter TEXT DEFAULT ''
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS island_settings (
            key TEXT PRIMARY KEY,
            value TEXT DEFAULT ''
        )
    """)
    cur.execute(
        "INSERT OR IGNORE INTO island_settings (key, value) VALUES (?, ?)",
        ("friends_letter", DEFAULT_FRIENDS_LETTER)
    )

    initial_friends = [
        {
            "user_id": "yen",
            "sort_order": 1,
            "display_name": "島主 Yen",
            "emoji": "👑",
            "default_appearance": {"preset": "pompompurin", "skin": "#fde8dc", "hairStyle": "long", "hairColor": "#4a3222", "accessory": "crown", "shirtHex": "#f7dc6f", "pantsHex": "#f7dc6f", "prop": "boba"},
            "daily_action": "在沙灘邊巡島測試新功能",
            "bio": "示範版島主，用來展示島嶼設定與角色互動流程。",
            "yen_note": "歡迎來到 Friends Island 公開範本版！",
            "quiz_question": "示範題目：1 + 1 等於多少？",
            "quiz_answer": "2",
            "quiz_keywords": ["2", "二"],
            "quiz_hint": "提示：數字 2",
            "quiz_completed": 1,
            "skill_type": "yen_host",
            "unlock_rules": {},
            "action_logs": {"open_page": 1},
            "letter_unlocked": 1,
            "secret_letter": "這是一封示範用的島主專屬信件。"
        },
        {
            "user_id": "ts",
            "sort_order": 2,
            "display_name": "TS (Demo)",
            "emoji": "💻",
            "default_appearance": {"preset": "ts_pm", "skin": "#fde8dc", "hairStyle": "shoulder", "hairColor": "#3b2b23", "accessory": "glasses", "shirtHex": "#a8d5ba", "pantsHex": "#faf9f5", "prop": "coffee_mac"},
            "daily_action": "拿著咖啡和筆電在島上測試動畫",
            "bio": "示範島民 TS，保留筆電物件作為螢幕動畫的測試掛載點。",
            "yen_note": "此角色已去識別化，供測試動畫與互動流程使用。",
            "quiz_question": "示範題目：TS 手上拿著哪兩種東西？（填其中一樣即可）",
            "quiz_answer": "咖啡或筆電",
            "quiz_keywords": ["咖啡", "筆電", "mac", "coffee"],
            "quiz_hint": "提示：coffee 或 mac",
            "quiz_completed": 0,
            "skill_type": "laptop_cartoon",
            "unlock_rules": {"fireworks": 1},
            "action_logs": {"open_page": 0},
            "letter_unlocked": 0,
            "secret_letter": "這是一封示範用的 TS 專屬信件。"
        },
        {
            "user_id": "gin",
            "sort_order": 3,
            "display_name": "Gin (Demo)",
            "emoji": "🚀",
            "default_appearance": {"preset": "gin_tester", "skin": "#f2c29b", "hairStyle": "short", "hairColor": "#1e1c1c", "accessory": "none", "shirtHex": "#1c1e21", "pantsHex": "#25282c", "prop": "bazooka"},
            "daily_action": "在島上發射測試煙火",
            "bio": "示範島民 Gin，用來示範煙火互動特效。",
            "yen_note": "此角色已去識別化，作為互動測試 NPC 範例。",
            "quiz_question": "示範題目：Gin 的道具會發射什麼？（兩個字）",
            "quiz_answer": "煙火",
            "quiz_keywords": ["煙火", "fireworks"],
            "quiz_hint": "提示：晚上放的亮晶晶特效",
            "quiz_completed": 0,
            "skill_type": "fireworks",
            "unlock_rules": {"yacht_tour": 1},
            "action_logs": {"open_page": 0, "fireworks": 0, "sunset_fireworks": 0},
            "letter_unlocked": 0,
            "secret_letter": "這是一封示範用的 Gin 專屬信件。"
        }
    ]

    seed_version = "public-demo-v1"
    ver_row = cur.execute("SELECT value FROM island_settings WHERE key = 'seed_version'").fetchone()
    should_sync_content = (ver_row is None or ver_row["value"] != seed_version)

    for item in initial_friends:
        cur.execute("""
            INSERT OR IGNORE INTO friends (
                user_id, sort_order, display_name, emoji,
                default_appearance, custom_appearance, daily_action,
                bio, yen_note, quiz_question, quiz_answer, quiz_keywords,
                quiz_hint, quiz_attempts, quiz_completed, skill_type,
                unlock_rules, action_logs, letter_unlocked, secret_letter
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?)
        """, (
            item["user_id"], item["sort_order"], item["display_name"], item["emoji"],
            json.dumps(item["default_appearance"], ensure_ascii=False),
            json.dumps(item["default_appearance"], ensure_ascii=False),
            item["daily_action"], item["bio"], item["yen_note"],
            item["quiz_question"], item["quiz_answer"],
            json.dumps(item["quiz_keywords"], ensure_ascii=False),
            item["quiz_hint"], item["quiz_completed"], item["skill_type"],
            json.dumps(item["unlock_rules"], ensure_ascii=False),
            json.dumps(item["action_logs"], ensure_ascii=False),
            item["letter_unlocked"], item["secret_letter"]
        ))

        if should_sync_content:
            cur.execute("""
                UPDATE friends
                SET daily_action = ?,
                    bio = ?,
                    yen_note = ?,
                    quiz_question = ?,
                    quiz_answer = ?,
                    quiz_keywords = ?,
                    quiz_hint = ?,
                    unlock_rules = ?,
                    secret_letter = ?
                WHERE user_id = ?
            """, (
                item["daily_action"],
                item["bio"],
                item["yen_note"],
                item["quiz_question"],
                item["quiz_answer"],
                json.dumps(item["quiz_keywords"], ensure_ascii=False),
                item["quiz_hint"],
                json.dumps(item["unlock_rules"], ensure_ascii=False),
                item["secret_letter"],
                item["user_id"]
            ))

    if should_sync_content:
        cur.execute(
            "INSERT OR REPLACE INTO island_settings (key, value) VALUES ('seed_version', ?)",
            (seed_version,)
        )

    cur.execute(
        "UPDATE island_settings SET value = ? WHERE key = 'friends_letter' AND value LIKE '親愛的好朋友：%'",
        (DEFAULT_FRIENDS_LETTER,)
    )

    conn.commit()
    conn.close()


INVITE_ONLY_HTML = """<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>朋友島｜請使用專屬連結</title>
  <style>
    body {
      margin: 0;
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      background: #faf6ee;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans TC", sans-serif;
      color: #3d3428;
      padding: 24px;
      box-sizing: border-box;
    }
    .card {
      max-width: 420px;
      width: 100%;
      background: #ffffff;
      border-radius: 20px;
      padding: 36px 28px;
      text-align: center;
      box-shadow: 0 10px 30px rgba(61, 52, 40, 0.08);
      border: 1px solid #efe7d6;
    }
    .icon { font-size: 48px; margin-bottom: 12px; }
    h1 { font-size: 20px; margin: 0 0 12px; }
    p { font-size: 15px; line-height: 1.7; margin: 0; color: #6b5e4d; }
    code {
      background: #f3ede0;
      padding: 2px 6px;
      border-radius: 6px;
      font-size: 14px;
      color: #4a3f30;
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="icon">🏝️</div>
    <h1>請使用專屬邀請連結進入</h1>
    <p>這個入口需要透過島主發給你的專屬連結（網址後面帶有 <code>?user=...</code>）才能開啟喔。</p>
  </div>
</body>
</html>
"""


@app.route("/")
@app.route("/friends")
def friends_page():
    user_id = (request.args.get("user") or "").strip().lower()
    if not user_id:
        return INVITE_ONLY_HTML, 403
    conn = get_db()
    row = conn.execute("SELECT 1 FROM friends WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    if not row:
        return INVITE_ONLY_HTML, 403
    return send_from_directory(BASE_DIR, "index.html")


ALLOWED_ASSET_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico"}


@app.route("/assets/<path:filename>")
def serve_island_assets(filename):
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_ASSET_EXTENSIONS:
        return "Not Found", 404
    return send_from_directory(BASE_DIR, filename)



def serialize_friend(row, viewer_id="yen"):
    d = dict(row)
    d["default_appearance"] = json.loads(d["default_appearance"] or "{}")
    d["custom_appearance"] = json.loads(d["custom_appearance"] or "{}")
    d["quiz_keywords"] = json.loads(d["quiz_keywords"] or "[]")
    d["unlock_rules"] = json.loads(d["unlock_rules"] or "{}")
    d["action_logs"] = json.loads(d["action_logs"] or "{}")

    is_host = (viewer_id == "yen")
    if not is_host and not d["quiz_completed"]:
        d["yen_note"] = "🔒 完成首次登島猜題後解鎖 Yen 的備註！"
        d["quiz_answer"] = ""
    if not is_host and not d["letter_unlocked"]:
        d["secret_letter"] = ""
    return d


@app.route("/api/friends", methods=["GET"])
def get_all_friends():
    viewer_id = (request.args.get("viewer") or "").strip().lower()
    conn = get_db()
    rows = conn.execute("SELECT * FROM friends ORDER BY sort_order ASC").fetchall()
    conn.close()
    return jsonify([serialize_friend(r, viewer_id) for r in rows])


@app.route("/api/settings/friends-letter", methods=["GET", "PUT"])
def handle_friends_letter():
    conn = get_db()
    cur = conn.cursor()
    if request.method == "PUT":
        data = request.json or {}
        val = str(data.get("friends_letter", ""))
        cur.execute("INSERT OR REPLACE INTO island_settings (key, value) VALUES ('friends_letter', ?)", (val,))
        conn.commit()
        conn.close()
        return jsonify({"status": "saved", "friends_letter": val})

    row = cur.execute("SELECT value FROM island_settings WHERE key = 'friends_letter'").fetchone()
    conn.close()
    return jsonify({"friends_letter": row["value"] if row else DEFAULT_FRIENDS_LETTER})


@app.route("/api/friends/<user_id>/profile", methods=["PUT"])
def update_own_profile(user_id):
    user_id = user_id.strip().lower()
    data = request.json or {}
    new_name = str(data.get("display_name", "")).strip()
    new_bio = str(data.get("bio", "")).strip()

    conn = get_db()
    cur = conn.cursor()
    if new_name:
        cur.execute("UPDATE friends SET display_name = ?, bio = ? WHERE user_id = ?", (new_name, new_bio, user_id))
    else:
        cur.execute("UPDATE friends SET bio = ? WHERE user_id = ?", (new_bio, user_id))
    conn.commit()
    row = cur.execute("SELECT display_name, bio FROM friends WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    return jsonify({"status": "saved", "display_name": row["display_name"], "bio": row["bio"]})


@app.route("/api/friends/<user_id>/quiz", methods=["POST"])
def submit_friend_quiz(user_id):
    user_id = user_id.strip().lower()
    data = request.json or {}
    raw_guess = str(data.get("answer", "")).strip()
    guess = raw_guess.lower()

    conn = get_db()
    cur = conn.cursor()
    row = cur.execute("SELECT * FROM friends WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "找不到該角色"}), 404

    if row["quiz_completed"]:
        conn.close()
        return jsonify({"correct": True, "completed": True, "yen_note": row["yen_note"], "message": "已經解鎖過囉！"})

    keywords = [k.strip().lower() for k in json.loads(row["quiz_keywords"] or "[]")]
    exact_ans = str(row["quiz_answer"] or "").strip().lower()
    is_correct = bool(guess) and (guess == exact_ans or any(k in guess for k in keywords if k))

    attempts = int(row["quiz_attempts"] or 0) + 1
    if is_correct:
        cur.execute("UPDATE friends SET quiz_attempts = ?, quiz_completed = 1 WHERE user_id = ?", (attempts, user_id))
        conn.commit()
        conn.close()
        return jsonify({"correct": True, "completed": True, "yen_note": row["yen_note"], "message": "🎉 答對了！成功解鎖 Yen 寫給你的"})

    # 記錄答錯的原始內容（含第 1、2、3 次，台灣時間 UTC+8）
    now_tw = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S")
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quiz_wrong_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            attempt_no INTEGER NOT NULL,
            wrong_answer TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        "INSERT INTO quiz_wrong_logs (user_id, attempt_no, wrong_answer, created_at) VALUES (?, ?, ?, ?)",
        (user_id, attempts, raw_guess, now_tw),
    )

    if attempts >= 3:
        cur.execute("UPDATE friends SET quiz_attempts = ?, quiz_completed = 1 WHERE user_id = ?", (attempts, user_id))
        conn.commit()
        conn.close()
        return jsonify({
            "correct": False, "completed": True, "attempts_left": 0,
            "answer": row["quiz_answer"], "yen_note": row["yen_note"],
            "message": f"3 次機會用完啦～公布答案是「{row['quiz_answer']}」，一樣幫你解鎖 Yen 的備註！"
        })

    cur.execute("UPDATE friends SET quiz_attempts = ? WHERE user_id = ?", (attempts, user_id))
    conn.commit()
    conn.close()
    return jsonify({
        "correct": False, "completed": False, "attempts_left": 3 - attempts,
        "hint": row["quiz_hint"], "message": f"差一點點！還有 {3 - attempts} 次機會喔～"
    })



@app.route("/api/friends/<user_id>/appearance", methods=["PUT"])
def update_friend_appearance(user_id):
    user_id = user_id.strip().lower()
    data = request.json or {}
    appearance = data.get("appearance")
    if not isinstance(appearance, dict):
        return jsonify({"error": "無效的外觀資料"}), 400

    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE friends SET custom_appearance = ? WHERE user_id = ?", (json.dumps(appearance, ensure_ascii=False), user_id))
    conn.commit()
    conn.close()
    return jsonify({"status": "saved", "appearance": appearance})


@app.route("/api/friends/<user_id>/event", methods=["POST"])
def record_friend_event(user_id):
    user_id = user_id.strip().lower()
    data = request.json or {}
    event_name = str(data.get("event", "")).strip()
    session_counts = data.get("session_counts") or {}
    meta = data.get("meta") or {}

    conn = get_db()
    cur = conn.cursor()
    row = cur.execute("SELECT * FROM friends WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "找不到角色"}), 404

    logs = json.loads(row["action_logs"] or "{}")
    rules = json.loads(row["unlock_rules"] or "{}")
    already_unlocked = bool(row["letter_unlocked"])

    if event_name and event_name != "tarot_draw":
        logs[event_name] = int(logs.get(event_name, 0)) + 1

    if event_name == "tarot_draw":
        logs["tarot_draw"] = int(logs.get("tarot_draw", 0)) + 1
        card_idx = meta.get("card_idx")
        if card_idx is not None:
            if logs.get("last_tarot_card") == card_idx:
                logs["tarot_repeat"] = int(logs.get("tarot_repeat", 0)) + 1
            logs["last_tarot_card"] = card_idx

    newly_unlocked = False
    if not already_unlocked and rules:
        all_met = True
        for rule_key, target_val in rules.items():
            if rule_key == "sunset_yacht_session":
                cur_val = int(session_counts.get("sunset_yacht_session", 0))
            else:
                cur_val = int(logs.get(rule_key, 0))
            if cur_val < int(target_val):
                all_met = False
                break
        if all_met:
            already_unlocked = True
            newly_unlocked = True

    cur.execute(
        "UPDATE friends SET action_logs = ?, letter_unlocked = ? WHERE user_id = ?",
        (json.dumps(logs, ensure_ascii=False), 1 if already_unlocked else 0, user_id)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "newly_unlocked": newly_unlocked,
        "letter_unlocked": already_unlocked,
        "secret_letter": row["secret_letter"] if already_unlocked else ""
    })


@app.route("/api/friends/<user_id>/admin", methods=["PUT"])
def admin_update_friend(user_id):
    user_id = user_id.strip().lower()
    data = request.json or {}
    conn = get_db()
    cur = conn.cursor()

    if data.get("reset_progress"):
        cur.execute("""
            UPDATE friends
            SET quiz_attempts = 0, quiz_completed = ?, action_logs = '{"open_page":0}', letter_unlocked = ?
            WHERE user_id = ?
        """, (1 if user_id == "yen" else 0, 1 if user_id == "yen" else 0, user_id))
    else:
        cur.execute("""
            UPDATE friends
            SET bio = ?, yen_note = ?, secret_letter = ?
            WHERE user_id = ?
        """, (data.get("bio", ""), data.get("yen_note", ""), data.get("secret_letter", ""), user_id))

    conn.commit()
    conn.close()
    return jsonify({"status": "updated"})


init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    print(f"🌺 Yen 的朋友島獨立伺服器啟動： http://127.0.0.1:{port}/?user=yen")
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
