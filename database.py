import sqlite3
import hashlib
import secrets
from datetime import datetime

DB_NAME = "medpass.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def hash_senha(senha: str) -> str:
    return hashlib.sha256(senha.encode("utf-8")).hexdigest()

def inicializar_banco():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        senha_hash TEXT NOT NULL,
        criado_em TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS fichas_clinicas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER UNIQUE NOT NULL,
        nome TEXT NOT NULL,
        sobrenome TEXT NOT NULL,
        sexo TEXT NOT NULL,
        tipo_sanguineo TEXT NOT NULL,
        token_publico TEXT UNIQUE NOT NULL,
        senha_publica_hash TEXT NOT NULL,
        atualizado_em TEXT NOT NULL,
        FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS alergias (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ficha_id INTEGER NOT NULL,
        descricao TEXT NOT NULL,
        FOREIGN KEY (ficha_id) REFERENCES fichas_clinicas(id) ON DELETE CASCADE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS medicamentos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ficha_id INTEGER NOT NULL,
        descricao TEXT NOT NULL,
        FOREIGN KEY (ficha_id) REFERENCES fichas_clinicas(id) ON DELETE CASCADE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS doencas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ficha_id INTEGER NOT NULL,
        descricao TEXT NOT NULL,
        FOREIGN KEY (ficha_id) REFERENCES fichas_clinicas(id) ON DELETE CASCADE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cirurgias (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ficha_id INTEGER NOT NULL,
        descricao TEXT NOT NULL,
        FOREIGN KEY (ficha_id) REFERENCES fichas_clinicas(id) ON DELETE CASCADE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS contatos_emergencia (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ficha_id INTEGER NOT NULL,
        nome TEXT NOT NULL,
        telefone TEXT NOT NULL,
        parentesco TEXT NOT NULL,
        FOREIGN KEY (ficha_id) REFERENCES fichas_clinicas(id) ON DELETE CASCADE
    )
    """)

    conn.commit()
    conn.close()

def cadastrar_usuario(nome: str, email: str, senha: str):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO usuarios (nome, email, senha_hash, criado_em) VALUES (?, ?, ?, ?)",
            (nome.strip(), email.strip().lower(), hash_senha(senha), datetime.now().isoformat())
        )
        conn.commit()
        return True, "Conta criada com sucesso."
    except sqlite3.IntegrityError:
        return False, "Este e-mail já está cadastrado."
    finally:
        conn.close()

def autenticar_usuario(email: str, senha: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, nome, email FROM usuarios WHERE email = ? AND senha_hash = ?",
        (email.strip().lower(), hash_senha(senha))
    )
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def salvar_ficha_completa(usuario_id, nome, sobrenome, sexo, tipo_sanguineo, senha_publica,
                          lista_alergias, lista_medicamentos, lista_doencas, lista_cirurgias, lista_contatos):
    conn = get_connection()
    cursor = conn.cursor()
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")

    cursor.execute("SELECT id, token_publico FROM fichas_clinicas WHERE usuario_id = ?", (usuario_id,))
    existente = cursor.fetchone()

    if existente:
        ficha_id = existente["id"]
        token = existente["token_publico"]
        cursor.execute("""
            UPDATE fichas_clinicas
            SET nome = ?, sobrenome = ?, sexo = ?, tipo_sanguineo = ?, senha_publica_hash = ?, atualizado_em = ?
            WHERE id = ?
        """, (nome, sobrenome, sexo, tipo_sanguineo, hash_senha(senha_publica), agora, ficha_id))

        for tabela in ["alergias", "medicamentos", "doencas", "cirurgias", "contatos_emergencia"]:
            cursor.execute(f"DELETE FROM {tabela} WHERE ficha_id = ?", (ficha_id,))
    else:
        token = secrets.token_urlsafe(12)
        cursor.execute("""
            INSERT INTO fichas_clinicas
            (usuario_id, nome, sobrenome, sexo, tipo_sanguineo, token_publico, senha_publica_hash, atualizado_em)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (usuario_id, nome, sobrenome, sexo, tipo_sanguineo, token, hash_senha(senha_publica), agora))
        ficha_id = cursor.lastrowid

    for item in lista_alergias:
        if item.strip():
            cursor.execute("INSERT INTO alergias (ficha_id, descricao) VALUES (?, ?)", (ficha_id, item.strip()))

    for item in lista_medicamentos:
        if item.strip():
            cursor.execute("INSERT INTO medicamentos (ficha_id, descricao) VALUES (?, ?)", (ficha_id, item.strip()))

    for item in lista_doencas:
        if item.strip():
            cursor.execute("INSERT INTO doencas (ficha_id, descricao) VALUES (?, ?)", (ficha_id, item.strip()))

    for item in lista_cirurgias:
        if item.strip():
            cursor.execute("INSERT INTO cirurgias (ficha_id, descricao) VALUES (?, ?)", (ficha_id, item.strip()))

    for contato in lista_contatos:
        if contato["nome"].strip() and contato["telefone"].strip():
            cursor.execute(
                "INSERT INTO contatos_emergencia (ficha_id, nome, telefone, parentesco) VALUES (?, ?, ?, ?)",
                (ficha_id, contato["nome"].strip(), contato["telefone"].strip(), contato["parentesco"].strip())
            )

    conn.commit()
    conn.close()
    return token

def buscar_ficha_por_usuario(usuario_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM fichas_clinicas WHERE usuario_id = ?", (usuario_id,))
    ficha = cursor.fetchone()
    if not ficha:
        conn.close()
        return None
    dados = _carregar_detalhes_ficha(cursor, dict(ficha))
    conn.close()
    return dados

def buscar_ficha_por_token(token: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM fichas_clinicas WHERE token_publico = ?", (token,))
    ficha = cursor.fetchone()
    if not ficha:
        conn.close()
        return None
    dados = _carregar_detalhes_ficha(cursor, dict(ficha))
    conn.close()
    return dados

def _carregar_detalhes_ficha(cursor, ficha_dict):
    fid = ficha_dict["id"]
    for tabela in ["alergias", "medicamentos", "doencas", "cirurgias"]:
        cursor.execute(f"SELECT descricao FROM {tabela} WHERE ficha_id = ?", (fid,))
        ficha_dict[tabela] = [row["descricao"] for row in cursor.fetchall()]

    cursor.execute("SELECT nome, telefone, parentesco FROM contatos_emergencia WHERE ficha_id = ?", (fid,))
    ficha_dict["contatos"] = [dict(row) for row in cursor.fetchall()]
    return ficha_dict

def validar_senha_publica(token: str, senha_digitada: str) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT senha_publica_hash FROM fichas_clinicas WHERE token_publico = ?", (token,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return False
    return row["senha_publica_hash"] == hash_senha(senha_digitada)

def excluir_ficha_usuario(usuario_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM fichas_clinicas WHERE usuario_id = ?", (usuario_id,))
    conn.commit()
    conn.close()