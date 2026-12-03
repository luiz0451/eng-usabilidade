# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["mlx-whisper", "av"]
# ///
"""Transcreve os áudios das sessões com mlx-whisper, faz a curadoria e gera um arquivo anônimo por participante.

A curadoria é determinística (regras, sem modelo de linguagem), para cumprir o checkpoint
"nenhum dado gerado ou completado por IA": descarta trechos com baixa confiança, remove hesitações
e repetições, corrige termos do domínio que o Whisper erra e junta os segmentos em parágrafos.

Entradas, em entrega3/: os áudios <Nome>[ eng usabilidade][ N].m4a (N = parte) e participantes.json:
    {"participantes": {"Nome": {"codigo": "P1", "respostas": [10 notas do SUS], "comentarios": {"4": "texto"}}},
     "outros_nomes": {"Nome falado na gravação": "substituto"}}
Todo nome dos dois blocos é trocado pelo código ou substituto na saída.
Saídas: entrega3/transcricoes/P<n>.md, anônimos, e entrega3/whisper_bruto/<áudio>.json, cache do Whisper com nomes.

Uso: uv run entrega3/transcrever.py
"""

import json
import re
import sys
import unicodedata
from itertools import groupby
from pathlib import Path

import av
import mlx_whisper
import numpy as np

MODELO = "mlx-community/whisper-large-v3-turbo"
TAXA = 16_000
PASTA = Path(__file__).parent
SAIDA = PASTA / "transcricoes"
BRUTO = PASTA / "whisper_bruto"

# Limiares de descarte, os mesmos que o Whisper usa para decidir se refaz um trecho
LOGPROB_MINIMA = -0.9
COMPRESSAO_MAXIMA = 2.4
SEM_FALA_MAXIMA = 0.6
# Pausa que fecha um parágrafo e tamanho máximo dele
PAUSA_PARAGRAFO = 1.5
PARAGRAFO_MAXIMO = 600
# Palavras que indicam frase cortada no meio pelo Whisper: o segmento seguinte a continua
CONECTIVOS = {
    "a", "o", "as", "os", "um", "uma", "de", "da", "do", "das", "dos", "em", "no", "na", "nos", "nas",
    "nessa", "nesse", "esse", "essa", "para", "pra", "com", "por", "que", "e", "ou", "se", "mas",
    "porque", "quando", "onde", "como", "você", "eu", "ele", "ela", "sem", "até", "ao", "à",
}

# Termos do domínio que o Whisper transcreve errado nas gravações
GLOSSARIO = [
    (r"\b(?:I?TBI|ITPI|ICBI|ITB|TDI)\b", "ITBI"),
    (r"\b(?:GOV|Gov|cov|golpe)[\s.\-]*(?:br|BR|pr)\b", "gov.br"),
    (r"\b(?:GOV|Gov)\b", "gov.br"),
    (r"\bUND[FE]\b", "UnDF"),
    (r"\b(?:DETRAN|TETRAN|Tetran)\b", "Detran"),
    (r"\b(?:GDR|GTF)\b", "GDF"),
    (r"\bTACAESB\b", "Caesb"),
    (r"\bemitir kia\b", "emitir guia"),
    (r"\bemitir a tia\b", "emitir a guia"),
    (r"\bdesmitir o guia\b", "de emitir guia"),
    (r"\bemissão da filha\b", "emissão da guia"),
    (r"\bauto-fidelidade\b", "alta fidelidade"),
    (r"\bNeta Legal\b", "Nota Legal"),
    (r"\bnovas fiscais\b", "notas fiscais"),
    (r"\bexcitou\b", "hesitou"),
    (r"\babrir o cu\b", "abrir o Google"),
    (r"System of the Bank Escape", "System Usability Scale"),
]
HESITACAO = re.compile(r"\b(?:h[uú]m+|hm+|ahn+|ãh+|hã+|éé+|uhum)\b[,.!?]?\s*", re.IGNORECASE)
PALAVRA_REPETIDA = re.compile(r"\b(\w+)(?:,?\s+\1\b)+", re.IGNORECASE)
TRECHO_REPETIDO = re.compile(r"\b(\w[\w ]{4,40}?),(?:\s*\1\b,?)+", re.IGNORECASE)
NOMES_PROPRIOS = {"Detran", "Figma", "Receita", "Federal", "Distrito", "Caesb", "Nota", "Maria"}

# Marcos do roteiro que dividem a sessão
CENARIO = re.compile(r"acabou de comprar um imóvel", re.IGNORECASE)
CONCLUSAO = re.compile(r"pedido registrado|tem um protocolo", re.IGNORECASE)
SECOES = ["Apresentação", "Tarefa: cenário e execução", "Entrevista pós-tarefa"]

SUS_AFIRMACOES = [
    "Eu acho que gostaria de usar esse sistema frequentemente.",
    "Eu achei esse sistema desnecessariamente complexo.",
    "Eu achei esse sistema fácil de usar.",
    "Eu achei que precisaria de ajuda de uma pessoa técnica para ser capaz de usar esse sistema.",
    "Eu achei que as várias funções desse sistema foram bem integradas.",
    "Eu acho que o sistema apresenta muita inconsistência.",
    "Eu imagino que a maioria das pessoas pode aprender a usar esse sistema rapidamente.",
    "Eu achei esse sistema muito pesado para usar.",
    "Eu me senti muito seguro usando o sistema.",
    "Eu precisei aprender muitas coisas antes que pudesse utilizar esse sistema.",
]


def carregar_audio(arquivo: Path) -> np.ndarray:
    """Decodifica o áudio em mono, 16 kHz, float32, sem depender do ffmpeg do sistema."""
    reamostrador = av.AudioResampler(format="flt", layout="mono", rate=TAXA)
    with av.open(str(arquivo)) as container:
        quadros = [
            saida.to_ndarray().ravel()
            for quadro in container.decode(audio=0)
            for saida in reamostrador.resample(quadro)
        ]
    return np.concatenate(quadros)


def transcrever(arquivo: Path) -> dict:
    """Transcreve com cache em whisper_bruto, para refazer a curadoria sem retranscrever."""
    cache = BRUTO / f"{arquivo.stem}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    print(f"transcrevendo {arquivo.name}...", file=sys.stderr)
    resultado = mlx_whisper.transcribe(
        carregar_audio(arquivo),
        path_or_hf_repo=MODELO,
        language="pt",
        condition_on_previous_text=False,
        word_timestamps=True,
        hallucination_silence_threshold=2.0,
    )
    BRUTO.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(resultado, ensure_ascii=False, indent=1))
    return resultado


def pessoa_e_parte(arquivo: Path) -> tuple[str, int]:
    """'Nome eng usabilidade' -> ('Nome', 1); 'Nome 2' -> ('Nome', 2). Nome em NFC, pois o macOS usa NFD."""
    stem = unicodedata.normalize("NFC", arquivo.stem)
    nome, parte = re.fullmatch(r"(.+?)(?: eng usabilidade)?(?: (\d+))?", stem).groups()
    return nome, int(parte or 1)


def motivo_descarte(segmento: dict) -> str | None:
    if segmento["avg_logprob"] < LOGPROB_MINIMA:
        return "baixa confiança"
    if segmento["compression_ratio"] > COMPRESSAO_MAXIMA:
        return "repetição em laço"
    if segmento["no_speech_prob"] > SEM_FALA_MAXIMA:
        return "sem fala"
    return None


def limpar(texto: str) -> str:
    texto = HESITACAO.sub("", texto)
    for padrao, correcao in GLOSSARIO:
        texto = re.sub(padrao, correcao, texto)
    texto = TRECHO_REPETIDO.sub(r"\1,", texto)
    texto = PALAVRA_REPETIDA.sub(r"\1", texto)
    texto = re.sub(r"\s+([,.!?])", r"\1", texto)
    return re.sub(r"\s+", " ", texto).strip(" ,")


def fragmento(texto: str) -> bool:
    """Frase interrompida sem conteúdo, como 'E o...'."""
    return texto.endswith("...") and len(texto.split()) <= 2


def maiuscula(texto: str) -> str:
    return texto[:1].upper() + texto[1:]


def repeticao(anterior: str, texto: str) -> bool:
    """Segmento que o Whisper repetiu: idêntico ao anterior, ou fim dele com pelo menos 4 palavras."""
    anterior, texto = (re.sub(r"[^\w ]", "", t.lower()).strip() for t in (anterior, texto))
    return texto == anterior or (len(texto.split()) >= 4 and anterior.endswith(texto))


def encadear(anterior: str, texto: str) -> str:
    """Junta um segmento ao parágrafo: continua a frase cortada pelo Whisper, senão fecha com ponto."""
    if anterior[-1] in ".!?":
        return f"{anterior} {maiuscula(texto)}"
    ultima, primeira = anterior.split()[-1].lower(), texto.split()[0]
    if ultima in CONECTIVOS or primeira.lower() in CONECTIVOS or primeira.islower():
        if primeira.istitle() and primeira.strip(",.?!") not in NOMES_PROPRIOS:
            texto = texto[0].lower() + texto[1:]
        return f"{anterior} {texto}"
    return f"{anterior}. {maiuscula(texto)}"


def minutagem(segundos: float) -> str:
    return f"{int(segundos) // 60:02d}:{int(segundos) % 60:02d}"


def duracao(arquivo: Path) -> str:
    with av.open(str(arquivo)) as container:
        return minutagem(container.duration / av.time_base)


def curar(partes: list[tuple[Path, dict]]) -> tuple[list[dict], list[dict]]:
    """Devolve parágrafos {secao, audio, inicio, texto} e trechos descartados {audio, inicio, texto, motivo}."""
    paragrafos, descartados = [], []
    secao, anterior_texto = 0, ""
    for numero, (audio, transcricao) in enumerate(partes):
        if numero > 0:
            secao = 2  # As partes seguintes continuam a entrevista depois da tarefa
        fim_anterior = 0.0
        for segmento in transcricao["segments"]:
            bruto = segmento["text"].strip()
            if motivo := motivo_descarte(segmento):
                descartados.append({"audio": audio, "inicio": segmento["start"], "texto": bruto, "motivo": motivo})
                continue
            texto = limpar(bruto)
            if not texto or fragmento(texto) or repeticao(anterior_texto, texto):
                descartados.append({"audio": audio, "inicio": segmento["start"], "texto": bruto, "motivo": "repetido ou vazio"})
                continue
            anterior_texto = texto
            if secao == 0 and CENARIO.search(texto):
                secao = 1
            pausa = segmento["start"] - fim_anterior
            atual = paragrafos[-1] if paragrafos else None
            if (
                atual is None
                or atual["secao"] != secao
                or atual["audio"] != audio
                or pausa >= PAUSA_PARAGRAFO
                or len(atual["texto"]) > PARAGRAFO_MAXIMO
            ):
                paragrafos.append({"secao": secao, "audio": audio, "inicio": segmento["start"], "texto": maiuscula(texto)})
            else:
                atual["texto"] = encadear(atual["texto"], texto)
            fim_anterior = segmento["end"]
            if secao == 1 and CONCLUSAO.search(texto):
                secao = 2
    for paragrafo in paragrafos:
        if paragrafo["texto"][-1] not in ".!?":
            paragrafo["texto"] += "."
    return paragrafos, descartados


def escore_sus(respostas: list[int]) -> float:
    return 2.5 * sum(r - 1 if i % 2 == 0 else 5 - r for i, r in enumerate(respostas))


def markdown_sus(sus: dict) -> list[str]:
    respostas, comentarios = sus["respostas"], sus.get("comentarios", {})
    linhas = ["## SUS", "", "| Nº | Afirmação | Resposta | Comentário |", "|---|---|---|---|"]
    for numero, (afirmacao, resposta) in enumerate(zip(SUS_AFIRMACOES, respostas, strict=True), start=1):
        linhas.append(f"| {numero} | {afirmacao} | {resposta} | {comentarios.get(str(numero), '')} |")
    escore = f"{escore_sus(respostas):.1f}".replace(".", ",")
    return [*linhas, "", f"**Escore SUS:** {escore}", ""]


def markdown(codigo: str, partes: list[tuple[Path, dict]], sus: dict) -> str:
    paragrafos, descartados = curar(partes)
    rotulos = {audio: f"parte {numero}" for numero, (audio, _) in enumerate(partes, start=1)}
    audios = ", ".join(f"{rotulos[audio]} ({duracao(audio)})" for audio, _ in partes)
    linhas = [
        f"# Sessão de teste: {codigo}",
        "",
        "| Campo | Valor |",
        "|---|---|",
        f"| Áudios | {audios} |",
        f"| Transcrição | mlx-whisper, `{MODELO}`, português |",
        "| Curadoria | Automática por regras, sem IA generativa. Conferir com o áudio antes de citar |",
        f"| Trechos descartados | {len(descartados)} (lista no fim) |",
        "",
        "A transcrição não separa falantes: moderador e participante aparecem no mesmo fluxo. "
        "A minutagem `[mm:ss]` é relativa ao áudio indicado.",
        "",
    ]
    linhas += markdown_sus(sus)
    for secao, grupo in groupby(paragrafos, key=lambda p: p["secao"]):
        linhas += [f"## {SECOES[secao]}", ""]
        audio_atual = None
        for paragrafo in grupo:
            if len(partes) > 1 and paragrafo["audio"] != audio_atual:
                audio_atual = paragrafo["audio"]
                linhas += [f"_Áudio: {rotulos[audio_atual]}_", ""]
            linhas += [f"**[{minutagem(paragrafo['inicio'])}]** {paragrafo['texto']}", ""]
    if descartados:
        linhas += ["## Trechos descartados", "", "| Áudio | Minutagem | Texto bruto | Motivo |", "|---|---|---|---|"]
        linhas += [
            f"| {rotulos[d['audio']]} | {minutagem(d['inicio'])} | {d['texto']} | {d['motivo']} |" for d in descartados
        ]
        linhas.append("")
    return "\n".join(linhas)


def anonimizador(dados: dict):
    """Troca nomes de participantes pelo código e os demais nomes falados pelo substituto, do mais longo ao mais curto."""
    trocas = {nome: p["codigo"] for nome, p in dados["participantes"].items()} | dados["outros_nomes"]
    trocas = {nome.lower(): substituto for nome, substituto in trocas.items()}
    nomes = re.compile(r"\b(?:" + "|".join(map(re.escape, sorted(trocas, key=len, reverse=True))) + r")\b", re.IGNORECASE)
    return lambda texto: nomes.sub(lambda m: trocas[m.group().lower()], texto)


def main() -> None:
    dados = json.loads((PASTA / "participantes.json").read_text())
    anonimizar = anonimizador(dados)
    audios = sorted(PASTA.glob("*.m4a"), key=pessoa_e_parte)
    SAIDA.mkdir(exist_ok=True)
    for nome, arquivos in groupby(audios, key=lambda a: pessoa_e_parte(a)[0]):
        participante = dados["participantes"][nome]
        partes = [(audio, transcrever(audio)) for audio in arquivos]
        destino = SAIDA / f"{participante['codigo']}.md"
        destino.write_text(anonimizar(markdown(participante["codigo"], partes, participante)))
        print(destino.relative_to(PASTA))


if __name__ == "__main__":
    main()
