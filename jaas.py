"""Integração de salas JaaS com tokens JWT de curta duração."""
from __future__ import annotations

import secrets
import time
from urllib.parse import quote, urlsplit

import jwt
import streamlit as st


def _config() -> dict[str, str]:
    try:
        cfg = st.secrets["jaas"]
        app_id = str(cfg["app_id"]).strip()
        key_id = str(cfg["key_id"]).strip()
        private_key = str(cfg["private_key"]).replace("\\n", "\n").strip()
    except Exception as exc:
        raise RuntimeError(
            "Integração de vídeo ainda não configurada. Adicione app_id, key_id e private_key "
            "em Settings → Secrets no Streamlit Community Cloud."
        ) from exc

    if not app_id or not key_id or "PRIVATE KEY" not in private_key:
        raise RuntimeError(
            "Configuração JaaS incompleta. Confira app_id, key_id e private_key nos Secrets do Streamlit."
        )
    return {"app_id": app_id, "key_id": key_id, "private_key": private_key}


def jaas_configurado() -> bool:
    try:
        _config()
        return True
    except RuntimeError:
        return False


def gerar_link_sala() -> str:
    """Cria uma sala com nome imprevisível; não inclui credenciais no link persistido."""
    cfg = _config()
    sala = f"consulta-{secrets.token_hex(16)}"
    return f"https://8x8.vc/{cfg['app_id']}/{sala}"


def is_jaas_sala(link_sala: str | None) -> bool:
    """Retorna true apenas para endereço de sala JaaS, sem aceitar links externos legados."""
    if not link_sala:
        return False
    parsed = urlsplit(link_sala)
    partes = [parte for parte in parsed.path.split("/") if parte]
    return parsed.scheme == "https" and parsed.netloc.lower() == "8x8.vc" and len(partes) == 2


def gerar_link_entrada(
    link_sala: str,
    *,
    usuario_id: int | str,
    nome: str,
    email: str | None = None,
    moderador: bool = False,
) -> str:
    """Assina um JWT restrito à sala e ao participante, válido por uma hora."""
    cfg = _config()
    parsed = urlsplit(link_sala)
    partes = [parte for parte in parsed.path.split("/") if parte]
    if parsed.scheme != "https" or parsed.netloc.lower() != "8x8.vc" or len(partes) != 2:
        raise ValueError("O endereço da sala JaaS não é válido.")
    if partes[0] != cfg["app_id"]:
        raise ValueError("A sala foi criada em outro AppID JaaS.")

    room = partes[1]
    agora = int(time.time())
    context_user: dict[str, object] = {
        "id": str(usuario_id),
        "name": nome[:120],
        "moderator": "true" if moderador else "false",
    }
    if email:
        context_user["email"] = email

    payload = {
        "aud": "jitsi",
        "iss": "chat",
        "sub": cfg["app_id"],
        "room": room,
        "nbf": agora - 10,
        "exp": agora + 3600,
        "context": {
            "user": context_user,
            "features": {
                "livestreaming": False,
                "outbound-call": False,
                "transcription": False,
                "recording": False,
            },
        },
    }
    token = jwt.encode(
        payload,
        cfg["private_key"],
        algorithm="RS256",
        headers={"kid": cfg["key_id"], "typ": "JWT"},
    )
    return f"https://8x8.vc/{cfg['app_id']}/{room}?jwt={quote(token)}"


def link_entrada_consulta(
    link_sala: str | None,
    *,
    usuario_id: int | str,
    nome: str,
    email: str | None = None,
    moderador: bool = False,
) -> str | None:
    """Gera URL autenticada para JaaS; links antigos de outros provedores seguem funcionando."""
    if not link_sala:
        return None
    if urlsplit(link_sala).netloc.lower() != "8x8.vc":
        return link_sala
    return gerar_link_entrada(
        link_sala,
        usuario_id=usuario_id,
        nome=nome,
        email=email,
        moderador=moderador,
    )
