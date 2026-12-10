"""Atualiza a imagem do perfil com dados públicos da API do GitHub."""

import json
import os
import sys
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen


def get(path, token):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "github-profile-metrics"}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = Request("https://api.github.com" + path, headers=headers)
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def main():
    owner = quote(sys.argv[1], safe="")
    token = os.environ.get("GITHUB_TOKEN")
    profile = get(f"/users/{owner}", token)
    repos = get(f"/users/{owner}/repos?type=owner&per_page=100", token)
    languages = Counter(repo["language"] for repo in repos
                        if repo.get("language") and not repo["fork"] and not repo["archived"])
    stars = sum(repo["stargazers_count"] for repo in repos if not repo["fork"])
    activity = get(f"/users/{owner}/events/public?per_page=30", token)
    labels = (("Repositórios públicos", profile["public_repos"]),
              ("Seguidores", profile["followers"]),
              ("Estrelas em projetos próprios", stars),
              ("Eventos públicos recentes", len(activity)))
    rows = [
        f'<text x="24" y="{70 + i * 24}">{label}</text>'
        f'<text x="520" y="{70 + i * 24}" text-anchor="end">{value}</text>'
        for i, (label, value) in enumerate(labels)
    ]
    rows.append('<text x="24" y="188" class="heading">Linguagens principais por repositório</text>')
    top = languages.most_common(8)
    if not top:
        rows.append('<text x="24" y="215">Sem linguagens públicas para exibir</text>')
    for i, (language, count) in enumerate(top):
        y = 215 + i * 23
        width = round(260 * count / top[0][1])
        rows.append(f'<text x="24" y="{y}">{escape(language)}</text>'
                    f'<rect x="196" y="{y - 11}" width="{width}" height="12" rx="3" fill="#58a6ff"/>'
                    f'<text x="520" y="{y}" text-anchor="end">{count}</text>')
    height = 223 + 23 * max(1, len(top))
    handle = escape(profile["login"])
    image = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="544" height="{height}" '
        f'viewBox="0 0 544 {height}" role="img">'
        f'<title>Métricas públicas de {handle} no GitHub</title>'
        '<style>text{font:14px system-ui,sans-serif;fill:#e6edf3}'
        '.heading{font-size:17px;font-weight:600}</style>'
        f'<rect x="0.5" y="0.5" width="543" height="{height-1}" rx="9" '
        'fill="#0d1117" stroke="#30363d"/>'
        f'<text x="24" y="36" class="heading">@{handle} no GitHub</text>'
        + "".join(rows) + "</svg>\n"
    )
    Path("metrics.svg").write_text(image, encoding="utf-8")


if __name__ == "__main__":
    main()
