"""Criptografia dos dados (AES-256-GCM com chave derivada de usuário + senha).

O mesmo formato é lido pelo navegador (WebCrypto) na tela de login do site:
sem o usuário e a senha certos, os arquivos publicados são ilegíveis.

Formato de um arquivo cifrado (JSON):
  {"v": 1, "iter": 600000, "sal": base64, "iv": base64, "dados": base64}
"""

from __future__ import annotations

import base64
import json
import os
from functools import lru_cache

ITERACOES = 600_000  # PBKDF2-SHA256, recomendação atual da OWASP


def _b64(dados: bytes) -> str:
    return base64.b64encode(dados).decode()


@lru_cache(maxsize=4)
def derivar_chave(usuario: str, senha: str, sal: bytes, iteracoes: int = ITERACOES) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sal, iterations=iteracoes)
    return kdf.derive(f"{usuario}\n{senha}".encode())


class Cofre:
    """Cifra e decifra com a chave do usuário. O sal é fixo por instalação
    (guardado em data/sal.json) para o navegador poder lembrar o login."""

    def __init__(self, usuario: str, senha: str, sal: bytes):
        self.sal = sal
        self.chave = derivar_chave(usuario, senha, sal)

    def cifrar(self, dados: bytes) -> dict:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        iv = os.urandom(12)
        return {"v": 1, "iter": ITERACOES, "sal": _b64(self.sal), "iv": _b64(iv),
                "dados": _b64(AESGCM(self.chave).encrypt(iv, dados, None))}

    def decifrar(self, pacote: dict) -> bytes:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        if base64.b64decode(pacote["sal"]) != self.sal:
            raise ValueError("arquivo cifrado com outro sal")
        return AESGCM(self.chave).decrypt(base64.b64decode(pacote["iv"]),
                                          base64.b64decode(pacote["dados"]), None)

    def cifrar_json(self, obj) -> str:
        return json.dumps(self.cifrar(json.dumps(obj, ensure_ascii=False).encode()))

    def decifrar_json(self, texto: str):
        return json.loads(self.decifrar(json.loads(texto)).decode())
