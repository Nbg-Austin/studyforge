from __future__ import annotations

import json
import argparse
import sqlite3
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

APP_DIR = Path(__file__).resolve().parent
PUBLIC_FILES = {
    "/manifest.json": (APP_DIR / "manifest.json", "application/manifest+json; charset=utf-8"),
    "/sw.js": (APP_DIR / "sw.js", "text/javascript; charset=utf-8"),
    "/docs/icon.svg": (APP_DIR / "docs" / "icon.svg", "image/svg+xml"),
}
DATA_DIR = APP_DIR / "data"
QUESTIONS_FILE = DATA_DIR / "questions.json"
MATERIALS_FILE = DATA_DIR / "materials.json"
DB_FILE = APP_DIR / "study.db"
HOST = "127.0.0.1"
PORT = 8787


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


QUESTIONS = load_json(QUESTIONS_FILE)
MATERIALS = load_json(MATERIALS_FILE)
QUESTION_BY_ID = {q["id"]: q for q in QUESTIONS}


def db():
    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            room TEXT NOT NULL,
            question_id TEXT NOT NULL,
            subject TEXT NOT NULL,
            correct INTEGER NOT NULL,
            points INTEGER NOT NULL,
            seconds INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )
    connection.commit()
    return connection


def now():
    return datetime.now(timezone.utc).isoformat()


def leaderboard(room: str):
    with db() as connection:
        rows = connection.execute(
            """
            SELECT username, SUM(points) AS points, COUNT(*) AS attempts,
                   SUM(correct) AS correct
            FROM attempts
            WHERE room = ?
            GROUP BY username
            ORDER BY points DESC, correct DESC, username COLLATE NOCASE ASC
            LIMIT 50
            """,
            (room,),
        ).fetchall()
    return [dict(row) for row in rows]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path: Path, content_type: str):
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        if path == "/api/health":
            self.send_json({"ok": True, "app": "StudyForge"})
            return
        if path == "/api/bootstrap":
            counts = {}
            for question in QUESTIONS:
                counts[question["subject"]] = counts.get(question["subject"], 0) + 1
            material_by_subject = {row["subject"]: row for row in MATERIALS["subjects"]}
            material_by_subject["人体解剖生理学"] = material_by_subject.get("人体解刨生理学", material_by_subject.get("人体解剖生理学", {}))
            subjects = []
            for name in counts:
                material = material_by_subject.get(name, {"file_count": 0, "types": {}, "examples": []})
                subjects.append(
                    {
                        "name": name,
                        "question_count": counts[name],
                        "material_count": material["file_count"],
                        "types": material["types"],
                    }
                )
            self.send_json(
                {
                    "ok": True,
                    "subjects": subjects,
                    "materials": MATERIALS,
                    "total_questions": len(QUESTIONS),
                }
            )
            return
        if path == "/api/questions":
            subject = query.get("subject", [""])[0]
            result = QUESTIONS if not subject or subject == "全部" else [q for q in QUESTIONS if q["subject"] == subject]
            self.send_json({"ok": True, "questions": result})
            return
        if path == "/api/leaderboard":
            room = query.get("room", ["AUSTIN"])[0][:24] or "AUSTIN"
            self.send_json({"ok": True, "room": room, "rows": leaderboard(room)})
            return
        if path in ("/", "/index.html"):
            self.send_file(APP_DIR / "index.html", "text/html; charset=utf-8")
            return
        if path in PUBLIC_FILES:
            target, content_type = PUBLIC_FILES[path]
            if target.is_file():
                self.send_file(target, content_type)
                return
        if path.startswith("/data/"):
            relative = path.removeprefix("/data/").replace("/", "\\")
            target = (DATA_DIR / relative).resolve()
            if DATA_DIR.resolve() in target.parents and target.is_file():
                self.send_file(target, "application/json; charset=utf-8")
                return
        self.send_json({"ok": False, "error": "Not found"}, 404)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path not in ("/api/join", "/api/attempt", "/api/coach"):
            self.send_json({"ok": False, "error": "Not found"}, 404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(size).decode("utf-8"))
        except Exception:
            self.send_json({"ok": False, "error": "请求 JSON 无法解析"}, 400)
            return
        if parsed.path == "/api/coach":
            question = str(payload.get("question", "")).strip()[:2000]
            user_answer = str(payload.get("user_answer", "")).strip()[:500]
            explanation = str(payload.get("explanation", "")).strip()[:1200]
            if not question:
                self.send_json({"ok": False, "error": "缺少题目"}, 400)
                return
            prompt = (
                "请作为我的期末复习教练，用中文解释这道题。先指出我选择的答案是否正确，再用三步以内说明关键概念，"
                "最后给一个不超过20字的记忆提示。不要编造课程外结论。\n\n"
                f"题目：{question}\n我的选择：{user_answer}\n参考解析：{explanation}"
            )
            request_body = json.dumps(
                {"agent": "cooper", "messages": [{"role": "user", "content": prompt}]},
                ensure_ascii=False,
            ).encode("utf-8")
            request = urllib.request.Request(
                "http://127.0.0.1:8765/api/chat",
                data=request_body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(request, timeout=120) as response:
                    result = json.loads(response.read().decode("utf-8"))
                if not result.get("ok"):
                    raise RuntimeError(result.get("error", "库珀调用失败"))
                self.send_json({"ok": True, "text": result.get("text", "")})
            except Exception as exc:
                self.send_json({"ok": False, "error": f"库珀暂时不可用：{exc}"}, 502)
            return
        username = str(payload.get("username", "")).strip()[:24]
        room = str(payload.get("room", "AUSTIN")).strip().upper()[:24] or "AUSTIN"
        if not username:
            self.send_json({"ok": False, "error": "请先填写昵称"}, 400)
            return
        if parsed.path == "/api/join":
            self.send_json({"ok": True, "username": username, "room": room})
            return
        question_id = str(payload.get("question_id", ""))
        question = QUESTION_BY_ID.get(question_id)
        if question is None:
            self.send_json({"ok": False, "error": "题目不存在"}, 400)
            return
        correct = bool(payload.get("correct"))
        points = (10 + int(question.get("level", 1)) * 3) if correct else 0
        seconds = max(0, min(3600, int(payload.get("seconds", 0) or 0)))
        with db() as connection:
            connection.execute(
                """
                INSERT INTO attempts(username, room, question_id, subject, correct, points, seconds, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (username, room, question_id, question["subject"], int(correct), points, seconds, now()),
            )
            connection.commit()
        self.send_json({"ok": True, "points": points, "leaderboard": leaderboard(room)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="StudyForge local-first exam OS")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    print(f"StudyForge 运行在 http://{args.host}:{args.port}")
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()

