import psycopg2
from config import DB_HOST, DB_NAME, DB_USER, DB_PASS

def get_connection():
    try:
        return psycopg2.connect(
            host=DB_HOST, database=DB_NAME, user=DB_USER, password=DB_PASS
        )
    except Exception as e:
        print(f"Database connection error: {e}")
        return None

def init_db():
    conn = get_connection()
    if not conn: return
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS players (
                    id SERIAL PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS game_sessions (
                    id SERIAL PRIMARY KEY,
                    player_id INTEGER REFERENCES players(id),
                    score INTEGER NOT NULL,
                    level_reached INTEGER NOT NULL,
                    played_at TIMESTAMP DEFAULT NOW()
                )
            """)
        conn.commit()
    finally:
        conn.close()

def get_or_create_user(username):
    conn = get_connection()
    if not conn: return None
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM players WHERE username = %s", (username,))
            res = cur.fetchone()
            if res:
                return res[0]
            cur.execute("INSERT INTO players (username) VALUES (%s) RETURNING id", (username,))
            player_id = cur.fetchone()[0]
        conn.commit()
        return player_id
    finally:
        conn.close()

def save_session(username, score, level):
    player_id = get_or_create_user(username)
    if not player_id: return
    conn = get_connection()
    if not conn: return
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO game_sessions (player_id, score, level_reached) VALUES (%s, %s, %s)",
                (player_id, score, level)
            )
        conn.commit()
    finally:
        conn.close()

def get_top_10():
    conn = get_connection()
    if not conn: return []
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT p.username, s.score, s.level_reached, DATE(s.played_at)
                FROM game_sessions s
                JOIN players p ON s.player_id = p.id
                ORDER BY s.score DESC, s.played_at ASC
                LIMIT 10
            """)
            return cur.fetchall()
    finally:
        conn.close()

def get_personal_best(username):
    conn = get_connection()
    if not conn: return 0
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT MAX(s.score) 
                FROM game_sessions s
                JOIN players p ON s.player_id = p.id
                WHERE p.username = %s
            """, (username,))
            res = cur.fetchone()
            return res[0] if res and res[0] else 0
    finally:
        conn.close()