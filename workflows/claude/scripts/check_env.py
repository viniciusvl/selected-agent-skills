"""Verifica os pré-requisitos do workflow-claude antes de começar.

Uso:  python <skill>/scripts/check_env.py [--model deepseek/deepseek-flash]

Saída curta (uma linha por item) e código de saída:
  0 = tudo pronto; 1 = falta algo obrigatório (veja as linhas [X] e a dica de instalação).
Só lê o ambiente: não instala nada, não mostra chaves nem tokens.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys


def run(cmd: list[str], timeout: int = 30) -> tuple[int, str]:
    exe = shutil.which(cmd[0])
    if not exe:
        return 127, ""
    try:
        r = subprocess.run(
            [exe, *cmd[1:]],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, str(exc)
    return r.returncode, (r.stdout + r.stderr).strip()


def main() -> int:
    ap = argparse.ArgumentParser(description="Pré-requisitos do workflow-claude")
    ap.add_argument("--model", default="deepseek/deepseek-flash", help="modelo do executor")
    model = ap.parse_args().model
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    falhas = 0

    def item(ok: bool, nome: str, detalhe: str = "", dica: str = "", obrigatorio: bool = True):
        nonlocal falhas
        marca = "[ok]" if ok else ("[X] " if obrigatorio else "[!] ")
        print(f"{marca} {nome}" + (f": {detalhe}" if detalhe else ""))
        if not ok and dica:
            print(f"     -> {dica}")
        if not ok and obrigatorio:
            falhas += 1

    # opencode (executor) — o principal
    rc, out = run(["opencode", "--version"])
    tem_opencode = rc == 0
    item(
        tem_opencode,
        "opencode",
        out.splitlines()[-1] if tem_opencode and out else "não encontrado no PATH",
        "instale: npm i -g opencode-ai  (ou: curl -fsSL https://opencode.ai/install | bash)",
    )
    if tem_opencode:
        rc, out = run(["opencode", "models"], timeout=180)  # 1ª vez baixa o catálogo
        if rc != 0:
            item(
                False,
                f"modelo {model}",
                "não consegui rodar `opencode models`",
                "rode `opencode models` à mão e veja o erro",
                obrigatorio=False,
            )
        else:
            item(
                any(m.strip() == model for m in out.splitlines()),
                f"modelo {model}",
                "disponível" if model in out else "não listado em `opencode models`",
                "configure o provedor: opencode auth login (DeepSeek) e confira `opencode models`",
            )

    # GitHub CLI (issues, PRs, revisão)
    rc, out = run(["gh", "--version"])
    item(
        rc == 0,
        "gh",
        out.splitlines()[0] if rc == 0 else "não encontrado",
        "instale: https://cli.github.com",
    )
    if rc == 0:
        rc, _ = run(["gh", "auth", "status"])
        item(rc == 0, "gh autenticado", "ok" if rc == 0 else "sem login", "rode: gh auth login")

    # git e Python
    rc, out = run(["git", "--version"])
    item(rc == 0, "git", out if rc == 0 else "não encontrado", "instale o git")
    rc, out = run(["git", "rev-parse", "--is-inside-work-tree"])
    detalhe = "ok" if rc == 0 else "pasta atual não é um repo"
    item(rc == 0, "repositório git", detalhe, "rode na raiz do projeto")
    item(sys.version_info >= (3, 10), "python", sys.version.split()[0], "use Python 3.10+")

    print("PRONTO" if falhas == 0 else f"FALTANDO {falhas} item(ns) obrigatório(s)")
    return 0 if falhas == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
