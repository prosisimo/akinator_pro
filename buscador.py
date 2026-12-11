import random
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
import wikipedia

wikipedia.set_lang("es")
nltk.download("punkt", quiet=True)
nltk.download("punkt_tab", quiet=True)
nltk.download("stopwords", quiet=True)


def buscar_en_internet(nombre_personaje):
  try:
    resultados = wikipedia.search(nombre_personaje, results=1)
    if not resultados:
      return None

    titulo_exacto = resultados[0]
    pagina = wikipedia.page(titulo_exacto, auto_suggest=False)
    resumen = wikipedia.summary(titulo_exacto, sentences=3, auto_suggest=False)
    imagen = pagina.images[0] if pagina.images else None

    tokens = word_tokenize(resumen.lower())
    stop_words = set(stopwords.words("spanish"))
    palabras_clave = [
        p for p in tokens if p.isalpha() and p not in stop_words and len(p) > 4
    ]
    top_palabras = ", ".join(list(dict.fromkeys(palabras_clave))[:5])

    texto_lower = resumen.lower()
    es_ficticio = any(
        w in texto_lower
        for w in [
            "personaje",
            "ficticio",
            "protagonista",
            "superhéroe",
            "anime",
            "manga",
            "videojuego",
            "cómic",
        ]
    )
    es_videojuego = any(
        w in texto_lower
        for w in ["videojuego", "nintendo", "playstation", "xbox", "consola"]
    )
    puede_volar = any(
        w in texto_lower
        for w in ["volar", "vuelo", "alas", "superpoderes", "saiyajin"]
    )

    atributos_auto = {
        1: not es_ficticio,
        2: es_videojuego,
        3: puede_volar,
    }

    return {
        "nombre_oficial": pagina.title,
        "resumen": resumen,
        "imagen": imagen,
        "url": pagina.url,
        "palabras_clave": top_palabras,
        "atributos": atributos_auto,
    }

  except wikipedia.exceptions.DisambiguationError as e:
    try:
      pagina = wikipedia.page(e.options[0], auto_suggest=False)
      resumen = wikipedia.summary(e.options[0], sentences=3, auto_suggest=False)
      return {
          "nombre_oficial": pagina.title,
          "resumen": resumen,
          "imagen": pagina.images[0] if pagina.images else None,
          "url": pagina.url,
          "palabras_clave": "personaje, wikipedia",
          "atributos": {1: True, 2: False, 3: False},
      }
    except Exception:
      return None

  except Exception:
    return None


def buscar_por_tema(tema, limite=12):
  try:
    busquedas = wikipedia.search(tema, results=3)
    if not busquedas:
      return []

    try:
      pagina_tema = wikipedia.page(busquedas[0], auto_suggest=False)
    except wikipedia.exceptions.DisambiguationError as e:
      pagina_tema = wikipedia.page(e.options[0], auto_suggest=False)

    enlaces = pagina_tema.links

    ignorar = (
        "anexo:",
        "categoría:",
        "wikipedia:",
        "ayuda:",
        "archivo:",
        "plantilla:",
        "especial:",
        "portal:",
        "isbn",
        "issn",
        "doi",
        "estados unidos",
        "españa",
        "argentina",
        "méxico",
        "japón",
        "inglés",
        "español",
        "japonés",
        "siglo ",
        "enero",
        "febrero",
        "marzo",
        "abril",
        "mayo",
        "junio",
        "julio",
        "agosto",
        "septiembre",
        "octubre",
        "noviembre",
        "diciembre",
        "shōnen",
        "manga",
        "anime",
        "toei",
        "shūeisha",
    )

    candidatos = []
    for link in enlaces:
      link_lower = link.lower()
      if (
          not link.isdigit()
          and len(link) > 3
          and not any(bad in link_lower for bad in ignorar)
      ):
        candidatos.append(link)

    inicio = 10 if len(candidatos) > 25 else 0
    return candidatos[inicio : inicio + limite]

  except Exception as e:
    print(f"Error buscando tema: {e}")
    return []


def obtener_articulo_aleatorio():
  try:
    titulo = wikipedia.random(pages=1)
    return buscar_en_internet(titulo)
  except Exception:
    return None