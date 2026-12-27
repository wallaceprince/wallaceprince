"""Gera os cartoes de estatisticas e linguagens do perfil (SVG claro e escuro)."""
import json, os, sys, urllib.request
from html import escape
from pathlib import Path

QUERY = """query($login:String!){user(login:$login){
  contributionsCollection{totalCommitContributions contributionCalendar{totalContributions}}
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
    totalCount nodes{stargazerCount
      languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}}}"""

TEMAS = {
    "-dark": dict(fundo="#0d1117", borda="#30363d", titulo="#ffd43b", texto="#e6edf3", fraco="#9198a1"),
    "": dict(fundo="#ffffff", borda="#d1d9e0", titulo="#24598a", texto="#1f2328", fraco="#59636e"),
}


def buscar(login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        dados = json.load(r)
    if dados.get("errors"):
        sys.exit(f"Erro da API do GitHub: {dados['errors']}")
    return dados["data"]["user"]


def cartao(titulo, corpo, t):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="340" height="190" viewBox="0 0 340 190" '
            f'role="img" aria-label="{escape(titulo)}" font-family="Segoe UI,Ubuntu,Helvetica,Arial,sans-serif">'
            f'<rect x=".5" y=".5" width="339" height="189" rx="8" fill="{t["fundo"]}" stroke="{t["borda"]}"/>'
            f'<text x="20" y="34" font-size="17" font-weight="600" fill="{t["titulo"]}">{escape(titulo)}</text>'
            f'{corpo}</svg>')


def estatisticas(u, t):
    c, r = u["contributionsCollection"], u["repositories"]
    linhas = [("Contribuições no último ano", c["contributionCalendar"]["totalContributions"]),
              ("Commits no último ano", c["totalCommitContributions"]),
              ("Repositórios públicos", r["totalCount"]),
              ("Estrelas recebidas", sum(n["stargazerCount"] for n in r["nodes"]))]
    corpo = ""
    for i, (nome, valor) in enumerate(linhas):
        y = 70 + i * 31
        corpo += (f'<text x="20" y="{y}" font-size="15" fill="{t["texto"]}">{nome}</text>'
                  f'<text x="320" y="{y}" font-size="16" font-weight="700" text-anchor="end" fill="{t["texto"]}">{valor}</text>')
    return cartao("Meu GitHub em números", corpo, t)


def linguagens(u, t):
    total, cores = {}, {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            nome = e["node"]["name"]
            total[nome] = total.get(nome, 0) + e["size"]
            cores[nome] = e["node"]["color"] or "#8b949e"
    soma = sum(total.values()) or 1
    top = sorted(total.items(), key=lambda x: -x[1])[:6]
    corpo = '<clipPath id="b"><rect x="20" y="54" width="300" height="10" rx="5"/></clipPath><g clip-path="url(#b)">'
    corpo += f'<rect x="20" y="54" width="300" height="10" fill="{t["borda"]}"/>'
    x = 20.0
    for nome, v in top:
        w = 300 * v / soma
        corpo += f'<rect x="{x:.2f}" y="54" width="{w:.2f}" height="10" fill="{cores[nome]}"/>'
        x += w
    corpo += "</g>"
    for i, (nome, v) in enumerate(top):
        cx, y = 20 + (i % 2) * 155, 97 + (i // 2) * 31
        pct = f"{100 * v / soma:.1f}".replace(".", ",")
        corpo += (f'<circle cx="{cx + 5}" cy="{y - 5}" r="5" fill="{cores[nome]}"/>'
                  f'<text x="{cx + 17}" y="{y}" font-size="14" fill="{t["texto"]}">{escape(nome)} '
                  f'<tspan fill="{t["fraco"]}">{pct}%</tspan></text>')
    return cartao("Linguagens mais usadas", corpo, t)


if __name__ == "__main__":
    usuario = buscar(sys.argv[1])
    saida = Path("dist")
    saida.mkdir(exist_ok=True)
    for sufixo, tema in TEMAS.items():
        (saida / f"estatisticas{sufixo}.svg").write_text(estatisticas(usuario, tema), encoding="utf-8")
        (saida / f"linguagens{sufixo}.svg").write_text(linguagens(usuario, tema), encoding="utf-8")
