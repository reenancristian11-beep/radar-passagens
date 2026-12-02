"""Log da execução. Os logs do GitHub Actions de um repositório público são
públicos; por isso, com login configurado, rotas, preços e viagens não são
escritos no log (só contagens)."""

DISCRETO = False


def detalhe(*args, **kwargs) -> None:
    if not DISCRETO:
        print(*args, **kwargs)
