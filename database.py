# database.py — Camada de dados robusta (SQLite) do Saúde + Você
from __future__ import annotations

import calendar
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterator

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "saude_mais_voce.db"
UPLOAD_FOLDER = BASE_DIR / "uploads"

PERFIS = ("ADMIN", "MEDICO", "PACIENTE")
STATUSS_ASSINATURA = ("ATIVO", "BLOQUEADO")
STATUSS_DEPENDENTE = ("PENDENTE", "APROVADO", "RECUSADO")
TIPOS_ARQUIVO = ("RECEITA", "LAUDO", "RAIOX", "ATESTADO", "DECLARACAO", "DADO_RELEVANTE")
STATUSS_CONSULTA = ("SOLICITADA", "CONFIRMADA", "RECONFIRMADA", "CANCELADA")
STATUSS_ACOMPANHAMENTO = (
    "EM_ABERTO",
    "EM_ACOMPANHAMENTO",
    "AGUARDANDO_EXAMES",
    "RETORNO_AGENDADO",
    "ENCERRADO",
)
PARENTESCOS = ("Filho(a)", "Cônjuge", "Pai / Mãe", "Irmão(ã)", "Outro")
TIPOS_SANGUINEOS = ("", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")
UFS_BRASIL = ("AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO")
FONTE_ESPECIALIDADES_MEDICAS = "Resolução CFM nº 2.472/2026 — Lista A"
ESPECIALIDADES_MEDICAS_CFM = (
    "Acupuntura", "Alergia e imunologia", "Anestesiologia", "Angiologia", "Cardiologia",
    "Cirurgia cardiovascular", "Cirurgia da mão", "Cirurgia de cabeça e pescoço",
    "Cirurgia do aparelho digestivo", "Cirurgia geral", "Cirurgia oncológica",
    "Cirurgia pediátrica", "Cirurgia plástica", "Cirurgia torácica", "Cirurgia vascular",
    "Clínica médica", "Coloproctologia", "Dermatologia", "Endocrinologia e metabologia",
    "Endoscopia", "Gastroenterologia", "Genética médica", "Geriatria",
    "Ginecologia e obstetrícia", "Hematologia e hemoterapia", "Homeopatia", "Infectologia",
    "Mastologia", "Medicina de emergência", "Medicina de família e comunidade",
    "Medicina do trabalho", "Medicina do tráfego", "Medicina esportiva",
    "Medicina física e reabilitação", "Medicina intensiva", "Medicina legal e perícia médica",
    "Medicina nuclear", "Medicina preventiva e social", "Nefrologia", "Neurocirurgia",
    "Neurologia", "Nutrologia", "Oftalmologia", "Oncologia clínica",
    "Ortopedia e traumatologia", "Otorrinolaringologia", "Patologia",
    "Patologia clínica/medicina laboratorial", "Pediatria", "Pneumologia", "Psiquiatria",
    "Radiologia e diagnóstico por imagem", "Radioterapia", "Reumatologia", "Urologia",
)

EXTENSOES_PERMITIDAS = {"pdf", "jpg", "jpeg", "png", "doc", "docx"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

# Senhas de demonstração (apenas para MVP / primeiro acesso)
_PBKDF2_ITERATIONS = 120_000


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Abre conexão SQLite com foreign_keys, commit/rollback e close automático."""
    conn = sqlite3.connect(str(DB_PATH), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ------------------------- Helpers de data / formato -------------------------


def agora_iso() -> str:
    return datetime.now().isoformat(sep=" ", timespec="seconds")


def parse_iso(texto: str | None) -> datetime | None:
    if not texto:
        return None
    try:
        return datetime.fromisoformat(str(texto).strip().replace(" ", "T"))
    except ValueError:
        return None


def formatar_data_br(texto: str | None, incluir_hora: bool = False) -> str:
    dt = parse_iso(texto)
    if dt is None:
        return texto or "—"
    return dt.strftime("%d/%m/%Y às %H:%M" if incluir_hora else "%d/%m/%Y")


def gerar_carteirinha() -> str:
    return f"SMV-{secrets.token_hex(3).upper()}"


def gerar_codigo_medico() -> str:
    return f"SMV-MED-{secrets.token_hex(3).upper()}"


def gerar_token() -> str:
    raw = secrets.token_hex(4).upper()
    return f"{raw[:4]}-{raw[4:]}"


def normalizar_token(token: str | None) -> str:
    if not token:
        return ""
    return re.sub(r"[^A-Za-z0-9]", "", token).upper()


def expira_token_24h() -> str:
    return (datetime.now() + timedelta(hours=24)).isoformat(sep=" ", timespec="seconds")


def add_meses(data: datetime, meses: int) -> str:
    mes = data.month - 1 + meses
    ano = data.year + mes // 12
    mes = mes % 12 + 1
    dia = min(data.day, calendar.monthrange(ano, mes)[1])
    return datetime(ano, mes, dia, data.hour, data.minute, data.second).isoformat(
        sep=" ", timespec="seconds"
    )


def expira_em_54_meses(data_criacao: datetime | str | None = None) -> str:
    if data_criacao is None:
        dt = datetime.now()
    elif isinstance(data_criacao, str):
        dt = parse_iso(data_criacao) or datetime.now()
    else:
        dt = data_criacao
    return add_meses(dt, 54)


# ------------------------- Segurança / Senhas -------------------------


def hash_senha(senha: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256", senha.encode("utf-8"), bytes.fromhex(salt), _PBKDF2_ITERATIONS
    )
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${dk.hex()}"


def verificar_senha(senha: str, senha_hash: str | None) -> bool:
    if not senha or not senha_hash:
        return False
    try:
        algo, it_str, salt, expected_hex = senha_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac(
            "sha256", senha.encode("utf-8"), bytes.fromhex(salt), int(it_str)
        )
        return hmac.compare_digest(dk.hex(), expected_hex)
    except (ValueError, TypeError):
        return False


# ------------------------- Validações (CPF / Upload / URL) -------------------------


def limpar_cpf(cpf: str | None) -> str | None:
    if not cpf:
        return None
    digits = re.sub(r"\D", "", str(cpf))
    return digits or None


def validar_cpf(cpf: str | None, obrigatorio: bool = False) -> tuple[bool, str | None, str]:
    """Valida CPF com dígitos verificadores. Retorna (valido, cpf_limpo, mensagem)."""
    digits = limpar_cpf(cpf)
    if not digits:
        if obrigatorio:
            return False, None, "CPF é obrigatório."
        return True, None, ""
    if len(digits) != 11:
        return False, None, "CPF deve conter 11 dígitos."
    if digits == digits[0] * 11:
        return False, None, "CPF inválido (dígitos repetidos)."

    for peso_inicial in (10, 11):
        soma = sum(int(digits[i]) * (peso_inicial - i) for i in range(peso_inicial - 1))
        resto = (soma * 10) % 11
        digito = 0 if resto == 10 else resto
        if digito != int(digits[peso_inicial - 1]):
            return False, None, "CPF inválido (dígito verificador incorreto)."

    return True, digits, ""


def formatar_cpf(cpf: str | None) -> str:
    digits = limpar_cpf(cpf)
    if not digits or len(digits) != 11:
        return cpf or "—"
    return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"


def sanitizar_nome_arquivo(nome_arquivo: str) -> str:
    base = Path(nome_arquivo).name
    limpo = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    if not limpo:
        limpo = "documento"
    return limpo[:120]


def validar_upload(nome_arquivo: str, conteudo_bytes: bytes) -> tuple[bool, str]:
    if not nome_arquivo:
        return False, "Nome de arquivo inválido."
    ext = Path(nome_arquivo).suffix.lower().lstrip(".")
    if ext not in EXTENSOES_PERMITIDAS:
        permitidas = ", ".join(sorted(EXTENSOES_PERMITIDAS)).upper()
        return False, f"Formato não permitido (.{ext}). Use: {permitidas}."
    if not conteudo_bytes:
        return False, "O arquivo está vazio."
    if len(conteudo_bytes) > MAX_UPLOAD_BYTES:
        mb = len(conteudo_bytes) / (1024 * 1024)
        return False, f"Arquivo excede o limite de 10 MB ({mb:.1f} MB enviado)."
    return True, ""


def formatar_tamanho(num_bytes: int | None) -> str:
    if not num_bytes:
        return "—"
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.1f} MB"


def validar_link_meet(url: str | None) -> tuple[bool, str, str]:
    texto = (url or "").strip()
    if not texto:
        return False, "", "Informe um link seguro para a videochamada."
    if not texto.startswith(("https://", "http://")):
        return False, "", "O link deve começar com https:// ou http://."
    return True, texto, ""


def obter_caminho_arquivo(url_arquivo: str | None) -> Path | None:
    if not url_arquivo:
        return None
    p = Path(url_arquivo)
    if p.is_absolute():
        return p
    if p.parts and p.parts[0] == "uploads":
        return UPLOAD_FOLDER.joinpath(*p.parts[1:])
    return BASE_DIR / p


def token_esta_valido(paciente: dict[str, Any] | sqlite3.Row) -> tuple[bool, datetime | None]:
    token = paciente["token_acesso"]
    exp_str = paciente["token_expira_em"]
    if not token or not exp_str:
        return False, None
    expira = parse_iso(exp_str)
    if expira is None:
        return False, None
    return datetime.now() <= expira, expira


def arquivo_esta_vencido(expira_em: str | None) -> bool:
    dt = parse_iso(expira_em)
    if dt is None:
        return False
    return dt < datetime.now()


# ------------------------- Schema e Migração Segura -------------------------


def _colunas_existentes(conn: sqlite3.Connection, tabela: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({tabela})").fetchall()
    return {r["name"] for r in rows}


def _garantir_colunas(
    conn: sqlite3.Connection, tabela: str, definicoes: list[tuple[str, str]]
) -> None:
    existentes = _colunas_existentes(conn, tabela)
    for col, tipo_sql in definicoes:
        if col not in existentes:
            conn.execute(f"ALTER TABLE {tabela} ADD COLUMN {col} {tipo_sql}")


def init_db() -> None:
    """Cria tabelas, aplica migrações incrementais e garante pasta de uploads."""
    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                perfil TEXT NOT NULL CHECK (perfil IN ('ADMIN', 'MEDICO', 'PACIENTE')),
                ativo INTEGER NOT NULL DEFAULT 1,
                senha_hash TEXT,
                paciente_id INTEGER REFERENCES pacientes(id),
                especialidade TEXT,
                crm TEXT,
                codigo_medico TEXT UNIQUE
            );

            CREATE TABLE IF NOT EXISTS especialidades_medicas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL UNIQUE COLLATE NOCASE,
                fonte TEXT NOT NULL,
                ativo INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS pacientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titular_id INTEGER REFERENCES pacientes(id),
                nome TEXT NOT NULL,
                cpf TEXT UNIQUE,
                documento_ref TEXT,
                parentesco TEXT,
                carteirinha_codigo TEXT UNIQUE,
                status_assinatura TEXT NOT NULL DEFAULT 'ATIVO'
                    CHECK (status_assinatura IN ('ATIVO', 'BLOQUEADO')),
                token_acesso TEXT,
                token_expira_em TEXT,
                token_consumido_em TEXT,
                data_cadastro TEXT NOT NULL,
                data_nascimento TEXT,
                altura_cm INTEGER,
                peso_kg REAL,
                tipo_sanguineo TEXT,
                dieta TEXT,
                telefone TEXT,
                email TEXT,
                assinatura_vencimento TEXT
            );

            CREATE TABLE IF NOT EXISTS solicitacoes_dependente (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titular_id INTEGER NOT NULL REFERENCES pacientes(id),
                nome_dependente TEXT NOT NULL,
                documento_ref TEXT NOT NULL,
                parentesco TEXT DEFAULT 'Filho(a)',
                cpf_dependente TEXT,
                observacao TEXT,
                status TEXT NOT NULL DEFAULT 'PENDENTE'
                    CHECK (status IN ('PENDENTE', 'APROVADO', 'RECUSADO')),
                criado_em TEXT NOT NULL,
                decidido_em TEXT,
                decidido_por_usuario_id INTEGER REFERENCES usuarios(id)
            );

            CREATE TABLE IF NOT EXISTS arquivos_medicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paciente_id INTEGER NOT NULL REFERENCES pacientes(id),
                enviado_por_usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
                consulta_id INTEGER REFERENCES consultas_online(id),
                tipo TEXT NOT NULL
                    CHECK (tipo IN ('RECEITA', 'LAUDO', 'RAIOX', 'ATESTADO', 'DECLARACAO', 'DADO_RELEVANTE')),
                url_arquivo TEXT NOT NULL,
                nome_original TEXT,
                tamanho_bytes INTEGER,
                descricao TEXT,
                criado_em TEXT NOT NULL,
                expira_em TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS consultas_online (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paciente_id INTEGER NOT NULL REFERENCES pacientes(id),
                medico_id INTEGER NOT NULL REFERENCES usuarios(id),
                horario_proposto TEXT,
                status TEXT NOT NULL DEFAULT 'SOLICITADA'
                    CHECK (status IN ('SOLICITADA', 'CONFIRMADA', 'RECONFIRMADA', 'CANCELADA')),
                link_meet TEXT,
                motivo TEXT,
                observacoes TEXT,
                criado_em TEXT
            );

            CREATE TABLE IF NOT EXISTS medicacao_alarmes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paciente_id INTEGER NOT NULL REFERENCES pacientes(id),
                remedio TEXT NOT NULL,
                dosagem TEXT,
                horarios TEXT NOT NULL,
                observacoes TEXT,
                ativo INTEGER NOT NULL DEFAULT 1,
                criado_em TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS solicitacoes_token_acesso (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paciente_id INTEGER NOT NULL REFERENCES pacientes(id),
                medico_id INTEGER NOT NULL REFERENCES usuarios(id),
                status TEXT NOT NULL DEFAULT 'PENDENTE'
                    CHECK (status IN ('PENDENTE', 'GERADO', 'CANCELADO')),
                criado_em TEXT NOT NULL,
                atendido_em TEXT
            );

            CREATE TABLE IF NOT EXISTS atendimentos_medicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                consulta_id INTEGER NOT NULL UNIQUE REFERENCES consultas_online(id),
                paciente_id INTEGER NOT NULL REFERENCES pacientes(id),
                medico_id INTEGER NOT NULL REFERENCES usuarios(id),
                queixa_principal TEXT,
                historia_clinica TEXT,
                avaliacao TEXT,
                plano_conduta TEXT,
                prescricao_orientacoes TEXT,
                observacoes TEXT,
                registrado_em TEXT NOT NULL,
                status_acompanhamento TEXT NOT NULL DEFAULT 'EM_ABERTO',
                prescricao_enviada INTEGER NOT NULL DEFAULT 0,
                encaminhamento TEXT,
                retorno_em TEXT,
                retorno_orientacao TEXT,
                encerrado_em TEXT
            );

            CREATE TABLE IF NOT EXISTS notificacoes_paciente (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paciente_id INTEGER NOT NULL REFERENCES pacientes(id),
                consulta_id INTEGER NOT NULL REFERENCES consultas_online(id),
                titulo TEXT NOT NULL,
                mensagem TEXT NOT NULL,
                criado_em TEXT NOT NULL,
                lido_em TEXT
            );

            CREATE TABLE IF NOT EXISTS avaliacoes_atendimento (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                consulta_id INTEGER NOT NULL UNIQUE REFERENCES consultas_online(id),
                paciente_id INTEGER NOT NULL REFERENCES pacientes(id),
                nota INTEGER NOT NULL CHECK (nota BETWEEN 1 AND 5),
                comunicacao INTEGER NOT NULL CHECK (comunicacao BETWEEN 1 AND 5),
                recomendaria INTEGER NOT NULL CHECK (recomendaria IN (0, 1)),
                comentario TEXT,
                respondido_em TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tokens_compartilhados (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paciente_id INTEGER NOT NULL REFERENCES pacientes(id) ON DELETE CASCADE,
                medico_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
                token TEXT NOT NULL,
                expira_em TEXT NOT NULL,
                compartilhado_em TEXT NOT NULL,
                usado_em TEXT,
                UNIQUE(paciente_id, medico_id, token)
            );

            CREATE TABLE IF NOT EXISTS tokens_consulta (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                consulta_id INTEGER NOT NULL UNIQUE REFERENCES consultas_online(id) ON DELETE CASCADE,
                paciente_id INTEGER NOT NULL REFERENCES pacientes(id) ON DELETE CASCADE,
                token TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL DEFAULT 'EM_ABERTO'
                    CHECK (status IN ('EM_ABERTO', 'AGUARDANDO_EXAMES', 'ENCAMINHADO', 'ENCERRADO')),
                criado_em TEXT NOT NULL,
                encerrado_em TEXT
            );

            CREATE TABLE IF NOT EXISTS compartilhamentos_consulta (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token_consulta_id INTEGER NOT NULL REFERENCES tokens_consulta(id) ON DELETE CASCADE,
                medico_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
                compartilhado_em TEXT NOT NULL,
                UNIQUE(token_consulta_id, medico_id)
            );

            CREATE TABLE IF NOT EXISTS sessoes_consulta (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token_consulta_id INTEGER NOT NULL REFERENCES tokens_consulta(id) ON DELETE CASCADE,
                medico_id INTEGER NOT NULL REFERENCES usuarios(id),
                status TEXT NOT NULL DEFAULT 'ATIVA'
                    CHECK (status IN ('ATIVA', 'AGUARDANDO_EXAMES', 'ENCAMINHADO', 'ENCERRADA')),
                iniciada_em TEXT NOT NULL,
                encerrada_em TEXT,
                duracao_segundos INTEGER NOT NULL DEFAULT 0,
                encaminhado_medico_id INTEGER REFERENCES usuarios(id),
                resumo TEXT,
                queixa_principal TEXT,
                historia_clinica TEXT,
                avaliacao TEXT,
                plano_tratamento TEXT,
                prescricao_orientacoes TEXT,
                observacoes TEXT
            );
            """
        )

        # Migrações seguras caso o banco já existisse da versão anterior
        conn.executemany(
            """INSERT INTO especialidades_medicas (nome, fonte)
               VALUES (?, ?)
               ON CONFLICT(nome) DO UPDATE SET fonte = excluded.fonte, ativo = 1""",
            [(nome, FONTE_ESPECIALIDADES_MEDICAS) for nome in ESPECIALIDADES_MEDICAS_CFM],
        )

        _garantir_colunas(
            conn,
            "usuarios",
            [
                ("senha_hash", "TEXT"),
                ("paciente_id", "INTEGER REFERENCES pacientes(id)"),
                ("especialidade", "TEXT"),
                ("crm", "TEXT"),
                ("crm_uf", "TEXT"),
                ("rqe", "TEXT"),
                ("telefone", "TEXT"),
                ("codigo_medico", "TEXT"),
            ],
        )
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_usuarios_codigo_medico "
            "ON usuarios(codigo_medico) WHERE codigo_medico IS NOT NULL"
        )
        _garantir_colunas(
            conn,
            "pacientes",
            [
                ("documento_ref", "TEXT"),
                ("parentesco", "TEXT"),
                ("data_nascimento", "TEXT"),
                ("altura_cm", "INTEGER"),
                ("peso_kg", "REAL"),
                ("tipo_sanguineo", "TEXT"),
                ("dieta", "TEXT"),
                ("telefone", "TEXT"),
                ("email", "TEXT"),
                ("assinatura_vencimento", "TEXT"),
                ("nome_mae", "TEXT"),
                ("endereco", "TEXT"),
                ("plano_operadora", "TEXT"),
                ("plano_nome", "TEXT"),
                ("plano_matricula", "TEXT"),
                ("plano_registro_ans", "TEXT"),
                ("alergias", "TEXT"),
                ("condicoes_cronicas", "TEXT"),
                ("medicamentos_uso", "TEXT"),
                ("contato_emergencia", "TEXT"),
                ("telefone_emergencia", "TEXT"),
                ("token_consumido_em", "TEXT"),
            ],
        )
        _garantir_colunas(
            conn,
            "solicitacoes_dependente",
            [
                ("parentesco", "TEXT DEFAULT 'Filho(a)'"),
                ("cpf_dependente", "TEXT"),
                ("observacao", "TEXT"),
                ("decidido_em", "TEXT"),
                ("decidido_por_usuario_id", "INTEGER REFERENCES usuarios(id)"),
            ],
        )
        _garantir_colunas(
            conn,
            "arquivos_medicos",
            [
                ("consulta_id", "INTEGER REFERENCES consultas_online(id)"),
                ("nome_original", "TEXT"),
                ("tamanho_bytes", "INTEGER"),
                ("descricao", "TEXT"),
            ],
        )
        _garantir_colunas(
            conn,
            "consultas_online",
            [
                ("motivo", "TEXT"),
                ("observacoes", "TEXT"),
                ("criado_em", "TEXT"),
            ],
        )
        _garantir_colunas(
            conn,
            "atendimentos_medicos",
            [
                ("status_acompanhamento", "TEXT NOT NULL DEFAULT 'EM_ABERTO'"),
                ("prescricao_enviada", "INTEGER NOT NULL DEFAULT 0"),
                ("encaminhamento", "TEXT"),
                ("retorno_em", "TEXT"),
                ("retorno_orientacao", "TEXT"),
                ("encerrado_em", "TEXT"),
            ],
        )
        _garantir_colunas(
            conn,
            "sessoes_consulta",
            [
                ("resumo", "TEXT"),
                ("queixa_principal", "TEXT"),
                ("historia_clinica", "TEXT"),
                ("avaliacao", "TEXT"),
                ("plano_tratamento", "TEXT"),
                ("prescricao_orientacoes", "TEXT"),
                ("observacoes", "TEXT"),
            ],
        )

        # Atualiza CHECK constraint de consultas_online caso fosse a versão antiga (sem CANCELADA)
        arquivos_sql = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='arquivos_medicos'"
        ).fetchone()
        if arquivos_sql and "ATESTADO" not in arquivos_sql["sql"]:
            conn.executescript(
                """
                CREATE TABLE arquivos_medicos_nova (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    paciente_id INTEGER NOT NULL REFERENCES pacientes(id),
                    enviado_por_usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
                    consulta_id INTEGER REFERENCES consultas_online(id),
                    tipo TEXT NOT NULL CHECK (tipo IN ('RECEITA', 'LAUDO', 'RAIOX', 'ATESTADO', 'DECLARACAO', 'DADO_RELEVANTE')),
                    url_arquivo TEXT NOT NULL,
                    nome_original TEXT,
                    tamanho_bytes INTEGER,
                    descricao TEXT,
                    criado_em TEXT NOT NULL,
                    expira_em TEXT NOT NULL
                );
                INSERT INTO arquivos_medicos_nova
                    (id, paciente_id, enviado_por_usuario_id, consulta_id, tipo, url_arquivo,
                     nome_original, tamanho_bytes, descricao, criado_em, expira_em)
                SELECT id, paciente_id, enviado_por_usuario_id, consulta_id, tipo, url_arquivo,
                       nome_original, tamanho_bytes, descricao, criado_em, expira_em
                FROM arquivos_medicos;
                DROP TABLE arquivos_medicos;
                ALTER TABLE arquivos_medicos_nova RENAME TO arquivos_medicos;
                """
            )

        tbl_sql_row = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='consultas_online'"
        ).fetchone()
        if tbl_sql_row and "CANCELADA" not in tbl_sql_row["sql"]:
            conn.executescript(
                """
                PRAGMA foreign_keys = OFF;
                CREATE TABLE consultas_online_nova (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    paciente_id INTEGER NOT NULL REFERENCES pacientes(id),
                    medico_id INTEGER NOT NULL REFERENCES usuarios(id),
                    horario_proposto TEXT,
                    status TEXT NOT NULL DEFAULT 'SOLICITADA'
                        CHECK (status IN ('SOLICITADA', 'CONFIRMADA', 'RECONFIRMADA', 'CANCELADA')),
                    link_meet TEXT,
                    motivo TEXT,
                    observacoes TEXT,
                    criado_em TEXT
                );
                INSERT INTO consultas_online_nova
                    (id, paciente_id, medico_id, horario_proposto, status, link_meet, motivo, observacoes, criado_em)
                SELECT
                    id, paciente_id, medico_id, horario_proposto, status, link_meet, motivo, observacoes, criado_em
                FROM consultas_online;
                DROP TABLE consultas_online;
                ALTER TABLE consultas_online_nova RENAME TO consultas_online;
                PRAGMA foreign_keys = ON;
                """
            )


def seed_data() -> None:
    """Garante usuários base dos 3 perfis e dados de demonstração se o banco estiver vazio."""
    with get_connection() as conn:
        # 1. Admin padrão (ou define senha se registro legado não tinha senha_hash)
        admin = conn.execute(
            "SELECT id, senha_hash FROM usuarios WHERE email = ?",
            ("admin@saudemaisvoce.com",),
        ).fetchone()
        if not admin:
            conn.execute(
                """
                INSERT INTO usuarios (nome, email, perfil, ativo, senha_hash)
                VALUES (?, ?, 'ADMIN', 1, ?)
                """,
                (
                    "Administrador Saúde + Você",
                    "admin@saudemaisvoce.com",
                    hash_senha("admin123"),
                ),
            )
        elif not admin["senha_hash"]:
            conn.execute(
                "UPDATE usuarios SET senha_hash = ? WHERE id = ?",
                (hash_senha("admin123"), admin["id"]),
            )

        # 2. Médicos de demonstração
        medico = conn.execute(
            "SELECT id FROM usuarios WHERE email = ?", ("medico@saudemaisvoce.com",)
        ).fetchone()
        if not medico:
            cur = conn.execute(
                """
                INSERT INTO usuarios (nome, email, perfil, ativo, senha_hash, especialidade, crm)
                VALUES (?, ?, 'MEDICO', 1, ?, ?, ?)
                """,
                (
                    "Dra. Fernanda Lima (DEMO)",
                    "medico@saudemaisvoce.com",
                    hash_senha("medico123"),
                    "Clínica Médica (demonstração)",
                    "0000 (DEMO - sem validade)",
                ),
            )
            medico_id = cur.lastrowid
        else:
            medico_id = medico["id"]

        # 3. Dados iniciais de demonstração (somente quando não há pacientes cadastrados)
        if conn.execute("SELECT COUNT(*) FROM pacientes").fetchone()[0] == 0:
            agora = agora_iso()
            exp_24h = expira_token_24h()
            venc_padrao = (datetime.now() + timedelta(days=25)).strftime("%Y-%m-%d")

            cur = conn.execute(
                """
                INSERT INTO pacientes
                    (titular_id, nome, cpf, carteirinha_codigo, status_assinatura,
                     token_acesso, token_expira_em, data_cadastro,
                     data_nascimento, altura_cm, peso_kg, tipo_sanguineo, dieta,
                     telefone, email, assinatura_vencimento)
                VALUES (NULL, ?, ?, ?, 'ATIVO', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "João da Silva (DEMO)",
                    "52998224725",
                    "SMV-001245",
                    "7F3A-9B2C",
                    exp_24h,
                    agora,
                    "1985-05-15",
                    175,
                    78.0,
                    "O+",
                    "Equilibrada",
                    "(11) 98765-4321",
                    "paciente@saudemaisvoce.com",
                    venc_padrao,
                ),
            )
            joao_id = cur.lastrowid

            conn.execute(
                """
                INSERT INTO pacientes
                    (titular_id, nome, cpf, carteirinha_codigo, status_assinatura,
                     token_acesso, token_expira_em, data_cadastro,
                     data_nascimento, altura_cm, peso_kg, tipo_sanguineo, dieta,
                     telefone, email, assinatura_vencimento)
                VALUES (NULL, ?, ?, ?, 'ATIVO', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "Maria Oliveira",
                    "39053344705",
                    "SMV-001246",
                    gerar_token(),
                    exp_24h,
                    agora,
                    "1990-08-22",
                    165,
                    62.5,
                    "A+",
                    "Baixo sódio",
                    "(11) 99123-4567",
                    "maria.oliveira@email.com",
                    (datetime.now() + timedelta(days=40)).strftime("%Y-%m-%d"),
                ),
            )
            maria_id = conn.execute(
                "SELECT id FROM pacientes WHERE carteirinha_codigo = 'SMV-001246'"
            ).fetchone()["id"]

            conn.execute(
                """
                INSERT INTO pacientes
                    (titular_id, nome, cpf, carteirinha_codigo, status_assinatura,
                     token_acesso, token_expira_em, data_cadastro,
                     data_nascimento, altura_cm, peso_kg, tipo_sanguineo, dieta,
                     telefone, email, assinatura_vencimento)
                VALUES (NULL, ?, ?, ?, 'BLOQUEADO', NULL, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "Carlos Santos",
                    "11144477735",
                    "SMV-001247",
                    agora,
                    "1978-03-10",
                    180,
                    89.0,
                    "B+",
                    "Controlada (glicemia)",
                    "(11) 97654-3210",
                    "carlos.santos@email.com",
                    (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d"),
                ),
            )

            conn.execute(
                """
                INSERT INTO pacientes
                    (titular_id, nome, cpf, carteirinha_codigo, status_assinatura,
                     token_acesso, token_expira_em, data_cadastro,
                     data_nascimento, altura_cm, peso_kg, tipo_sanguineo, dieta,
                     telefone, email, assinatura_vencimento)
                VALUES (NULL, ?, ?, ?, 'ATIVO', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "Ana Souza",
                    "12345678909",
                    "SMV-001248",
                    gerar_token(),
                    exp_24h,
                    agora,
                    "1994-11-04",
                    168,
                    60.0,
                    "AB+",
                    "Vegetariana",
                    "(11) 96543-2109",
                    "ana.souza@email.com",
                    (datetime.now() + timedelta(days=60)).strftime("%Y-%m-%d"),
                ),
            )

            # Um dependente já aprovado para Maria Oliveira
            conn.execute(
                """
                INSERT INTO pacientes
                    (titular_id, nome, cpf, documento_ref, parentesco,
                     carteirinha_codigo, status_assinatura, token_acesso,
                     token_expira_em, data_cadastro, data_nascimento, tipo_sanguineo)
                VALUES (?, ?, NULL, ?, ?, ?, 'ATIVO', ?, ?, ?, ?, ?)
                """,
                (
                    maria_id,
                    "Pedro Oliveira",
                    "RG 45.678.901-2",
                    "Filho(a)",
                    "SMV-001249",
                    gerar_token(),
                    exp_24h,
                    agora,
                    "2016-02-14",
                    "A+",
                ),
            )

            # Conta de login do paciente João da Silva
            pac_user = conn.execute(
                "SELECT id FROM usuarios WHERE email = ?", ("paciente@saudemaisvoce.com",)
            ).fetchone()
            if not pac_user:
                conn.execute(
                    """
                    INSERT INTO usuarios (nome, email, perfil, ativo, senha_hash, paciente_id)
                    VALUES (?, ?, 'PACIENTE', 1, ?, ?)
                    """,
                    (
                        "João da Silva (DEMO)",
                        "paciente@saudemaisvoce.com",
                        hash_senha("paciente123"),
                        joao_id,
                    ),
                )

            # Solicitações de dependente pendentes
            conn.execute(
                """
                INSERT INTO solicitacoes_dependente
                    (titular_id, nome_dependente, documento_ref, parentesco, observacao, status, criado_em)
                VALUES (?, ?, ?, ?, ?, 'PENDENTE', ?)
                """,
                (
                    joao_id,
                    "Lucas Silva",
                    "RG 123.456-SP",
                    "Filho(a)",
                    "Certidão e RG anexados na secretaria.",
                    agora,
                ),
            )
            conn.execute(
                """
                INSERT INTO solicitacoes_dependente
                    (titular_id, nome_dependente, documento_ref, parentesco, observacao, status, criado_em)
                VALUES (?, ?, ?, ?, ?, 'PENDENTE', ?)
                """,
                (
                    maria_id,
                    "Maria Eduarda",
                    "RG 987.654-SP",
                    "Filho(a)",
                    "Solicitação de inclusão familiar.",
                    (datetime.now() - timedelta(days=1)).isoformat(sep=" ", timespec="seconds"),
                ),
            )

            # Consultas online de exemplo
            conn.execute(
                """
                INSERT INTO consultas_online
                    (paciente_id, medico_id, horario_proposto, status, link_meet, motivo, criado_em)
                VALUES (?, ?, ?, 'CONFIRMADA', ?, ?, ?)
                """,
                (
                    joao_id,
                    medico_id,
                    (datetime.now() + timedelta(days=1, hours=2)).isoformat(
                        sep=" ", timespec="seconds"
                    ),
                    "https://meet.google.com/smv-joao-001",
                    "Retorno — acompanhamento de pressão arterial",
                    agora,
                ),
            )
            conn.execute(
                """
                INSERT INTO consultas_online
                    (paciente_id, medico_id, horario_proposto, status, link_meet, motivo, criado_em)
                VALUES (?, ?, ?, 'SOLICITADA', NULL, ?, ?)
                """,
                (
                    maria_id,
                    medico_id,
                    (datetime.now() + timedelta(days=3)).isoformat(
                        sep=" ", timespec="seconds"
                    ),
                    "Avaliação de exames de rotina",
                    agora,
                ),
            )

            # Alarmes de medicação para João da Silva
            conn.execute(
                """
                INSERT INTO medicacao_alarmes
                    (paciente_id, remedio, dosagem, horarios, observacoes, ativo, criado_em)
                VALUES (?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    joao_id,
                    "EXEMPLO DEMO - não é medicamento",
                    "Sem dosagem",
                    "08:00 · 16:00 · 00:00",
                    "Registro fictício para demonstração; não usar como orientação clínica.",
                    agora,
                ),
            )
            conn.execute(
                """
                INSERT INTO medicacao_alarmes
                    (paciente_id, remedio, dosagem, horarios, observacoes, ativo, criado_em)
                VALUES (?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    joao_id,
                    "EXEMPLO DEMO - não é medicamento",
                    "Sem dosagem",
                    "12:00",
                    "Registro fictício para demonstração; não usar como orientação clínica.",
                    agora,
                ),
            )

        # Preenche somente campos vazios do perfil de demonstração. Os valores
        # editados pelo administrador pelo CRUD são preservados nas próximas inicializações.
        conn.execute(
            """UPDATE usuarios SET nome = 'Dra. Fernanda Lima (DEMO)',
               especialidade = 'Clínica Médica (demonstração)',
               crm = '0000 (DEMO - sem validade)', crm_uf = 'SP',
               rqe = COALESCE(rqe, 'RQE-DEMO-0000 (sem validade)'),
               telefone = COALESCE(telefone, '(11) 90000-0001')
               WHERE email = 'medico@saudemaisvoce.com'
                 AND (crm IN ('CRM-SP 142890', 'CRM-DEMO-SP-0000 (sem validade)') OR crm IS NULL)"""
        )
        conn.execute(
            """UPDATE usuarios SET codigo_medico = COALESCE(codigo_medico, 'SMV-MED-DEMO-001')
               WHERE email = 'medico@saudemaisvoce.com'"""
        )
        conn.execute(
            """UPDATE pacientes SET nome = 'João da Silva (DEMO)',
               nome_mae = COALESCE(nome_mae, 'Exemplo da Silva (DEMO)'),
               endereco = COALESCE(endereco, 'Rua de Exemplo, 100 - São Paulo/SP - CEP 00000-000 (DEMO)'),
               email = CASE WHEN email = 'paciente@saudemaisvoce.com'
                   THEN 'paciente.demo@example.test'
                   ELSE COALESCE(email, 'paciente.demo@example.test') END,
               telefone = CASE WHEN telefone = '(11) 98765-4321'
                   THEN '(11) 90000-0000'
                   ELSE COALESCE(telefone, '(11) 90000-0000') END,
               plano_operadora = COALESCE(plano_operadora, 'Operadora Fictícia (DEMO)'),
               plano_nome = COALESCE(plano_nome, 'Plano Demonstração Essencial'),
               plano_matricula = COALESCE(plano_matricula, 'MATRICULA-DEMO-001'),
               plano_registro_ans = COALESCE(plano_registro_ans, 'SEM REGISTRO - DADO FICTÍCIO'),
               alergias = COALESCE(alergias, 'Exemplo fictício: informação a confirmar com o paciente.'),
               condicoes_cronicas = COALESCE(condicoes_cronicas, 'Exemplo fictício: não usar para decisão clínica.'),
               medicamentos_uso = COALESCE(medicamentos_uso, 'Nenhum informado (dado de demonstração).'),
               contato_emergencia = COALESCE(contato_emergencia, 'Contato fictício de demonstração'),
               telefone_emergencia = COALESCE(telefone_emergencia, '(11) 90000-0002')
               WHERE email = 'paciente@saudemaisvoce.com'
                 AND nome IN ('João da Silva', 'João da Silva (DEMO)')"""
        )
        conn.execute(
            """UPDATE usuarios SET nome = 'João da Silva (DEMO)'
               WHERE email = 'paciente@saudemaisvoce.com' AND nome = 'João da Silva'"""
        )
        conn.execute(
            """UPDATE medicacao_alarmes SET remedio = 'EXEMPLO DEMO - não é medicamento',
               dosagem = 'Sem dosagem',
               observacoes = 'Registro fictício para demonstração; não usar como orientação clínica.'
               WHERE paciente_id = (SELECT paciente_id FROM usuarios
                   WHERE email = 'paciente@saudemaisvoce.com')
                 AND remedio IN ('Losartana', 'Vitamina D3')"""
        )


# ------------------------- Autenticação -------------------------


def autenticar_usuario(email: str, senha: str) -> dict[str, Any] | None:
    email_norm = (email or "").strip().lower()
    if not email_norm or not senha:
        return None
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM usuarios WHERE LOWER(email) = ? AND ativo = 1",
            (email_norm,),
        ).fetchone()
    if not row:
        return None
    if not verificar_senha(senha, row["senha_hash"]):
        return None
    return dict(row)


# ------------------------- Usuários -------------------------


def listar_usuarios(perfil: str | None = None) -> list[dict[str, Any]]:
    with get_connection() as conn:
        if perfil:
            rows = conn.execute(
                """
                SELECT u.*, p.nome AS paciente_nome
                FROM usuarios u
                LEFT JOIN pacientes p ON u.paciente_id = p.id
                WHERE u.perfil = ?
                ORDER BY u.nome
                """,
                (perfil,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT u.*, p.nome AS paciente_nome
                FROM usuarios u
                LEFT JOIN pacientes p ON u.paciente_id = p.id
                ORDER BY u.perfil, u.nome
                """
            ).fetchall()
    return [dict(r) for r in rows]


def listar_especialidades_medicas() -> list[str]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT nome FROM especialidades_medicas WHERE ativo = 1 ORDER BY nome COLLATE NOCASE"
        ).fetchall()
    return [str(row["nome"]) for row in rows]


def listar_medicos(
    apenas_ativos: bool = True,
    busca: str = "",
    especialidade: str | None = None,
) -> list[dict[str, Any]]:
    with get_connection() as conn:
        if apenas_ativos:
            rows = conn.execute(
                "SELECT * FROM usuarios WHERE perfil = 'MEDICO' AND ativo = 1 ORDER BY nome"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM usuarios WHERE perfil = 'MEDICO' ORDER BY nome"
            ).fetchall()
    medicos = [dict(r) for r in rows]
    termo = (busca or "").strip().casefold()
    if termo:
        medicos = [
            m for m in medicos
            if termo in (m.get("nome") or "").casefold()
            or termo in (m.get("codigo_medico") or "").casefold()
            or termo in (m.get("especialidade") or "").casefold()
            or termo in (m.get("crm") or "").casefold()
            or termo in (m.get("crm_uf") or "").casefold()
        ]
    if especialidade:
        medicos = [
            m for m in medicos
            if (m.get("especialidade") or "").casefold().replace(" (demonstração)", "").strip()
            == especialidade.casefold().strip()
        ]
    return medicos


def criar_usuario(
    nome: str,
    email: str,
    perfil: str,
    ativo: bool = True,
    senha: str = "123456",
    paciente_id: int | None = None,
    especialidade: str | None = None,
    crm: str | None = None,
    crm_uf: str | None = None,
    rqe: str | None = None,
    telefone: str | None = None,
) -> int:
    nome_clean = nome.strip()
    email_clean = email.strip().lower()
    if not nome_clean or not email_clean:
        raise ValueError("Nome e e-mail são obrigatórios.")
    if "@" not in email_clean:
        raise ValueError("Informe um e-mail válido.")
    if perfil not in PERFIS:
        raise ValueError("Perfil inválido.")
    if len(senha) < 6:
        raise ValueError("A senha deve ter pelo menos 6 caracteres.")
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO usuarios
                (nome, email, perfil, ativo, senha_hash, paciente_id, especialidade, crm, crm_uf, rqe, telefone, codigo_medico)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                nome_clean,
                email_clean,
                perfil,
                1 if ativo else 0,
                hash_senha(senha),
                paciente_id if perfil == "PACIENTE" else None,
                especialidade.strip() if especialidade else None,
                crm.strip() if crm else None,
                crm_uf.strip().upper() if crm_uf else None,
                rqe.strip() if rqe else None,
                telefone.strip() if telefone else None,
                gerar_codigo_medico() if perfil == "MEDICO" else None,
            ),
        )
        return int(cur.lastrowid)


def atualizar_usuario_ativo(uid: int, ativo: bool) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE usuarios SET ativo = ? WHERE id = ?", (1 if ativo else 0, uid)
        )


def atualizar_perfil_medico(
    uid: int,
    nome: str,
    email: str,
    especialidade: str | None,
    crm: str | None,
    crm_uf: str | None,
    rqe: str | None,
    telefone: str | None,
) -> None:
    nome_limpo = (nome or "").strip()
    email_limpo = (email or "").strip().lower()
    if not nome_limpo or "@" not in email_limpo:
        raise ValueError("Informe nome completo e e-mail válido.")
    with get_connection() as conn:
        conn.execute(
            """UPDATE usuarios SET nome = ?, email = ?, especialidade = ?, crm = ?,
               crm_uf = ?, rqe = ?, telefone = ? WHERE id = ? AND perfil = 'MEDICO'""",
            (
                nome_limpo,
                email_limpo,
                (especialidade or "").strip() or None,
                (crm or "").strip() or None,
                (crm_uf or "").strip().upper() or None,
                (rqe or "").strip() or None,
                (telefone or "").strip() or None,
                uid,
            ),
        )


def redefinir_senha_usuario(uid: int, nova_senha: str) -> None:
    if len(nova_senha) < 6:
        raise ValueError("A nova senha deve ter pelo menos 6 caracteres.")
    with get_connection() as conn:
        conn.execute(
            "UPDATE usuarios SET senha_hash = ? WHERE id = ?",
            (hash_senha(nova_senha), uid),
        )


def excluir_usuario(uid: int) -> None:
    with get_connection() as conn:
        n_arq = conn.execute(
            "SELECT COUNT(*) FROM arquivos_medicos WHERE enviado_por_usuario_id = ?", (uid,)
        ).fetchone()[0]
        n_cons = conn.execute(
            "SELECT COUNT(*) FROM consultas_online WHERE medico_id = ?", (uid,)
        ).fetchone()[0]
        if n_arq > 0 or n_cons > 0:
            raise ValueError(
                f"Usuário possui {n_arq} arquivo(s) e {n_cons} consulta(s) vinculados. "
                "Desative-o em vez de excluir."
            )
        conn.execute(
            "UPDATE solicitacoes_dependente SET decidido_por_usuario_id = NULL WHERE decidido_por_usuario_id = ?",
            (uid,),
        )
        conn.execute("DELETE FROM solicitacoes_token_acesso WHERE medico_id = ?", (uid,))
        conn.execute("DELETE FROM usuarios WHERE id = ?", (uid,))


# ------------------------- Pacientes -------------------------


def listar_pacientes(busca: str = "") -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT p.*, t.nome AS titular_nome
            FROM pacientes p
            LEFT JOIN pacientes t ON p.titular_id = t.id
            ORDER BY p.nome
            """
        ).fetchall()
    resultados = [dict(r) for r in rows]
    termo = (busca or "").strip().lower()
    if termo:
        termo_dig = re.sub(r"\D", "", termo)
        filtrados = []
        for p in resultados:
            nome_ok = termo in (p["nome"] or "").lower()
            cart_ok = termo in (p["carteirinha_codigo"] or "").lower()
            doc_ok = termo in (p["documento_ref"] or "").lower()
            cpf_ok = bool(termo_dig and termo_dig in (p["cpf"] or ""))
            if nome_ok or cart_ok or doc_ok or cpf_ok:
                filtrados.append(p)
        return filtrados
    return resultados


def listar_titulares() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM pacientes WHERE titular_id IS NULL ORDER BY nome"
        ).fetchall()
    return [dict(r) for r in rows]


def listar_dependentes(titular_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM pacientes
            WHERE titular_id = ?
            ORDER BY nome
            """,
            (titular_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def listar_pacientes_familia(paciente_id: int) -> list[dict[str, Any]]:
    paciente = obter_paciente(paciente_id)
    if not paciente:
        return []
    titular_id = paciente.get("titular_id") or paciente_id
    titular = obter_paciente(titular_id)
    return ([titular] if titular else []) + listar_dependentes(titular_id)


def obter_paciente(pid: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT p.*, t.nome AS titular_nome
            FROM pacientes p
            LEFT JOIN pacientes t ON p.titular_id = t.id
            WHERE p.id = ?
            """,
            (pid,),
        ).fetchone()
    return dict(row) if row else None


def criar_paciente(
    nome: str,
    cpf: str | None = None,
    titular_id: int | None = None,
    status_assinatura: str = "ATIVO",
    gerar_token_acesso: bool = True,
    documento_ref: str | None = None,
    parentesco: str | None = None,
    data_nascimento: str | None = None,
    altura_cm: int | None = None,
    peso_kg: float | None = None,
    tipo_sanguineo: str | None = None,
    dieta: str | None = None,
    telefone: str | None = None,
    email: str | None = None,
    assinatura_vencimento: str | None = None,
    nome_mae: str | None = None,
    endereco: str | None = None,
    plano_operadora: str | None = None,
    plano_nome: str | None = None,
    plano_matricula: str | None = None,
    plano_registro_ans: str | None = None,
    alergias: str | None = None,
    condicoes_cronicas: str | None = None,
    medicamentos_uso: str | None = None,
    contato_emergencia: str | None = None,
    telefone_emergencia: str | None = None,
) -> int:
    """Cria titular ou dependente (sem sombrear a função gerar_token)."""
    nome_clean = (nome or "").strip()
    if not nome_clean:
        raise ValueError("O nome do paciente é obrigatório.")

    valido, cpf_limpo, msg = validar_cpf(cpf, obrigatorio=(titular_id is None))
    if not valido:
        raise ValueError(msg)

    if status_assinatura not in STATUSS_ASSINATURA:
        raise ValueError("Status de assinatura inválido.")

    carteirinha = gerar_carteirinha()
    token = gerar_token() if gerar_token_acesso else None
    token_expira = expira_token_24h() if gerar_token_acesso else None
    venc = assinatura_vencimento or (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")

    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO pacientes (
                titular_id, nome, cpf, documento_ref, parentesco,
                carteirinha_codigo, status_assinatura,
                token_acesso, token_expira_em, data_cadastro,
                data_nascimento, altura_cm, peso_kg, tipo_sanguineo,
                dieta, telefone, email, assinatura_vencimento, nome_mae, endereco,
                plano_operadora, plano_nome, plano_matricula, plano_registro_ans,
                alergias, condicoes_cronicas, medicamentos_uso, contato_emergencia,
                telefone_emergencia
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                titular_id,
                nome_clean,
                cpf_limpo,
                (documento_ref or "").strip() or None,
                (parentesco or "").strip() or None,
                carteirinha,
                status_assinatura,
                token,
                token_expira,
                agora_iso(),
                data_nascimento or None,
                altura_cm or None,
                peso_kg or None,
                (tipo_sanguineo or "").strip() or None,
                (dieta or "").strip() or None,
                (telefone or "").strip() or None,
                (email or "").strip().lower() or None,
                venc,
                (nome_mae or "").strip() or None,
                (endereco or "").strip() or None,
                (plano_operadora or "").strip() or None,
                (plano_nome or "").strip() or None,
                (plano_matricula or "").strip() or None,
                (plano_registro_ans or "").strip() or None,
                (alergias or "").strip() or None,
                (condicoes_cronicas or "").strip() or None,
                (medicamentos_uso or "").strip() or None,
                (contato_emergencia or "").strip() or None,
                (telefone_emergencia or "").strip() or None,
            ),
        )
        return int(cur.lastrowid)


def atualizar_paciente(
    pid: int,
    nome: str,
    cpf: str | None,
    status_assinatura: str,
    documento_ref: str | None = None,
    data_nascimento: str | None = None,
    altura_cm: int | None = None,
    peso_kg: float | None = None,
    tipo_sanguineo: str | None = None,
    dieta: str | None = None,
    telefone: str | None = None,
    email: str | None = None,
    assinatura_vencimento: str | None = None,
    nome_mae: str | None = None,
    endereco: str | None = None,
    plano_operadora: str | None = None,
    plano_nome: str | None = None,
    plano_matricula: str | None = None,
    plano_registro_ans: str | None = None,
    alergias: str | None = None,
    condicoes_cronicas: str | None = None,
    medicamentos_uso: str | None = None,
    contato_emergencia: str | None = None,
    telefone_emergencia: str | None = None,
) -> None:
    nome_clean = (nome or "").strip()
    if not nome_clean:
        raise ValueError("O nome do paciente é obrigatório.")
    valido, cpf_limpo, msg = validar_cpf(cpf, obrigatorio=False)
    if not valido:
        raise ValueError(msg)
    if status_assinatura not in STATUSS_ASSINATURA:
        raise ValueError("Status de assinatura inválido.")

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE pacientes SET
                nome = ?, cpf = ?, status_assinatura = ?, documento_ref = ?,
                data_nascimento = ?, altura_cm = ?, peso_kg = ?,
                tipo_sanguineo = ?, dieta = ?, telefone = ?, email = ?,
                assinatura_vencimento = ?, nome_mae = ?, endereco = ?,
                plano_operadora = ?, plano_nome = ?, plano_matricula = ?,
                plano_registro_ans = ?, alergias = ?, condicoes_cronicas = ?,
                medicamentos_uso = ?, contato_emergencia = ?, telefone_emergencia = ?
            WHERE id = ?
            """,
            (
                nome_clean,
                cpf_limpo,
                status_assinatura,
                (documento_ref or "").strip() or None,
                data_nascimento or None,
                altura_cm or None,
                peso_kg or None,
                (tipo_sanguineo or "").strip() or None,
                (dieta or "").strip() or None,
                (telefone or "").strip() or None,
                (email or "").strip().lower() or None,
                assinatura_vencimento or None,
                (nome_mae or "").strip() or None,
                (endereco or "").strip() or None,
                (plano_operadora or "").strip() or None,
                (plano_nome or "").strip() or None,
                (plano_matricula or "").strip() or None,
                (plano_registro_ans or "").strip() or None,
                (alergias or "").strip() or None,
                (condicoes_cronicas or "").strip() or None,
                (medicamentos_uso or "").strip() or None,
                (contato_emergencia or "").strip() or None,
                (telefone_emergencia or "").strip() or None,
                pid,
            ),
        )


def toggle_status_assinatura(pid: int, status: str) -> None:
    if status not in STATUSS_ASSINATURA:
        raise ValueError("Status inválido.")
    with get_connection() as conn:
        conn.execute(
            "UPDATE pacientes SET status_assinatura = ? WHERE id = ?", (status, pid)
        )


def renovar_token_acesso(pid: int, forcar: bool = False) -> tuple[str, str]:
    novo_token = gerar_token()
    expira = expira_token_24h()
    agora = datetime.now()
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        paciente = conn.execute(
            "SELECT status_assinatura, token_acesso, token_expira_em, token_consumido_em "
            "FROM pacientes WHERE id = ?",
            (pid,),
        ).fetchone()
        if not paciente:
            raise ValueError("Paciente nao encontrado.")
        if paciente["status_assinatura"] != "ATIVO":
            raise ValueError("Nao e possivel gerar token com assinatura bloqueada.")
        if token_esta_valido(paciente)[0] and not forcar:
            raise ValueError("Ja existe um token valido. Use esse codigo ou aguarde o atendimento.")
        consumido = parse_iso(paciente["token_consumido_em"])
        if consumido and agora < consumido + timedelta(hours=12) and not forcar:
            disponivel = formatar_data_br(
                (consumido + timedelta(hours=12)).isoformat(sep=" ", timespec="seconds"), True
            )
            raise ValueError(f"Um novo token podera ser gerado apos {disponivel}.")
        conn.execute(
            "UPDATE pacientes SET token_acesso = ?, token_expira_em = ? WHERE id = ?",
            (novo_token, expira, pid),
        )
    return novo_token, expira


def solicitar_token_acesso(paciente_id: int, medico_id: int) -> int:
    agora = datetime.now()
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        medico = conn.execute(
            "SELECT id FROM usuarios WHERE id = ? AND perfil = 'MEDICO' AND ativo = 1",
            (medico_id,),
        ).fetchone()
        paciente = conn.execute(
            "SELECT status_assinatura, token_acesso, token_expira_em, token_consumido_em "
            "FROM pacientes WHERE id = ?",
            (paciente_id,),
        ).fetchone()
        if not medico or not paciente:
            raise ValueError("Medico ou paciente nao encontrado/ativo.")
        if paciente["status_assinatura"] != "ATIVO":
            raise ValueError("A assinatura do paciente esta bloqueada.")
        if token_esta_valido(paciente)[0]:
            raise ValueError("O paciente ja possui um token valido para compartilhar.")
        consumido = parse_iso(paciente["token_consumido_em"])
        if consumido and agora < consumido + timedelta(hours=12):
            disponivel = formatar_data_br(
                (consumido + timedelta(hours=12)).isoformat(sep=" ", timespec="seconds"), True
            )
            raise ValueError(f"Voce podera solicitar outro token apos {disponivel}.")
        pendente = conn.execute(
            """SELECT id FROM solicitacoes_token_acesso
               WHERE paciente_id = ? AND medico_id = ? AND status = 'PENDENTE'
               ORDER BY id DESC LIMIT 1""",
            (paciente_id, medico_id),
        ).fetchone()
        if pendente:
            return int(pendente["id"])
        cur = conn.execute(
            """INSERT INTO solicitacoes_token_acesso (paciente_id, medico_id, criado_em)
               VALUES (?, ?, ?)""",
            (paciente_id, medico_id, agora_iso()),
        )
        return int(cur.lastrowid)


def listar_solicitacoes_token(paciente_id: int, apenas_pendentes: bool = True) -> list[dict[str, Any]]:
    filtro = "AND s.status = 'PENDENTE'" if apenas_pendentes else ""
    with get_connection() as conn:
        rows = conn.execute(
            f"""SELECT s.*, u.nome AS medico_nome, u.codigo_medico, u.especialidade
                FROM solicitacoes_token_acesso s
                JOIN usuarios u ON u.id = s.medico_id
                WHERE s.paciente_id = ? {filtro}
                ORDER BY s.criado_em DESC""",
            (paciente_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def gerar_token_solicitado(paciente_id: int, solicitacao_id: int) -> tuple[str, str]:
    novo_token = gerar_token()
    expira = expira_token_24h()
    agora = datetime.now()
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        solicitacao = conn.execute(
            """SELECT id FROM solicitacoes_token_acesso
               WHERE id = ? AND paciente_id = ? AND status = 'PENDENTE'""",
            (solicitacao_id, paciente_id),
        ).fetchone()
        paciente = conn.execute(
            "SELECT status_assinatura, token_acesso, token_expira_em, token_consumido_em "
            "FROM pacientes WHERE id = ?",
            (paciente_id,),
        ).fetchone()
        if not solicitacao or not paciente:
            raise ValueError("Solicitacao nao esta mais pendente.")
        if paciente["status_assinatura"] != "ATIVO":
            raise ValueError("A assinatura esta bloqueada.")
        if token_esta_valido(paciente)[0]:
            raise ValueError("Ja existe um token valido. Compartilhe-o com o medico.")
        consumido = parse_iso(paciente["token_consumido_em"])
        if consumido and agora < consumido + timedelta(hours=12):
            raise ValueError("O prazo de 12 horas para um novo token ainda nao terminou.")
        conn.execute(
            "UPDATE pacientes SET token_acesso = ?, token_expira_em = ? WHERE id = ?",
            (novo_token, expira, paciente_id),
        )
        conn.execute(
            "UPDATE solicitacoes_token_acesso SET status = 'GERADO', atendido_em = ? WHERE id = ?",
            (agora_iso(), solicitacao_id),
        )
    return novo_token, expira


def validar_token_paciente(
    token_digitado: str,
    paciente_id: int | None = None,
    medico_id: int | None = None,
) -> tuple[dict[str, Any] | None, str]:
    """Consome atomicamente o token; o perfil fica ligado a sessao medica ativa."""
    norm = normalizar_token(token_digitado)
    if not norm:
        return None, "Informe um token de acesso."

    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        filtros = ["p.token_acesso IS NOT NULL"]
        params: list[Any] = []
        if paciente_id is not None:
            filtros.append("p.id = ?")
            params.append(paciente_id)
        rows = conn.execute(
            f"""SELECT p.*, t.nome AS titular_nome
                FROM pacientes p LEFT JOIN pacientes t ON p.titular_id = t.id
                WHERE {' AND '.join(filtros)}""",
            params,
        ).fetchall()
        if medico_id is not None:
            medico = conn.execute(
                "SELECT id FROM usuarios WHERE id = ? AND perfil = 'MEDICO' AND ativo = 1",
                (medico_id,),
            ).fetchone()
            if not medico:
                return None, "Conta medica inativa ou invalida."

        for row in rows:
            if not hmac.compare_digest(normalizar_token(row["token_acesso"]), norm):
                continue
            paciente = dict(row)
            if paciente["status_assinatura"] != "ATIVO":
                return None, "A assinatura deste paciente esta BLOQUEADA."
            valido, expira = token_esta_valido(paciente)
            if not valido:
                exp_txt = formatar_data_br(paciente["token_expira_em"], incluir_hora=True)
                return None, f"Token expirado em {exp_txt}. Peca ao paciente para gerar um novo."
            atualizado = conn.execute(
                """UPDATE pacientes SET token_acesso = NULL, token_expira_em = NULL,
                   token_consumido_em = ? WHERE id = ? AND token_acesso = ?""",
                (agora_iso(), paciente["id"], row["token_acesso"]),
            )
            if atualizado.rowcount != 1:
                return None, "Este token ja foi usado. Solicite outro ao paciente."
            if medico_id is not None:
                conn.execute(
                    "UPDATE tokens_compartilhados SET usado_em = ? WHERE paciente_id = ? AND medico_id = ? AND token = ? AND usado_em IS NULL",
                    (agora_iso(), paciente["id"], medico_id, row["token_acesso"]),
                )
            return paciente, "Token de uso unico validado. Acesso ativo ate encerrar a sessao medica."

    return None, "Token nao encontrado. Verifique os caracteres digitados."


def compartilhar_token_com_medico(paciente_id: int, medico_id: int) -> None:
    with get_connection() as conn:
        paciente = conn.execute("SELECT * FROM pacientes WHERE id = ?", (paciente_id,)).fetchone()
        medico = conn.execute(
            "SELECT id FROM usuarios WHERE id = ? AND perfil = 'MEDICO' AND ativo = 1",
            (medico_id,),
        ).fetchone()
        if not paciente or not medico:
            raise ValueError("Paciente ou médico não encontrado/ativo.")
        valido, _ = token_esta_valido(dict(paciente))
        if not valido:
            raise ValueError("Gere um token válido antes de compartilhar.")
        conn.execute(
            """INSERT INTO tokens_compartilhados
               (paciente_id, medico_id, token, expira_em, compartilhado_em)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(paciente_id, medico_id, token) DO UPDATE SET
                 compartilhado_em = excluded.compartilhado_em, usado_em = NULL""",
            (paciente_id, medico_id, paciente["token_acesso"], paciente["token_expira_em"], agora_iso()),
        )


def listar_tokens_compartilhados_medico(medico_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT tc.id, tc.token, tc.paciente_id, tc.consulta_id, tc.status,
                      tc.criado_em AS compartilhado_em, p.nome AS paciente_nome,
                      p.carteirinha_codigo, c.horario_proposto, c.motivo,
                      'CASO' AS origem
               FROM tokens_consulta tc
               JOIN compartilhamentos_consulta s ON s.token_consulta_id = tc.id
               JOIN pacientes p ON p.id = tc.paciente_id
               JOIN consultas_online c ON c.id = tc.consulta_id
               WHERE s.medico_id = ? AND tc.status <> 'ENCERRADO'
               ORDER BY tc.criado_em DESC""",
            (medico_id,),
        ).fetchall()
    return [dict(row) for row in rows]

def gerar_token_consulta(paciente_id: int, consulta_id: int) -> dict[str, Any]:
    with get_connection() as conn:
        consulta = conn.execute(
            "SELECT id, medico_id, status FROM consultas_online WHERE id = ? AND paciente_id = ?",
            (consulta_id, paciente_id),
        ).fetchone()
        if not consulta or consulta["status"] == "CANCELADA":
            raise ValueError("Consulta não encontrada ou cancelada.")
        row = conn.execute("SELECT * FROM tokens_consulta WHERE consulta_id = ?", (consulta_id,)).fetchone()
        if row:
            if row["status"] == "ENCERRADO":
                raise ValueError("Este atendimento já foi encerrado.")
            token_id = row["id"]
            token = row["token"]
        else:
            token = gerar_token()
            cur = conn.execute(
                "INSERT INTO tokens_consulta (consulta_id, paciente_id, token, criado_em) VALUES (?, ?, ?, ?)",
                (consulta_id, paciente_id, token, agora_iso()),
            )
            token_id = int(cur.lastrowid)
        conn.execute(
            "INSERT OR IGNORE INTO compartilhamentos_consulta (token_consulta_id, medico_id, compartilhado_em) VALUES (?, ?, ?)",
            (token_id, consulta["medico_id"], agora_iso()),
        )
        return dict(conn.execute("SELECT * FROM tokens_consulta WHERE id = ?", (token_id,)).fetchone())


def obter_token_consulta(consulta_id: int, paciente_id: int | None = None) -> dict[str, Any] | None:
    filtros = ["tc.consulta_id = ?"]
    params: list[Any] = [consulta_id]
    if paciente_id is not None:
        filtros.append("tc.paciente_id = ?")
        params.append(paciente_id)
    with get_connection() as conn:
        row = conn.execute(
            f"""SELECT tc.*, c.horario_proposto, c.medico_id AS medico_original_id
                FROM tokens_consulta tc JOIN consultas_online c ON c.id = tc.consulta_id
                WHERE {' AND '.join(filtros)}""",
            params,
        ).fetchone()
    return dict(row) if row else None


def listar_tokens_consulta_paciente(paciente_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT tc.*, c.horario_proposto, c.motivo, u.nome AS medico_nome
               FROM tokens_consulta tc
               JOIN consultas_online c ON c.id = tc.consulta_id
               JOIN usuarios u ON u.id = c.medico_id
               WHERE tc.paciente_id = ? ORDER BY c.horario_proposto DESC""",
            (paciente_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def compartilhar_token_consulta(paciente_id: int, consulta_id: int, medico_id: int) -> None:
    with get_connection() as conn:
        caso = conn.execute(
            "SELECT id, status FROM tokens_consulta WHERE paciente_id = ? AND consulta_id = ?",
            (paciente_id, consulta_id),
        ).fetchone()
        medico = conn.execute("SELECT id FROM usuarios WHERE id = ? AND perfil = 'MEDICO' AND ativo = 1", (medico_id,)).fetchone()
        if not caso or caso["status"] == "ENCERRADO":
            raise ValueError("Gere um token para este atendimento antes de compartilhar.")
        if not medico:
            raise ValueError("Médico não encontrado ou inativo.")
        conn.execute(
            "INSERT INTO compartilhamentos_consulta (token_consulta_id, medico_id, compartilhado_em) VALUES (?, ?, ?) ON CONFLICT(token_consulta_id, medico_id) DO UPDATE SET compartilhado_em = excluded.compartilhado_em",
            (caso["id"], medico_id, agora_iso()),
        )


def iniciar_sessao_consulta(token_consulta_id: int, medico_id: int) -> dict[str, Any]:
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        caso = conn.execute(
            """SELECT tc.*, c.status AS consulta_status FROM tokens_consulta tc
               JOIN consultas_online c ON c.id = tc.consulta_id
               JOIN compartilhamentos_consulta s ON s.token_consulta_id = tc.id
               WHERE tc.id = ? AND s.medico_id = ?""",
            (token_consulta_id, medico_id),
        ).fetchone()
        if not caso or caso["status"] == "ENCERRADO" or caso["consulta_status"] == "CANCELADA":
            raise ValueError("O token não autoriza este atendimento ou o caso foi encerrado.")
        ativa = conn.execute(
            "SELECT * FROM sessoes_consulta WHERE token_consulta_id = ? AND status = 'ATIVA'",
            (token_consulta_id,),
        ).fetchone()
        if ativa:
            if ativa["medico_id"] == medico_id:
                return dict(ativa)
            raise ValueError("Outro médico já está com uma sessão ativa neste atendimento.")
        outra_sessao = conn.execute(
            "SELECT id FROM sessoes_consulta WHERE medico_id = ? AND status = 'ATIVA'",
            (medico_id,),
        ).fetchone()
        if outra_sessao:
            raise ValueError("Pause ou finalize sua sessão ativa antes de abrir outro atendimento.")
        cur = conn.execute(
            "INSERT INTO sessoes_consulta (token_consulta_id, medico_id, iniciada_em) VALUES (?, ?, ?)",
            (token_consulta_id, medico_id, agora_iso()),
        )
        return dict(conn.execute("SELECT * FROM sessoes_consulta WHERE id = ?", (cur.lastrowid,)).fetchone())


def validar_token_consulta(token: str, medico_id: int, paciente_id: int | None = None) -> dict[str, Any] | None:
    norm = normalizar_token(token)
    if not norm:
        return None
    with get_connection() as conn:
        filtro_paciente = "AND tc.paciente_id = ?" if paciente_id is not None else ""
        params: list[Any] = [norm, medico_id]
        if paciente_id is not None:
            params.append(paciente_id)
        row = conn.execute(
            f"""SELECT tc.id, tc.paciente_id FROM tokens_consulta tc
               JOIN compartilhamentos_consulta s ON s.token_consulta_id = tc.id
               WHERE UPPER(REPLACE(tc.token, '-', '')) = ? AND s.medico_id = ?
                 AND tc.status <> 'ENCERRADO' {filtro_paciente}""",
            params,
        ).fetchone()
    if not row:
        return None
    sessao = iniciar_sessao_consulta(row["id"], medico_id)
    return {"paciente_id": row["paciente_id"], "sessao_id": sessao["id"], "token_consulta_id": row["id"]}


def listar_sessoes_consulta(consulta_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT s.*, u.nome AS medico_nome, u.especialidade,
                      d.nome AS encaminhado_medico_nome, d.especialidade AS encaminhado_especialidade
               FROM sessoes_consulta s
               JOIN tokens_consulta tc ON tc.id = s.token_consulta_id
               JOIN usuarios u ON u.id = s.medico_id
               LEFT JOIN usuarios d ON d.id = s.encaminhado_medico_id
               WHERE tc.consulta_id = ? ORDER BY s.iniciada_em""",
            (consulta_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def obter_sessao_consulta(sessao_id: int, medico_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            """SELECT s.*, tc.consulta_id, tc.paciente_id, tc.status AS caso_status,
                      c.horario_proposto, c.motivo
               FROM sessoes_consulta s JOIN tokens_consulta tc ON tc.id = s.token_consulta_id
               JOIN consultas_online c ON c.id = tc.consulta_id
               WHERE s.id = ? AND s.medico_id = ?""",
            (sessao_id, medico_id),
        ).fetchone()
    return dict(row) if row else None


def obter_sessao_ativa_paciente(paciente_id: int) -> dict[str, Any] | None:
    """Retorna a sessão de consulta ativa do paciente para avisos em tempo real."""
    with get_connection() as conn:
        row = conn.execute(
            """SELECT s.id AS sessao_id, s.iniciada_em, c.id AS consulta_id,
                      c.link_meet, c.horario_proposto, u.nome AS medico_nome
               FROM sessoes_consulta s
               JOIN tokens_consulta tc ON tc.id = s.token_consulta_id
               JOIN consultas_online c ON c.id = tc.consulta_id
               JOIN usuarios u ON u.id = s.medico_id
               WHERE tc.paciente_id = ? AND s.status = 'ATIVA'
               ORDER BY s.iniciada_em DESC LIMIT 1""",
            (paciente_id,),
        ).fetchone()
    return dict(row) if row else None


def salvar_detalhes_sessao(
    sessao_id: int, medico_id: int, queixa_principal: str,
    historia_clinica: str, avaliacao: str, plano_tratamento: str,
    prescricao_orientacoes: str, observacoes: str,
) -> None:
    with get_connection() as conn:
        cur = conn.execute(
            """UPDATE sessoes_consulta SET queixa_principal = ?, historia_clinica = ?,
               avaliacao = ?, plano_tratamento = ?, prescricao_orientacoes = ?, observacoes = ?
               WHERE id = ? AND medico_id = ? AND status = 'ATIVA'""",
            ((queixa_principal or "").strip() or None,
             (historia_clinica or "").strip() or None,
             (avaliacao or "").strip() or None,
             (plano_tratamento or "").strip() or None,
             (prescricao_orientacoes or "").strip() or None,
             (observacoes or "").strip() or None,
             sessao_id, medico_id),
        )
        if cur.rowcount != 1:
            raise ValueError("A sessão não está ativa para este médico.")


def encerrar_sessao_consulta(
    sessao_id: int, medico_id: int, status: str,
    encaminhado_medico_id: int | None = None, resumo: str = "",
) -> None:
    if status not in ("AGUARDANDO_EXAMES", "ENCAMINHADO", "ENCERRADA"):
        raise ValueError("Situação de atendimento inválida.")
    if status == "ENCAMINHADO" and not encaminhado_medico_id:
        raise ValueError("Selecione o médico especialista para o encaminhamento.")
    with get_connection() as conn:
        sessao = conn.execute(
            "SELECT * FROM sessoes_consulta WHERE id = ? AND medico_id = ? AND status = 'ATIVA'",
            (sessao_id, medico_id),
        ).fetchone()
        if not sessao:
            raise ValueError("Sessão ativa não encontrada para este médico.")
        agora = datetime.now()
        inicio = parse_iso(sessao["iniciada_em"])
        duracao = max(0, int((agora - inicio).total_seconds())) if inicio else 0
        conn.execute(
            "UPDATE sessoes_consulta SET status = ?, encerrada_em = ?, duracao_segundos = ?, encaminhado_medico_id = ?, resumo = ? WHERE id = ?",
            (status, agora.isoformat(sep=" ", timespec="seconds"), duracao, encaminhado_medico_id, (resumo or "").strip() or None, sessao_id),
        )
        caso = conn.execute("SELECT token_consulta_id FROM sessoes_consulta WHERE id = ?", (sessao_id,)).fetchone()
        estado_caso = "ENCERRADO" if status == "ENCERRADA" else status
        conn.execute(
            "UPDATE tokens_consulta SET status = ?, encerrado_em = ? WHERE id = ?",
            (estado_caso, agora_iso() if status == "ENCERRADA" else None, caso["token_consulta_id"]),
        )
        if status == "ENCAMINHADO":
            conn.execute(
                "INSERT INTO compartilhamentos_consulta (token_consulta_id, medico_id, compartilhado_em) VALUES (?, ?, ?) ON CONFLICT(token_consulta_id, medico_id) DO UPDATE SET compartilhado_em = excluded.compartilhado_em",
                (caso["token_consulta_id"], encaminhado_medico_id, agora_iso()),
            )
        if status == "ENCERRADA":
            consulta = conn.execute(
                "SELECT consulta_id, paciente_id FROM tokens_consulta WHERE id = ?",
                (caso["token_consulta_id"],),
            ).fetchone()
            conn.execute(
                "INSERT INTO notificacoes_paciente (paciente_id, consulta_id, titulo, mensagem, criado_em) VALUES (?, ?, ?, ?, ?)",
                (consulta["paciente_id"], consulta["consulta_id"], "Atendimento finalizado",
                 "O médico finalizou este atendimento compartilhado. Você já pode iniciar outro atendimento e gerar um token específico.", agora_iso()),
            )

def excluir_paciente(pid: int, excluir_dependentes: bool = False) -> dict[str, int]:
    """Exclusão transacional: remove registros relacionados e apaga arquivos físicos após commit."""
    caminhos_para_apagar: list[Path] = []
    with get_connection() as conn:
        deps = conn.execute(
            "SELECT id FROM pacientes WHERE titular_id = ?", (pid,)
        ).fetchall()
        if deps and not excluir_dependentes:
            raise ValueError(
                f"Este titular possui {len(deps)} dependente(s) vinculado(s). "
                "Marque a opção para excluir dependentes em conjunto ou remova-os antes."
            )

        ids_alvo = [pid] + [d["id"] for d in deps]
        placeholders = ",".join("?" for _ in ids_alvo)

        arqs = conn.execute(
            f"SELECT url_arquivo FROM arquivos_medicos WHERE paciente_id IN ({placeholders})",
            ids_alvo,
        ).fetchall()
        for a in arqs:
            caminho = obter_caminho_arquivo(a["url_arquivo"])
            if caminho is not None:
                caminhos_para_apagar.append(caminho)

        conn.execute(
            f"DELETE FROM medicacao_alarmes WHERE paciente_id IN ({placeholders})", ids_alvo
        )
        conn.execute(
            f"DELETE FROM atendimentos_medicos WHERE paciente_id IN ({placeholders})", ids_alvo
        )
        conn.execute(
            f"DELETE FROM solicitacoes_token_acesso WHERE paciente_id IN ({placeholders})", ids_alvo
        )
        conn.execute(
            f"DELETE FROM consultas_online WHERE paciente_id IN ({placeholders})", ids_alvo
        )
        conn.execute(
            f"DELETE FROM arquivos_medicos WHERE paciente_id IN ({placeholders})", ids_alvo
        )
        conn.execute(
            f"DELETE FROM solicitacoes_dependente WHERE titular_id IN ({placeholders})",
            ids_alvo,
        )
        conn.execute(
            f"UPDATE usuarios SET paciente_id = NULL WHERE paciente_id IN ({placeholders})",
            ids_alvo,
        )
        if deps:
            dep_ids = [d["id"] for d in deps]
            dep_ph = ",".join("?" for _ in dep_ids)
            conn.execute(f"DELETE FROM pacientes WHERE id IN ({dep_ph})", dep_ids)
        conn.execute("DELETE FROM pacientes WHERE id = ?", (pid,))

    # Remove arquivos físicos apenas após o commit bem-sucedido
    arquivos_removidos = 0
    for caminho in caminhos_para_apagar:
        try:
            if caminho.exists():
                caminho.unlink()
                arquivos_removidos += 1
        except OSError:
            pass

    return {"pacientes_removidos": len(ids_alvo), "arquivos_removidos": arquivos_removidos}


# ------------------------- Solicitações de Dependente -------------------------


def listar_solicitacoes_dependente(
    status: str | None = None, titular_id: int | None = None
) -> list[dict[str, Any]]:
    conds = []
    params: list[Any] = []
    if status:
        conds.append("s.status = ?")
        params.append(status)
    if titular_id is not None:
        conds.append("s.titular_id = ?")
        params.append(titular_id)

    where = ("WHERE " + " AND ".join(conds)) if conds else ""
    with get_connection() as conn:
        rows = conn.execute(
            f"""
            SELECT s.*, p.nome AS titular_nome, p.carteirinha_codigo AS titular_carteirinha
            FROM solicitacoes_dependente s
            JOIN pacientes p ON s.titular_id = p.id
            {where}
            ORDER BY
                CASE WHEN s.status = 'PENDENTE' THEN 0 ELSE 1 END,
                s.criado_em DESC
            """,
            params,
        ).fetchall()
    return [dict(r) for r in rows]


def criar_solicitacao_dependente(
    titular_id: int,
    nome_dependente: str,
    documento_ref: str,
    parentesco: str = "Filho(a)",
    cpf_dependente: str | None = None,
    observacao: str | None = None,
) -> int:
    nome_clean = (nome_dependente or "").strip()
    doc_clean = (documento_ref or "").strip()
    if not nome_clean or not doc_clean:
        raise ValueError("Nome do dependente e referência do documento são obrigatórios.")

    valido, cpf_limpo, msg = validar_cpf(cpf_dependente, obrigatorio=False)
    if not valido:
        raise ValueError(msg)

    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO solicitacoes_dependente
                (titular_id, nome_dependente, documento_ref, parentesco,
                 cpf_dependente, observacao, status, criado_em)
            VALUES (?, ?, ?, ?, ?, ?, 'PENDENTE', ?)
            """,
            (
                titular_id,
                nome_clean,
                doc_clean,
                parentesco or "Filho(a)",
                cpf_limpo,
                (observacao or "").strip() or None,
                agora_iso(),
            ),
        )
        return int(cur.lastrowid)


def decidir_solicitacao_dependente(
    sid: int, novo_status: str, admin_usuario_id: int | None = None
) -> dict[str, Any]:
    """Aprova ou recusa apenas solicitações PENDENTES. Grava documento_ref no campo correto."""
    if novo_status not in ("APROVADO", "RECUSADO"):
        raise ValueError("Decisão inválida. Use APROVADO ou RECUSADO.")

    with get_connection() as conn:
        solic = conn.execute(
            "SELECT * FROM solicitacoes_dependente WHERE id = ?", (sid,)
        ).fetchone()
        if not solic:
            raise ValueError("Solicitação não encontrada.")
        if solic["status"] != "PENDENTE":
            raise ValueError(
                f"Esta solicitação já foi decidida ({solic['status']})."
            )

        agora = agora_iso()
        conn.execute(
            """
            UPDATE solicitacoes_dependente
            SET status = ?, decidido_em = ?, decidido_por_usuario_id = ?
            WHERE id = ?
            """,
            (novo_status, agora, admin_usuario_id, sid),
        )

        novo_paciente_id = None
        if novo_status == "APROVADO":
            carteirinha = gerar_carteirinha()
            token = gerar_token()
            cur = conn.execute(
                """
                INSERT INTO pacientes (
                    titular_id, nome, cpf, documento_ref, parentesco,
                    carteirinha_codigo, status_assinatura,
                    token_acesso, token_expira_em, data_cadastro
                )
                VALUES (?, ?, ?, ?, ?, ?, 'ATIVO', ?, ?, ?)
                """,
                (
                    solic["titular_id"],
                    solic["nome_dependente"],
                    solic["cpf_dependente"],  # CPF separado (None se não informado)
                    solic["documento_ref"],   # RG/CNH/etc. no campo correto!
                    solic["parentesco"] or "Filho(a)",
                    carteirinha,
                    token,
                    expira_token_24h(),
                    agora,
                ),
            )
            novo_paciente_id = int(cur.lastrowid)

    return {"status": novo_status, "paciente_id": novo_paciente_id}


# ------------------------- Arquivos Médicos -------------------------


def listar_arquivos(
    paciente_id: int | None = None, consulta_id: int | None = None,
) -> list[dict[str, Any]]:
    conds: list[str] = []
    params: list[Any] = []
    if paciente_id is not None:
        conds.append("a.paciente_id = ?")
        params.append(paciente_id)
    if consulta_id is not None:
        conds.append("a.consulta_id = ?")
        params.append(consulta_id)
    where = "WHERE " + " AND ".join(conds) if conds else ""
    with get_connection() as conn:
        rows = conn.execute(
            f"""
            SELECT a.*, p.nome AS paciente_nome, u.nome AS enviado_por, u.perfil AS enviado_por_perfil
            FROM arquivos_medicos a
            JOIN pacientes p ON a.paciente_id = p.id
            JOIN usuarios u ON a.enviado_por_usuario_id = u.id
            {where}
            ORDER BY a.criado_em DESC
            """,
            params,
        ).fetchall()
    return [dict(r) for r in rows]


def upload_arquivo(
    paciente_id: int,
    tipo: str,
    conteudo_bytes: bytes,
    nome_arquivo: str,
    usuario_id: int,
    descricao: str | None = None,
    consulta_id: int | None = None,
) -> dict[str, Any]:
    """Valida, sanitiza, grava arquivo e insere no banco com rollback físico em erro."""
    if tipo not in TIPOS_ARQUIVO:
        raise ValueError("Tipo de arquivo inválido.")

    ok, msg = validar_upload(nome_arquivo, conteudo_bytes)
    if not ok:
        raise ValueError(msg)

    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    nome_limpo = sanitizar_nome_arquivo(nome_arquivo)
    nome_disco = f"{secrets.token_hex(8)}_{nome_limpo}"
    caminho = UPLOAD_FOLDER / nome_disco
    caminho_rel = str(Path("uploads") / nome_disco)

    caminho.write_bytes(conteudo_bytes)
    try:
        criado_em = agora_iso()
        expira_em = expira_em_54_meses(criado_em)
        with get_connection() as conn:
            if consulta_id is not None:
                consulta = conn.execute(
                    "SELECT id FROM consultas_online WHERE id = ? AND paciente_id = ?",
                    (consulta_id, paciente_id),
                ).fetchone()
                if not consulta:
                    raise ValueError("A consulta associada ao arquivo não pertence a este paciente.")
            cur = conn.execute(
                """
                INSERT INTO arquivos_medicos (
                    paciente_id, enviado_por_usuario_id, consulta_id, tipo, url_arquivo,
                    nome_original, tamanho_bytes, descricao, criado_em, expira_em
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    paciente_id,
                    usuario_id,
                    consulta_id,
                    tipo,
                    caminho_rel,
                    Path(nome_arquivo).name,
                    len(conteudo_bytes),
                    (descricao or "").strip() or None,
                    criado_em,
                    expira_em,
                ),
            )
            aid = int(cur.lastrowid)
    except Exception:
        if caminho.exists():
            try:
                caminho.unlink()
            except OSError:
                pass
        raise

    return {"id": aid, "caminho": caminho_rel, "expira_em": expira_em}


def excluir_arquivo(aid: int) -> None:
    caminho_apagar: Path | None = None
    with get_connection() as conn:
        row = conn.execute(
            "SELECT url_arquivo FROM arquivos_medicos WHERE id = ?", (aid,)
        ).fetchone()
        if not row:
            return
        caminho_apagar = obter_caminho_arquivo(row["url_arquivo"])
        conn.execute("DELETE FROM arquivos_medicos WHERE id = ?", (aid,))

    if caminho_apagar and caminho_apagar.exists():
        try:
            caminho_apagar.unlink()
        except OSError:
            pass


# ------------------------- Consultas Online -------------------------


def listar_consultas(
    paciente_id: int | None = None,
    medico_id: int | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    conds = []
    params: list[Any] = []
    if paciente_id is not None:
        conds.append("c.paciente_id = ?")
        params.append(paciente_id)
    if medico_id is not None:
        conds.append("c.medico_id = ?")
        params.append(medico_id)
    if status:
        conds.append("c.status = ?")
        params.append(status)

    where = ("WHERE " + " AND ".join(conds)) if conds else ""
    with get_connection() as conn:
        rows = conn.execute(
            f"""
            SELECT c.*, p.nome AS paciente_nome, p.carteirinha_codigo,
                   u.nome AS medico_nome, u.especialidade AS medico_especialidade
            FROM consultas_online c
            JOIN pacientes p ON c.paciente_id = p.id
            JOIN usuarios u ON c.medico_id = u.id
            {where}
            ORDER BY
                CASE c.status
                    WHEN 'SOLICITADA' THEN 0
                    WHEN 'CONFIRMADA' THEN 1
                    WHEN 'RECONFIRMADA' THEN 2
                    ELSE 3
                END,
                c.horario_proposto ASC
            """,
            params,
        ).fetchall()
    return [dict(r) for r in rows]


def listar_acompanhamentos(
    paciente_ids: list[int] | None = None, medico_id: int | None = None
) -> list[dict[str, Any]]:
    conds = ["c.status <> 'CANCELADA'"]
    params: list[Any] = []
    if paciente_ids is not None:
        if not paciente_ids:
            return []
        conds.append("c.paciente_id IN (" + ",".join("?" for _ in paciente_ids) + ")")
        params.extend(paciente_ids)
    if medico_id is not None:
        conds.append(
            "(c.medico_id = ? OR EXISTS (SELECT 1 FROM tokens_consulta tc2 JOIN compartilhamentos_consulta sc ON sc.token_consulta_id = tc2.id WHERE tc2.consulta_id = c.id AND sc.medico_id = ?) OR EXISTS (SELECT 1 FROM tokens_consulta tc3 JOIN sessoes_consulta ss3 ON ss3.token_consulta_id = tc3.id WHERE tc3.consulta_id = c.id AND ss3.medico_id = ?))"
        )
        params.extend([medico_id, medico_id, medico_id])
    with get_connection() as conn:
        rows = conn.execute(
            f"""SELECT c.*, p.nome AS paciente_nome, p.carteirinha_codigo,
                       u.nome AS medico_nome, u.especialidade AS medico_especialidade,
                       CASE WHEN COALESCE(ss.sessao_ativa, 0) = 1 THEN 'EM_ACOMPANHAMENTO'
                            ELSE COALESCE(tc.status, a.status_acompanhamento) END AS status_acompanhamento,
                       a.prescricao_enviada, a.encaminhamento,
                       a.retorno_em, a.retorno_orientacao, a.encerrado_em,
                       a.registrado_em AS atendimento_registrado_em,
                       tc.status AS token_caso_status, COALESCE(ss.tempo_total_segundos, 0) AS tempo_total_segundos,
                       COALESCE(ss.sessao_ativa, 0) AS sessao_ativa
                FROM consultas_online c
                JOIN pacientes p ON p.id = c.paciente_id
                JOIN usuarios u ON u.id = c.medico_id
                LEFT JOIN atendimentos_medicos a ON a.consulta_id = c.id
                LEFT JOIN tokens_consulta tc ON tc.consulta_id = c.id
                LEFT JOIN (
                    SELECT token_consulta_id, SUM(duracao_segundos) AS tempo_total_segundos,
                           MAX(CASE WHEN status = 'ATIVA' THEN 1 ELSE 0 END) AS sessao_ativa
                    FROM sessoes_consulta GROUP BY token_consulta_id
                ) ss ON ss.token_consulta_id = tc.id
                WHERE {' AND '.join(conds)}
                ORDER BY COALESCE(a.retorno_em, c.horario_proposto) DESC""",
            params,
        ).fetchall()
    return [dict(r) for r in rows]


def criar_consulta(
    paciente_id: int,
    medico_id: int,
    horario_proposto: str,
    motivo: str = "",
    status: str = "SOLICITADA",
    link_meet: str | None = None,
) -> int:
    if status not in STATUSS_CONSULTA:
        raise ValueError("Status de consulta inválido.")
    link_limpo = None
    if link_meet:
        ok, link_limpo, msg = validar_link_meet(link_meet)
        if not ok:
            raise ValueError(msg)

    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO consultas_online
                (paciente_id, medico_id, horario_proposto, status, link_meet, motivo, criado_em)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                paciente_id,
                medico_id,
                horario_proposto,
                status,
                link_limpo,
                (motivo or "").strip() or None,
                agora_iso(),
            ),
        )
        return int(cur.lastrowid)


def confirmar_consulta(
    cid: int,
    link_meet: str,
    status: str = "CONFIRMADA",
    observacoes: str | None = None,
) -> None:
    if status not in ("CONFIRMADA", "RECONFIRMADA"):
        raise ValueError("Status deve ser CONFIRMADA ou RECONFIRMADA.")
    ok, link_limpo, msg = validar_link_meet(link_meet)
    if not ok:
        raise ValueError(msg)
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE consultas_online
            SET status = ?, link_meet = ?, observacoes = ?
            WHERE id = ?
            """,
            (status, link_limpo, (observacoes or "").strip() or None, cid),
        )


def reconfirmar_consulta(cid: int, paciente_id: int) -> None:
    with get_connection() as conn:
        cur = conn.execute(
            """UPDATE consultas_online SET status = 'RECONFIRMADA'
               WHERE id = ? AND paciente_id = ? AND status = 'CONFIRMADA'""",
            (cid, paciente_id),
        )
        if cur.rowcount != 1:
            raise ValueError("A consulta não está aguardando reconfirmação.")


def obter_atendimento(
    consulta_id: int,
    medico_id: int | None = None,
    paciente_id: int | None = None,
) -> dict[str, Any] | None:
    with get_connection() as conn:
        filtros = ["consulta_id = ?"]
        params: list[Any] = [consulta_id]
        if medico_id is not None:
            filtros.append("medico_id = ?")
            params.append(medico_id)
        if paciente_id is not None:
            filtros.append("paciente_id = ?")
            params.append(paciente_id)
        row = conn.execute(
            f"SELECT * FROM atendimentos_medicos WHERE {' AND '.join(filtros)}",
            params,
        ).fetchone()
    return dict(row) if row else None


def salvar_atendimento(
    consulta_id: int,
    medico_id: int,
    queixa_principal: str,
    historia_clinica: str,
    avaliacao: str,
    plano_conduta: str,
    prescricao_orientacoes: str,
    observacoes: str,
    status_acompanhamento: str = "EM_ACOMPANHAMENTO",
    prescricao_enviada: bool = False,
    encaminhamento: str = "",
    retorno_em: str | None = None,
    retorno_orientacao: str = "",
) -> None:
    if status_acompanhamento not in STATUSS_ACOMPANHAMENTO:
        raise ValueError("Status de acompanhamento inv\u00e1lido.")
    if status_acompanhamento == "RETORNO_AGENDADO" and not retorno_em:
        raise ValueError("Informe a data do retorno agendado.")
    with get_connection() as conn:
        consulta = conn.execute(
            "SELECT paciente_id, status FROM consultas_online WHERE id = ? AND medico_id = ?",
            (consulta_id, medico_id),
        ).fetchone()
        if not consulta:
            raise ValueError("Consulta não encontrada para este médico.")
        if consulta["status"] not in ("CONFIRMADA", "RECONFIRMADA"):
            raise ValueError("O atendimento só pode ser registrado para uma consulta confirmada.")
        valores = (
            (queixa_principal or "").strip() or None,
            (historia_clinica or "").strip() or None,
            (avaliacao or "").strip() or None,
            (plano_conduta or "").strip() or None,
            (prescricao_orientacoes or "").strip() or None,
            (observacoes or "").strip() or None,
        )
        existente = conn.execute(
            "SELECT registrado_em, status_acompanhamento FROM atendimentos_medicos WHERE consulta_id = ? AND medico_id = ?",
            (consulta_id, medico_id),
        ).fetchone()
        registrado_em = existente["registrado_em"] if existente else agora_iso()
        encerrado_em = agora_iso() if status_acompanhamento == "ENCERRADO" else None
        conn.execute(
            """INSERT INTO atendimentos_medicos
               (consulta_id, paciente_id, medico_id, queixa_principal, historia_clinica,
                avaliacao, plano_conduta, prescricao_orientacoes, observacoes, registrado_em,
                status_acompanhamento, prescricao_enviada, encaminhamento, retorno_em,
                retorno_orientacao, encerrado_em)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(consulta_id) DO UPDATE SET
                queixa_principal = excluded.queixa_principal,
                historia_clinica = excluded.historia_clinica,
                avaliacao = excluded.avaliacao,
                plano_conduta = excluded.plano_conduta,
                prescricao_orientacoes = excluded.prescricao_orientacoes,
                observacoes = excluded.observacoes,
                status_acompanhamento = excluded.status_acompanhamento,
                prescricao_enviada = excluded.prescricao_enviada,
                encaminhamento = excluded.encaminhamento,
                retorno_em = excluded.retorno_em,
                retorno_orientacao = excluded.retorno_orientacao,
                encerrado_em = excluded.encerrado_em
               WHERE atendimentos_medicos.medico_id = excluded.medico_id""",
            (consulta_id, consulta["paciente_id"], medico_id, *valores, registrado_em,
             status_acompanhamento, int(prescricao_enviada),
             (encaminhamento or "").strip() or None, retorno_em,
             (retorno_orientacao or "").strip() or None, encerrado_em),
        )
        if status_acompanhamento == "ENCERRADO" and (not existente or existente["status_acompanhamento"] != "ENCERRADO"):
            conn.execute(
                """INSERT INTO notificacoes_paciente
                   (paciente_id, consulta_id, titulo, mensagem, criado_em)
                   VALUES (?, ?, ?, ?, ?)""",
                (consulta["paciente_id"], consulta_id, "Atendimento encerrado",
                 "O médico encerrou o atendimento. Conte como foi sua experiência respondendo à avaliação rápida na aba Acompanhamento.", agora_iso()),
            )


def listar_notificacoes_paciente(paciente_ids: list[int]) -> list[dict[str, Any]]:
    if not paciente_ids:
        return []
    placeholders = ",".join("?" for _ in paciente_ids)
    with get_connection() as conn:
        rows = conn.execute(
            f"""SELECT n.*, p.nome AS paciente_nome, u.nome AS medico_nome
                FROM notificacoes_paciente n
                JOIN pacientes p ON p.id = n.paciente_id
                JOIN consultas_online c ON c.id = n.consulta_id
                JOIN usuarios u ON u.id = c.medico_id
                WHERE n.paciente_id IN ({placeholders})
                ORDER BY n.criado_em DESC""",
            paciente_ids,
        ).fetchall()
    return [dict(r) for r in rows]


def obter_avaliacao_atendimento(consulta_id: int, paciente_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM avaliacoes_atendimento WHERE consulta_id = ? AND paciente_id = ?",
            (consulta_id, paciente_id),
        ).fetchone()
    return dict(row) if row else None


def salvar_avaliacao_atendimento(
    consulta_id: int, paciente_id: int, nota: int, comunicacao: int,
    recomendaria: bool, comentario: str = "",
) -> None:
    if nota not in range(1, 6) or comunicacao not in range(1, 6):
        raise ValueError("As notas da avaliação devem ser de 1 a 5.")
    with get_connection() as conn:
        row = conn.execute(
            """SELECT c.id FROM consultas_online c
               WHERE c.id = ? AND c.paciente_id = ? AND (
                   EXISTS (SELECT 1 FROM atendimentos_medicos a WHERE a.consulta_id = c.id AND a.status_acompanhamento = 'ENCERRADO')
                   OR EXISTS (SELECT 1 FROM tokens_consulta tc WHERE tc.consulta_id = c.id AND tc.status = 'ENCERRADO')
               )""",
            (consulta_id, paciente_id),
        ).fetchone()
        if not row:
            raise ValueError("A avaliação só fica disponível após o encerramento do atendimento.")
        conn.execute(
            """INSERT INTO avaliacoes_atendimento
               (consulta_id, paciente_id, nota, comunicacao, recomendaria, comentario, respondido_em)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(consulta_id) DO UPDATE SET
                 nota = excluded.nota, comunicacao = excluded.comunicacao,
                 recomendaria = excluded.recomendaria, comentario = excluded.comentario,
                 respondido_em = excluded.respondido_em
               WHERE avaliacoes_atendimento.paciente_id = excluded.paciente_id""",
            (consulta_id, paciente_id, nota, comunicacao, int(recomendaria),
             (comentario or "").strip() or None, agora_iso()),
        )


def cancelar_consulta(cid: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE consultas_online SET status = 'CANCELADA' WHERE id = ?", (cid,)
        )


def excluir_consulta(cid: int) -> None:
    with get_connection() as conn:
        conn.execute("UPDATE arquivos_medicos SET consulta_id = NULL WHERE consulta_id = ?", (cid,))
        conn.execute("DELETE FROM atendimentos_medicos WHERE consulta_id = ?", (cid,))
        conn.execute("DELETE FROM consultas_online WHERE id = ?", (cid,))


# ------------------------- Alarmes de Medicação -------------------------


def listar_alarmes_medicacao(
    paciente_id: int, apenas_ativos: bool = False
) -> list[dict[str, Any]]:
    extra = "AND ativo = 1" if apenas_ativos else ""
    with get_connection() as conn:
        rows = conn.execute(
            f"""
            SELECT * FROM medicacao_alarmes
            WHERE paciente_id = ? {extra}
            ORDER BY ativo DESC, criado_em DESC
            """,
            (paciente_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def criar_alarme_medicacao(
    paciente_id: int,
    remedio: str,
    horarios: str,
    dosagem: str = "",
    observacoes: str = "",
) -> int:
    remedio_clean = (remedio or "").strip()
    horarios_clean = (horarios or "").strip()
    if not remedio_clean or not horarios_clean:
        raise ValueError("Informe o nome do medicamento e os horários.")
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO medicacao_alarmes
                (paciente_id, remedio, dosagem, horarios, observacoes, ativo, criado_em)
            VALUES (?, ?, ?, ?, ?, 1, ?)
            """,
            (
                paciente_id,
                remedio_clean,
                (dosagem or "").strip() or None,
                horarios_clean,
                (observacoes or "").strip() or None,
                agora_iso(),
            ),
        )
        return int(cur.lastrowid)


def toggle_alarme_medicacao(alarme_id: int, ativo: bool) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE medicacao_alarmes SET ativo = ? WHERE id = ?",
            (1 if ativo else 0, alarme_id),
        )


def excluir_alarme_medicacao(alarme_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM medicacao_alarmes WHERE id = ?", (alarme_id,))


# ------------------------- Estatísticas do Dashboard -------------------------


def obter_metricas_admin() -> dict[str, int]:
    with get_connection() as conn:
        pacientes_ativos = conn.execute(
            "SELECT COUNT(*) FROM pacientes WHERE status_assinatura = 'ATIVO' AND titular_id IS NULL"
        ).fetchone()[0]
        total_pacientes = conn.execute("SELECT COUNT(*) FROM pacientes").fetchone()[0]
        dependentes = conn.execute(
            "SELECT COUNT(*) FROM pacientes WHERE titular_id IS NOT NULL"
        ).fetchone()[0]
        solicitacoes_pendentes = conn.execute(
            "SELECT COUNT(*) FROM solicitacoes_dependente WHERE status = 'PENDENTE'"
        ).fetchone()[0]
        consultas_ativas = conn.execute(
            "SELECT COUNT(*) FROM consultas_online WHERE status != 'CANCELADA'"
        ).fetchone()[0]
        arquivos_total = conn.execute("SELECT COUNT(*) FROM arquivos_medicos").fetchone()[0]
        bloqueados = conn.execute(
            "SELECT COUNT(*) FROM pacientes WHERE status_assinatura = 'BLOQUEADO'"
        ).fetchone()[0]
    return {
        "pacientes_ativos": int(pacientes_ativos),
        "total_pacientes": int(total_pacientes),
        "dependentes": int(dependentes),
        "solicitacoes_pendentes": int(solicitacoes_pendentes),
        "consultas_ativas": int(consultas_ativas),
        "arquivos_total": int(arquivos_total),
        "bloqueados": int(bloqueados),
    }
