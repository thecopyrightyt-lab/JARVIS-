from __future__ import annotations
import hashlib, hmac, os, secrets, sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
DEFAULT_DB=Path(__file__).resolve().parent.parent/"data"/"jarvis.sqlite3"
_PASSWORD_ITERATIONS=600_000
def _connect():
 p=Path(os.getenv("JARVIS_DB_PATH",str(DEFAULT_DB))); p.parent.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect(p,timeout=10); db.row_factory=sqlite3.Row; db.execute("PRAGMA foreign_keys=ON"); return db
@contextmanager
def _database() -> Iterator[sqlite3.Connection]:
 db=_connect()
 try:
  yield db
  db.commit()
 except Exception:
  db.rollback(); raise
 finally: db.close()
def initialize():
 with _database() as db:
  db.executescript("""
  CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,email TEXT NOT NULL UNIQUE COLLATE NOCASE,password_hash TEXT,google_sub TEXT UNIQUE,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
  CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,memory_enabled INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
  CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT,token_hash TEXT NOT NULL REFERENCES sessions(token_hash) ON DELETE CASCADE,role TEXT NOT NULL CHECK(role IN ('user','assistant')),content TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
  CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY AUTOINCREMENT,token_hash TEXT NOT NULL REFERENCES sessions(token_hash) ON DELETE CASCADE,note TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
  """)
  if "user_id" not in {x["name"] for x in db.execute("PRAGMA table_info(sessions)")}:
   db.execute("ALTER TABLE sessions ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE CASCADE")
def _hash(token): return hashlib.sha256(token.encode()).hexdigest()
def _password_digest(password):
 salt=secrets.token_bytes(16); digest=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,_PASSWORD_ITERATIONS)
 return "pbkdf2_sha256"+"$"+str(_PASSWORD_ITERATIONS)+"$"+salt.hex()+"$"+digest.hex()
def _verify_password(password,encoded):
 if not encoded: return False
 try:
  algorithm,rounds,salt,expected=encoded.split("$",3)
  if algorithm!="pbkdf2_sha256" or int(rounds)!=_PASSWORD_ITERATIONS: return False
  actual=hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),int(rounds)).hex()
  return hmac.compare_digest(actual,expected)
 except (ValueError,TypeError): return False
def create_user(email,password):
 with _database() as db:
  cur=db.execute("INSERT INTO users(email,password_hash) VALUES (?,?)",(email.strip().lower(),_password_digest(password))); return int(cur.lastrowid)
def authenticate_user(email,password):
 with _database() as db: row=db.execute("SELECT id,password_hash FROM users WHERE email=?",(email.strip().lower(),)).fetchone()
 return int(row["id"]) if row and _verify_password(password,row["password_hash"]) else None
def google_user(email,subject):
 with _database() as db:
  row=db.execute("SELECT id,google_sub FROM users WHERE email=?",(email.strip().lower(),)).fetchone()
  if row:
   if row["google_sub"] and row["google_sub"]!=subject: raise ValueError("Google identity conflict")
   db.execute("UPDATE users SET google_sub=? WHERE id=?",(subject,row["id"])); return int(row["id"])
  cur=db.execute("INSERT INTO users(email,google_sub) VALUES (?,?)",(email.strip().lower(),subject)); return int(cur.lastrowid)
def create_session(user_id):
 token=secrets.token_urlsafe(32)
 with _database() as db: db.execute("INSERT INTO sessions(token_hash,user_id) VALUES (?,?)",(_hash(token),user_id))
 return token
def user_for_session(token):
 with _database() as db:
  row=db.execute("SELECT users.id,users.email,users.created_at FROM sessions JOIN users ON users.id=sessions.user_id WHERE sessions.token_hash=?",(_hash(token),)).fetchone()
 if not row: raise KeyError("Session not found")
 return dict(row)
def _require_session(db,token):
 digest=_hash(token)
 if not db.execute("SELECT 1 FROM sessions WHERE token_hash=? AND user_id IS NOT NULL",(digest,)).fetchone(): raise KeyError("Session not found")
 return digest
def get_session(token):
 with _database() as db:
  d=_require_session(db,token); sess=db.execute("SELECT memory_enabled,created_at FROM sessions WHERE token_hash=?",(d,)).fetchone()
  msgs=db.execute("SELECT role,content,created_at FROM messages WHERE token_hash=? ORDER BY id",(d,)).fetchall()
  mem=db.execute("SELECT id,note,created_at FROM memories WHERE token_hash=? ORDER BY id",(d,)).fetchall()
 return {"memory_enabled":bool(sess["memory_enabled"]),"created_at":sess["created_at"],"messages":[dict(x) for x in msgs],"memories":[dict(x) for x in mem]}
def set_memory(token,enabled):
 with _database() as db:
  d=_require_session(db,token); db.execute("UPDATE sessions SET memory_enabled=? WHERE token_hash=?",(int(enabled),d))
  if not enabled: db.execute("DELETE FROM memories WHERE token_hash=?",(d,))
def add_memory(token,note):
 with _database() as db:
  d=_require_session(db,token); row=db.execute("SELECT memory_enabled FROM sessions WHERE token_hash=?",(d,)).fetchone()
  if not row["memory_enabled"]: raise PermissionError("Memory is disabled")
  return int(db.execute("INSERT INTO memories(token_hash,note) VALUES (?,?)",(d,note)).lastrowid)
def delete_memory(token,memory_id):
 with _database() as db: d=_require_session(db,token); db.execute("DELETE FROM memories WHERE token_hash=? AND id=?",(d,memory_id))
def history_for_chat(token,limit=20):
 with _database() as db:
  d=_require_session(db,token); rows=db.execute("SELECT role,content FROM messages WHERE token_hash=? ORDER BY id DESC LIMIT ?",(d,limit)).fetchall()
  sess=db.execute("SELECT memory_enabled FROM sessions WHERE token_hash=?",(d,)).fetchone()
  mem=[x["note"] for x in db.execute("SELECT note FROM memories WHERE token_hash=? ORDER BY id DESC LIMIT 20",(d,)).fetchall()] if sess["memory_enabled"] else []
 return ([dict(x) for x in reversed(rows)],mem)
def add_message(token,role,content):
 with _database() as db: d=_require_session(db,token); db.execute("INSERT INTO messages(token_hash,role,content) VALUES (?,?,?)",(d,role,content))
def clear_history(token):
 with _database() as db: d=_require_session(db,token); db.execute("DELETE FROM messages WHERE token_hash=?",(d,))
def delete_session(token):
 with _database() as db: d=_require_session(db,token); db.execute("DELETE FROM sessions WHERE token_hash=?",(d,))
