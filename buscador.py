import random
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
import wikipedia

wikipedia.set_lang("es")
nltk.download("punkt", quiet=True)
nltk.download("punkt_tab", quiet=True)
nltk.download("stopwords", quiet=True)


def _extraer_datos_pagina(pagina, resumen):
  imagen = None
  if pagina.images:
    for img in pagina.images:
      if img.lower().endswith((".jpg", ".jpeg", ".png")) and "icon" not in img.lower() and "logo" not in img.lower():
        imagen = img
        break

  tokens = word_tokenize(resumen.lower())
  stop_words = set(stopwords.words("spanish"))
  palabras_clave = [
      p for p in tokens if p.isalpha() and p not in stop_words and len(p) > 4
  ]
  top_palabras = ", ".join(list(dict.fromkeys(palabras_clave))[:5])
  if not top_palabras:
    top_palabras = "personaje, wikipedia"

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


def buscar_en_internet(nombre_personaje):
  try:
    resultados = wikipedia.search(nombre_personaje, results=4)
    if not resultados:
      return None

    for titulo in resultados:
      if "desambiguación" in titulo.lower():
        continue
      try:
        pagina = wikipedia.page(titulo, auto_suggest=False)
        resumen = wikipedia.summary(titulo, sentences=3, auto_suggest=False)
        if "puede referirse a:" in resumen.lower():
          continue
        return _extraer_datos_pagina(pagina, resumen)
      except wikipedia.exceptions.DisambiguationError as e:
        for opcion in e.options[:3]:
          if "desambiguación" in opcion.lower():
            continue
          try:
            pagina = wikipedia.page(opcion, auto_suggest=False)
            resumen = wikipedia.summary(opcion, sentences=3, auto_suggest=False)
            if "puede referirse a:" not in resumen.lower():
              return _extraer_datos_pagina(pagina, resumen)
          except Exception:
            continue
      except Exception:
        continue

    return None

  except Exception:
    return None


def buscar_por_tema(tema, limite=12):
  try:
    busquedas = wikipedia.search(tema, results=3)
    if not busquedas:
      return []

    pagina_tema = None
    for b in busquedas:
      try:
        pagina_tema = wikipedia.page(b, auto_suggest=False)
        break
      except wikipedia.exceptions.DisambiguationError as e:
        pagina_tema = wikipedia.page(e.options[0], auto_suggest=False)
        break
      except Exception:
        continue

    if not pagina_tema:
      return []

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