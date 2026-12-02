"""Leitura do config.yaml e montagem da lista de rotas a pesquisar."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_CONFIG = RAIZ / "config.yaml"


@dataclass(frozen=True)
class Rota:
    """Uma combinação origem → destino → classe que o radar acompanha."""

    origem: str
    destino: str
    cidade: str
    regiao: str
    regiao_nome: str
    classe: str          # chave interna: economica, premium, executiva, primeira
    classe_nome: str     # nome exibido: "Executiva"
    classe_google: str   # nome no Google Flights: BUSINESS
    duracao_dias: int
    limite: float | None  # preço de referência fixo (R$ ida e volta)
    prioridade: str = ""  # vazio = destino comum; senão, o motivo da prioridade

    @property
    def chave(self) -> str:
        return f"{self.origem}-{self.destino}-{self.classe}"


ARQUIVO_PRIVADO = RAIZ / "privado.yaml"  # local, fora do git


def carregar_config(caminho: Path = ARQUIVO_CONFIG) -> dict:
    """Lê o config.yaml público e, por cima, a parte privada (prioridades,
    viagens compradas...), que vem do secret CONFIG_PRIVADO do GitHub ou,
    rodando no computador, do arquivo privado.yaml."""
    import os

    with open(caminho, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    privado = os.environ.get("CONFIG_PRIVADO")
    if not privado and ARQUIVO_PRIVADO.exists():
        privado = ARQUIVO_PRIVADO.read_text(encoding="utf-8")
    if privado:
        extra = yaml.safe_load(privado) or {}
        if not isinstance(extra, dict):
            raise SystemExit("CONFIG_PRIVADO precisa ser um YAML com chaves (ex.: prioridades:, viagens_compradas:)")
        for chave, valor in extra.items():
            if isinstance(valor, dict) and isinstance(cfg.get(chave), dict):
                cfg[chave] = {**cfg[chave], **valor}
            else:
                cfg[chave] = valor
    return cfg


def montar_rotas(cfg: dict) -> list[Rota]:
    """Gera todas as combinações origem × destino × classe definidas no config."""
    from .prioridades import resolver

    classes = cfg["classes"]
    motivos, extras = resolver(cfg)
    todos = {regiao: dict(destinos) for regiao, destinos in cfg["destinos"].items()}
    for cod, info in extras.items():
        todos[info["regiao"]][cod] = info["cidade"]

    rotas: list[Rota] = []
    for origem in cfg["origens"]:
        for regiao, destinos in todos.items():
            reg = cfg["regioes"][regiao]
            for destino, cidade in destinos.items():
                if destino == origem:
                    continue
                for classe, limite in reg["classes"].items():
                    rotas.append(
                        Rota(
                            origem=origem,
                            destino=destino,
                            cidade=cidade,
                            regiao=regiao,
                            regiao_nome=reg["nome"],
                            classe=classe,
                            classe_nome=classes[classe]["nome"],
                            classe_google=classes[classe]["google"],
                            duracao_dias=int(reg.get("duracao_dias", 7)),
                            limite=float(limite) if limite else None,
                            prioridade=motivos.get(destino, ""),
                        )
                    )
    return rotas
