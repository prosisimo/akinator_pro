import asyncio
from buscador import buscar_en_internet, buscar_por_tema, obtener_articulo_aleatorio
from database import aprender_personaje, guardar_descripcion, inicializar_db, obtener_datos
import discord
from discord.ext import commands
from discord.ui import Button, View

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

inicializar_db()

usuarios_aprendiendo = set()
aprendizaje_infinito_activo = False


class AkinatorView(View):

  def __init__(self, canal, autor, candidatos, preguntas_dict):
    super().__init__(timeout=90)
    self.canal = canal
    self.autor = autor
    self.candidatos = candidatos
    self.preguntas_dict = preguntas_dict
    self.preguntas_pendientes = list(preguntas_dict.keys())
    self.historial = {}
    self.q_actual = self.preguntas_pendientes[0]

  async def manejar_respuesta(
      self, interaction: discord.Interaction, respuesta: bool
  ):
    if interaction.user != self.autor:
      return await interaction.response.send_message(
          "¡Esta no es tu partida! Dime *quiero jugar* para empezar la tuya.",
          ephemeral=True,
      )

    self.historial[self.q_actual] = respuesta
    self.candidatos = [
        p
        for p in self.candidatos
        if self.q_actual not in p["respuestas"]
        or p["respuestas"][self.q_actual] == respuesta
    ]
    self.preguntas_pendientes.pop(0)

    if len(self.candidatos) <= 1 or not self.preguntas_pendientes:
      await self.finalizar_juego(interaction)
    else:
      self.q_actual = self.preguntas_pendientes[0]
      await interaction.response.edit_message(
          content=f"❓ **{self.preguntas_dict[self.q_actual]}**", view=self
      )

  async def finalizar_juego(self, interaction: discord.Interaction):
    if len(self.candidatos) == 1:
      personaje = self.candidatos[0]["nombre"]
      await interaction.response.edit_message(
          content=f"🔍 Buscando datos en internet sobre **{personaje}**...",
          view=None,
      )

      info = await asyncio.to_thread(buscar_en_internet, personaje)
      embed = discord.Embed(
          title=f"🔮 ¡Tu personaje es {personaje}!",
          color=discord.Color.purple(),
      )

      if info:
        guardar_descripcion(personaje, info["resumen"])
        embed.description = info["resumen"]
        embed.add_field(
            name="🧠 Palabras clave (NLP)",
            value=info["palabras_clave"],
            inline=False,
        )
        embed.add_field(
            name="🌐 Fuente",
            value=f"[Ver en Wikipedia]({info['url']})",
            inline=False,
        )
        if info["imagen"] and info["imagen"].endswith((".jpg", ".png")):
          embed.set_thumbnail(url=info["imagen"])
      else:
        embed.description = (
            "¡Lo saqué de mi memoria! (No encontré ficha en Wikipedia)."
        )

      await interaction.edit_original_response(content="", embed=embed)

    else:
      await interaction.response.edit_message(
          content=(
              "😅 **¡Me ganaste!** No tengo ese personaje en mi base de"
              " datos.\n✍️ Escribe en el chat **el nombre del personaje** en el"
              " que pensabas:"
          ),
          view=None,
      )
      await self.modo_aprendizaje()

  async def modo_aprendizaje(self):
    usuarios_aprendiendo.add(self.autor.id)

    def check(m):
      return m.author == self.autor and m.channel == self.canal

    try:
      msg_nombre = await bot.wait_for("message", check=check, timeout=45.0)
      nombre_nuevo = msg_nombre.content.strip()

      await self.canal.send(
          f"💡 ¡Genial! Ahora escribe una **pregunta** cuya respuesta sea"
          f" **SÍ** para **{nombre_nuevo}** (ej: *¿Es un personaje de"
          " Marvel?*):"
      )

      msg_pregunta = await bot.wait_for("message", check=check, timeout=60.0)
      pregunta_nueva = msg_pregunta.content.strip()

      aprender_personaje(nombre_nuevo, self.historial, pregunta_nueva)
      info = await asyncio.to_thread(buscar_en_internet, nombre_nuevo)
      if info:
        guardar_descripcion(nombre_nuevo, info["resumen"])

      await self.canal.send(
          f"✅ **¡Aprendido!** Guardé a **{nombre_nuevo}** en mi base de datos"
          " y busqué su información en internet."
      )

    except asyncio.TimeoutError:
      await self.canal.send(
          "⌛ Tardaste mucho en responder. ¡No pude guardar el personaje!"
      )
    finally:
      usuarios_aprendiendo.discard(self.autor.id)

  @discord.ui.button(label="Sí", style=discord.ButtonStyle.green)
  async def btn_si(self, interaction: discord.Interaction, button: Button):
    await self.manejar_respuesta(interaction, True)

  @discord.ui.button(label="No", style=discord.ButtonStyle.red)
  async def btn_no(self, interaction: discord.Interaction, button: Button):
    await self.manejar_respuesta(interaction, False)


async def ciclo_aprendizaje_infinito(canal):
  global aprendizaje_infinito_activo
  contador = 0

  while aprendizaje_infinito_activo:
    info = await asyncio.to_thread(obtener_articulo_aleatorio)

    if info and aprendizaje_infinito_activo:
      aprender_personaje(info["nombre_oficial"], info["atributos"])
      guardar_descripcion(info["nombre_oficial"], info["resumen"])
      contador += 1

      if contador % 5 == 0:
        await canal.send(
            f"🧠 Llevo **{contador}** conceptos nuevos aprendidos (el último"
            f" fue: **{info['nombre_oficial']}**). Escribe *para* cuando"
            " quieras que me detenga."
        )

    await asyncio.sleep(2.5)

  await canal.send(
      f"🛑 **Aprendizaje detenido.** En total sumé **{contador}** entradas"
      " nuevas a mi memoria."
  )


async def iniciar_partida(canal, autor):
  candidatos, preguntas = obtener_datos()
  vista = AkinatorView(canal, autor, candidatos, preguntas)
  primera_q = list(preguntas.values())[0]
  await canal.send(
      f"🧞‍♂️ **Piensa en un personaje** (tengo {len(candidatos)} en mi"
      f" memoria)...\n\n❓ **{primera_q}**",
      view=vista,
  )


async def mostrar_memoria(canal):
  candidatos, preguntas = obtener_datos()
  nombres = ", ".join([p["nombre"] for p in candidatos[-30:]])
  await canal.send(
      f"🧠 **Memoria actual:**\n• **Total guardados:** {len(candidatos)}\n•"
      f" **Últimos aprendidos:** {nombres}\n• **Preguntas:** {len(preguntas)}"
  )


@bot.event
async def on_message(message):
  global aprendizaje_infinito_activo

  if message.author.bot or message.author.id in usuarios_aprendiendo:
    return

  texto = message.content.lower().strip()

  if any(
      frase in texto
      for frase in [
          "aprende solo",
          "aprende de todo",
          "modo estudio",
          "aprende infinito",
          "investiga solo",
      ]
  ):
    if aprendizaje_infinito_activo:
      await message.channel.send(
          "⚡ Ya estoy aprendiendo sin parar. Dime **para** cuando quieras que"
          " frene."
      )
    else:
      aprendizaje_infinito_activo = True
      await message.channel.send(
          "🚀 **¡Modo aprendizaje autónomo activado!** Voy a explorar Wikipedia"
          " sin parar y guardar todo lo que encuentre.\n🛑 Escribe **para** o"
          " **detente** cuando quieras que termine."
      )
      bot.loop.create_task(ciclo_aprendizaje_infinito(message.channel))

  elif texto in ["para", "detente", "stop", "basta", "frena", "parar"]:
    if aprendizaje_infinito_activo:
      aprendizaje_infinito_activo = False
      await message.channel.send(
          "⏳ Frenando... Terminando de guardar el último dato."
      )
    else:
      await message.channel.send(
          "No estaba investigando nada ahora mismo. ¿Quieres jugar?"
      )

  elif texto.startswith("aprende tema:"):
    tema = message.content.split(":", 1)[1].strip()
    await message.channel.send(
        f"🌐 Buscando en internet los principales referentes sobre **{tema}**..."
    )

    nombres = await asyncio.to_thread(buscar_por_tema, tema, 12)
    aprendidos = []

    for nombre in nombres:
      info = await asyncio.to_thread(buscar_en_internet, nombre)
      if info:
        aprender_personaje(info["nombre_oficial"], info["atributos"])
        guardar_descripcion(info["nombre_oficial"], info["resumen"])
        aprendidos.append(info["nombre_oficial"])

    if aprendidos:
      await message.channel.send(
          f"✅ **¡Tema aprendido!** Guardé {len(aprendidos)} resultados sobre"
          f" **{tema}**:\n**{', '.join(aprendidos)}**"
      )
    else:
      await message.channel.send(
          f"❌ No encontré resultados claros sobre el tema **{tema}**."
      )

  elif texto.startswith("aprende:"):
    lista_raw = message.content.split(":", 1)[1]
    nombres = [n.strip() for n in lista_raw.split(",") if n.strip()]

    await message.channel.send(
        f"📚 Investigando en internet sobre **{len(nombres)}** personajes..."
        " Dame unos segundos."
    )
    aprendidos = []

    for nombre in nombres:
      info = await asyncio.to_thread(buscar_en_internet, nombre)
      if info:
        aprender_personaje(info["nombre_oficial"], info["atributos"])
        guardar_descripcion(info["nombre_oficial"], info["resumen"])
        aprendidos.append(info["nombre_oficial"])

    if aprendidos:
      await message.channel.send(
          f"✅ **¡Carga completada!** Aprendí y guardé en mi base de datos a:"
          f" **{', '.join(aprendidos)}**"
      )
    else:
      await message.channel.send(
          "❌ No pude encontrar información clara sobre esos nombres."
      )

  elif any(
      frase in texto
      for frase in [
          "jugar",
          "adivina",
          "akinator",
          "partida",
          "juguemos",
          "empecemos",
      ]
  ):
    await iniciar_partida(message.channel, message.author)

  elif any(
      frase in texto
      for frase in ["memoria", "personajes", "qué sabes", "que sabes", "lista"]
  ):
    await mostrar_memoria(message.channel)

  elif any(
      frase in texto
      for frase in ["hola", "buenas", "hey", "ayuda", "que haces", "qué haces"]
  ):
    await message.channel.send(
        f"👋 ¡Hola {message.author.mention}! Soy tu Akinator IA.\n"
        "Puedes decirme:\n"
        "• *\"Quiero jugar\"*\n"
        "• *\"Aprende de todo\"* (investigo sin parar hasta que digas *para*)\n"
        "• *\"aprende tema: Dragon Ball\"*\n"
        "• *\"aprende: Batman, Spider-Man\"*\n"
        "• *\"¿Qué sabes?\"*"
    )

  await bot.process_commands(message)


@bot.command()
async def jugar(ctx):
  await iniciar_partida(ctx.channel, ctx.author)


@bot.command()
async def memoria(ctx):
  await mostrar_memoria(ctx.channel)


bot.run(
    "pon aquí tu token de Discord"
)