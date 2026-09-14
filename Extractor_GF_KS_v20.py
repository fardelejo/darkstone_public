# ============================================================
# Extractor Gamefound / Kickstarter
# ============================================================
# v20 - 2026-09-14
# - Traducciones: caché, control de errores y pausa para evitar el límite de Google Translate
# v19 - 2026-03-07
# - Kickstarter: eliminada línea 'Meta de financiación' del estado del proyecto
# - Kickstarter: añadidos 6 placeholders de imagen al final del cuerpo del post
# v17 - 2026-03-07
# - Kickstarter: fecha fin extraída con regex multilingüe (antes del / by)
# v16 - 2026-03-07
# - Conversión automática USD→EUR con tipo de cambio en tiempo real si el estado contiene '$'
# - Versión del script visible en la esquina inferior izquierda de la ventana
# v15 - 2026-03-07
# - Chromium: geolocation España + permissions para forzar precios en euros
# v14 - 2026-03-07
# - Pledge Levels (Kickstarter y Gamefound): lista decimal SMF [list type=decimal][li] con emoji 🟢
# - Pledge Levels: descripción del pledge traducida al castellano
# - Kickstarter: rellena 'Estado del proyecto' con recaudación, meta, mecenas y días restantes
# - Chromium se lanza en locale es-ES y timezone Europe/Madrid
# v11 - 2026-03-01
#   - Textos botones: "📊 Leer datos campaña", "🔭 Leer datos precampaña", "🏁 Leer datos de fin de campaña"
# v10 - 2026-03-01
#   - Icono ventana: favicon.ico (barra título y tareas)
#   - Imagen dslogo22.png centrada antes del primer texto
# v09 - 2026-03-01
#   - Logo dslogo22.png en la ventana principal (barra de título y tareas)
# v08 - 2026-03-01
#   - Stretch goals: construye frase directamente con los números extraídos
#     para evitar traducciones incorrectas de Google
# v07 - 2026-03-01
#   - Línea stretch goals: fuerza "Stretch Goals" en lugar de traducción literal
# v06 - 2026-03-01
#   - Nuevo botón "Leer fin de campaña" (solo Gamefound)
#   - Extrae: número de mecenas, recaudación total,
#     porcentaje meta y stretch goals (traducidos al español)
#   - Formato BBCode SimpleMachines con emojis 🟢
# v05 - 2026-02-27
#   - Recaudación actual: usa selector h3.gfu-hd--d1 (incluye símbolo moneda)
#   - Días restantes: detecta español e inglés ("X days left")
# v04 - 2026-02-27
#   - Días restantes: añadido soporte inglés ("X days left")
# v03 - 2026-02-26
#   - Botón "Leer precampaña" (solo Gamefound)
#   - Título precampaña: "Titulo by Empresa [Próx. En GF]"
#   - Cuerpo precampaña sin stretch goals, gastos envío, fecha fin ni pledge levels
#   - Imágenes precampaña con mismo método que campaña normal
# v01 - versión inicial
# ============================================================
import tkinter as tk
from tkinter import messagebox
from playwright.sync_api import sync_playwright
from deep_translator import GoogleTranslator
from datetime import datetime
from zoneinfo import ZoneInfo
import re
import time
import threading
import requests

cache_traducciones = {}
ultima_traduccion = 0

def traducir_es(texto):
    """Traduce al castellano con caché y control de frecuencia."""
    global ultima_traduccion
    texto = (texto or "").strip()
    if not texto:
        return texto
    if texto in cache_traducciones:
        return cache_traducciones[texto]
    espera = 0.3 - (time.time() - ultima_traduccion)
    if espera > 0:
        time.sleep(espera)
    try:
        traduccion = traducir_es(texto)
        ultima_traduccion = time.time()
        cache_traducciones[texto] = traduccion
        return traduccion
    except Exception:
        return texto

def parsear_fecha(fecha_iso):
    dt = datetime.fromisoformat(fecha_iso.replace("Z", "+00:00"))
    dt_cet = dt.astimezone(ZoneInfo("Europe/Madrid"))
    return dt_cet.strftime("%d/%m/%Y %H:%M CET")

def detectar_plataforma(url):
    if "kickstarter.com" in url:
        return "kickstarter"
    elif "gamefound.com" in url:
        return "gamefound"
    else:
        return "desconocida"

def convertir_usd_eur(texto):
    """Convierte cualquier valor con $ a euros usando tipo de cambio en tiempo real."""
    match = re.search(r'\$\s*([\d][\d,\.]+)|([\d][\d,\.]+)\s*\$', texto)
    if not match:
        return texto
    try:
        valor_str = (match.group(1) or match.group(2)).replace(',', '').replace('.', '')
        usd = float(valor_str)
        r = requests.get('https://open.er-api.com/v6/latest/USD', timeout=5)
        tasa = r.json()['rates']['EUR']
        eur = usd * tasa
        return f"{eur:,.2f} €"
    except:
        return texto

def extraer_kickstarter(page, url):
    # Título
    titulo = page.locator('h1.project-name').first.inner_text().strip()
    titulo_hilo = f"Kickstarter - {titulo}"

    # Imagen principal
    imagen = page.locator('div.aspect-ratio--16x9 img').first.get_attribute("src")
    imagen_limpia = imagen if imagen else "No encontrada"

    # Descripción traducida
    descripcion_raw = page.locator('p.project-description').first.inner_text().strip()
    descripcion = traducir_es(descripcion_raw)

    # Empresa editora / Autores
    empresa = "No encontrada"
    try:
        empresa = page.locator('div.type-14.bold.clip.ellipsis.do-not-visually-track').first.inner_text().strip()
    except:
        pass

    # Fecha fin
    fecha_fin = "No encontrada"
    try:
        texto_deadline = page.locator('span[data-test-id="deadline-exists"]').first.inner_text().strip()
        fecha_match = re.search(r'(?:antes del|by)\s+(.+?)\.', texto_deadline, re.IGNORECASE)
        if fecha_match:
            fecha_fin = fecha_match.group(1).strip()
    except:
        pass

    # Pledge Levels
    pledge_levels = ""
    try:
        page.wait_for_selector('article[data-test-id^="reward-"]', timeout=10000)
        cards = page.locator('article[data-test-id^="reward-"]').all()
        entradas = []
        for card in cards:
            try:
                nombre = card.locator('h3.support-700.semibold.kds-heading.type-18').first.inner_text(timeout=5000).strip()
                precio = card.locator('p.support-700.type-18.m0.shrink0').first.inner_text(timeout=5000).strip()
                descripcion_pledge = card.locator('div.type-14.lh20px.mb0.support-700.text-prewrap').first.inner_text(timeout=5000).strip()
                desc_pledge_es = traducir_es(descripcion_pledge)
                entradas.append(f"[li]🟢 {precio} - [b]{nombre}[/b]: {desc_pledge_es}[/li]")
            except:
                entradas.append("[li]🟢 (reward no parseado)[/li]")
        pledge_levels = "[list type=decimal]\n" + "\n".join(entradas) + "\n[/list]" if entradas else "No encontrados"
    except Exception as e:
        pledge_levels = f"Error extrayendo pledge levels: {e}"

    cuerpo = (
        f"[center][size=20pt][color=purple][b]{titulo}[/b][/color][/size][/center]\n\n"
        f"[center][img]{imagen_limpia}[/img][/center]\n\n"
        f"[b][u]Descripción:[/u][/b] {descripcion}\n\n"
        f"[b][u]Empresa editora / Autores:[/u][/b] {empresa}\n\n"
        f"[b][u]Enlace a la campaña:[/u][/b] {url}\n\n"
        f"[b][u]Fecha fin:[/u][/b] {fecha_fin}\n\n"
        f"[b][u]Idioma del juego:[/u][/b] [en]\n\n"
        f"[b][u]Pledge Levels:[/u][/b]\n{pledge_levels}\n\n"
        f"[b][u]Stretch Goals:[/u][/b] \n\n"
        f"[b][u]Gastos de envío/VAT:[/u][/b] \n\n"
        f"[b][u]Imágenes del juego:[/u][/b]\n"
f"[center]\n"
f"[img]xxx[/img]\n"
f"[img]xxx[/img]\n"
f"[img]xxx[/img]\n"
f"[img]xxx[/img]\n"
f"[img]xxx[/img]\n"
f"[img]xxx[/img]\n"
f"[/center]\n\n"
    )

    # Estado campaña KS
    recaudacion = "No encontrada"
    mecenas_ks = "No encontrado"
    dias_ks = "No encontrado"
    try:
        recaudacion = page.locator("span.ksr-green-500").first.inner_text().strip()
        recaudacion = convertir_usd_eur(recaudacion)
    except:
        pass
    try:
        mecenas_ks = page.locator("div.block.type-16.type-28-md.bold.dark-grey-500 span").first.inner_text().strip()
    except:
        pass
    try:
        dias_ks = page.locator("span.block.type-16.type-28-md.bold.dark-grey-500").first.inner_text().strip()
    except:
        pass

    estado = (
        f"Actualización del estado de la campaña:\n"
        f"🔴 [b][u]Recaudación actual:[/u][/b] [b][color=blue]{recaudacion}[/color][/b]\n"
        f"🔴 [b][u]Número de mecenas:[/u][/b] [b][color=blue]{mecenas_ks}[/color][/b]\n"
        f"🔴 [b][u]Días de campaña restantes:[/u][/b] [b][color=blue]{dias_ks}[/color][/b]"
    )
    return titulo_hilo, cuerpo, estado

def extraer_gamefound(page, url):
    # Scroll para cargar imágenes lazy
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    time.sleep(2)
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    time.sleep(2)

    titulo_raw = page.title()
    html = page.content()

    # Título
    titulo = re.sub(r'\s*[-–]\s*(Gamefound|Kickstarter).*$', '', titulo_raw).strip()
    titulo = re.sub(r'\s+by\s+.+$', '', titulo).strip()

    # Empresa editora / Autores
    empresa_match = re.search(r'\bby\s+(.+?)\s*[-–]\s*(Gamefound|Kickstarter)', titulo_raw)
    empresa = empresa_match.group(1).strip() if empresa_match else "No encontrada"

    # Imagen principal
    imagen = page.locator('meta[property="og:image"]').first.get_attribute("content")

    # Descripción traducida
    descripcion_raw = page.locator('meta[property="og:description"]').first.get_attribute("content")
    descripcion = traducir_es(descripcion_raw)

    # Etiquetas / Tags traducidas
    etiquetas = "No encontradas"
    try:
        tags_locator = page.locator('div[data-qa="project-properties:Genre"] a.gfu-tag')
        lista_tags = tags_locator.all_inner_texts()
        lista_tags_limpias = [tag.strip() for tag in lista_tags if tag.strip()]
        lista_tags_traducidas = [
            traducir_es(tag)
            for tag in lista_tags_limpias
        ]
        etiquetas = ", ".join(lista_tags_traducidas)
    except:
        pass

    # Fechas
    inicio_match = re.search(r'"publishedAt"\s*:\s*"([^"]+)"', html)
    fin_match    = re.search(r'"campaignEnd"\s*:\s*"([^"]+)"', html)
    fecha_inicio = parsear_fecha(inicio_match.group(1)) if inicio_match else "No encontrada"
    fecha_fin    = parsear_fecha(fin_match.group(1))    if fin_match    else "No encontrada"

    # Imagen gastos de envío/VAT
    envio_img_match = re.search(
        r'data-qa="project-description-section-title:Shipping".*?<img[^>]+src="(https://[^"]+)"',
        html, re.DOTALL
    )
    envio_img = envio_img_match.group(1) if envio_img_match else "No encontrada"

    # Días restantes (solo el número)
    dias_restantes = "No encontrado"
    try:
        span = page.locator("span").filter(has_text=re.compile(r'\d+\s+d[íi]as? restantes', re.IGNORECASE)).first
        texto_span = span.inner_text().strip()
        dias_match = re.search(r'(\d+)\s+d[íi]as? restantes', texto_span, re.IGNORECASE)
        if dias_match:
            dias_restantes = dias_match.group(1)
    except:
        pass

    # Día de campaña (solo el número)
    campaign_day_match = re.search(r'"campaignDay"\s*:\s*(\d+)', html)
    campaign_day = campaign_day_match.group(1) if campaign_day_match else "No encontrado"

    # Recaudación actual
    fondos_match = re.search(r'"totalFundsGathered"\s*:\s*([\d.]+)', html)
    fondos = f"{float(fondos_match.group(1)):,.2f} €" if fondos_match else "No encontrada"

    # Número de mecenas
    mecenas_match = re.search(r'"totalBackersCount"\s*:\s*(\d+)', html)
    mecenas = mecenas_match.group(1) if mecenas_match else "No encontrado"

    # Pledge Levels
    pledge_levels = ""
    try:
        cards = page.locator('div[data-qa^="reward-box:"]').all()
        entradas = []
        for card in cards:
            nombre = card.locator('a[data-qa="reward-box-element:Name"]').first.inner_text().strip()
            precio = card.locator('span[data-qa="price-type:Effective"]').first.inner_text().strip()
            descripcion_pledge = card.locator('div[data-qa="reward-box-element:Abstract"] a').first.inner_text().strip()
            desc_pledge_es = traducir_es(descripcion_pledge)
            entradas.append(f"[li]🟢 {precio} - [b]{nombre}[/b]: {desc_pledge_es}[/li]")
        pledge_levels = "[list type=decimal]\n" + "\n".join(entradas) + "\n[/list]"
    except:
        pass

    # Imágenes del juego (primera suelta, resto en spoiler)
    imagenes_juego = ""
    try:
        imgs = page.locator('div.gfu-richtext.gfu-richtext--article img.gfu-embed__item')
        lista_imgs = imgs.all()
        urls_imagenes = []
        for img in lista_imgs:
            src = img.get_attribute("src")
            if src and src.startswith("https://"):
                urls_imagenes.append(src)
        urls_imagenes = list(dict.fromkeys(urls_imagenes))

        if urls_imagenes:
            primera = f"[center][img]{urls_imagenes[0]}[/img][/center]"
            if len(urls_imagenes) > 1:
                resto = "\n".join(f"[center][img]{src}[/img][/center]" for src in urls_imagenes[1:])
                imagenes_juego = f"{primera}\n[spoiler=\"Ver todas las imágenes.\"]\n{resto}\n[/spoiler]"
            else:
                imagenes_juego = primera
    except:
        pass

    titulo_hilo = f"Gamefound - {titulo}"

    cuerpo = (
        f"[center][size=20pt][color=purple][b]{titulo}[/b][/color][/size][/center]\n\n"
        f"[center][img]{imagen}[/img][/center]\n\n"
        f"[b][u]Tipo de juego / Etiquetas:[/u][/b] {etiquetas}\n\n"
        f"[b][u]Descripción:[/u][/b] {descripcion}\n\n"
        f"[b][u]Empresa editora / Autores:[/u][/b] {empresa}\n\n"
        f"[b][u]Enlace a la campaña:[/u][/b] {url}\n\n"
        f"[b][u]Fecha inicio:[/u][/b] {fecha_inicio}\n\n"
        f"[b][u]Fecha fin:[/u][/b] {fecha_fin}\n\n"
        f"[b][u]Idioma del juego:[/u][/b] [en]\n\n"
        f"[b][u]Pledge Levels:[/u][/b]\n{pledge_levels}\n\n"
        f"[b][u]Stretch Goals:[/u][/b] \n\n"
        f"[b][u]Gastos de envío/VAT:[/u][/b]\n"
        f"[center][img]{envio_img}[/img][/center]\n\n"
        f"[b][u]Imágenes del juego:[/u][/b]\n"
        f"{imagenes_juego}"
    )

    estado = (
        f"Actualización del estado de la campaña:\n"
        f"🔴 [b][u]Recaudación actual:[/u][/b] [b][color=blue]{fondos}[/color][/b]\n"
        f"🔴 [b][u]Número de mecenas:[/u][/b] [b][color=blue]{mecenas}[/color][/b]\n"
        f"🔴 [b][u]Días de campaña restantes:[/u][/b] [b][color=blue]{dias_restantes}[/color][/b]\n"
        f"🔴 [b][u]Días desde el inicio de campaña:[/u][/b] [b][color=blue]{campaign_day}[/color][/b]"
    )

    return titulo_hilo, cuerpo, estado


def extraer_precampana_gamefound(page, url):
    # Scroll para cargar imágenes lazy
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    time.sleep(2)
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    time.sleep(2)

    titulo_raw = page.title()
    html = page.content()

    # Título limpio (sin "- Gamefound")
    titulo = re.sub(r'\s*[-–]\s*(Gamefound|Kickstarter).*$', '', titulo_raw).strip()

    # Empresa: lo que va después de "by " antes de "- Gamefound"
    empresa_match = re.search(r'\bby\s+(.+?)\s*[-–]\s*(Gamefound|Kickstarter)', titulo_raw)
    empresa = empresa_match.group(1).strip() if empresa_match else "No encontrada"

    # Imagen principal (og:image)
    imagen = page.locator('meta[property="og:image"]').first.get_attribute("content")

    # Descripción traducida
    descripcion_raw = page.locator('meta[property="og:description"]').first.get_attribute("content")
    descripcion = traducir_es(descripcion_raw)

    # Etiquetas / Tags traducidas
    etiquetas = "No encontradas"
    try:
        tags_locator = page.locator('div[data-qa="project-properties:Genre"] a.gfu-tag')
        lista_tags = tags_locator.all_inner_texts()
        lista_tags_limpias = [tag.strip() for tag in lista_tags if tag.strip()]
        lista_tags_traducidas = [
            traducir_es(tag)
            for tag in lista_tags_limpias
        ]
        etiquetas = ", ".join(lista_tags_traducidas)
    except:
        pass

    # Imágenes del juego (mismo método que campaña normal)
    imagenes_juego = ""
    try:
        imgs = page.locator('div.gfu-richtext.gfu-richtext--article img.gfu-embed__item')
        lista_imgs = imgs.all()
        urls_imagenes = []
        for img in lista_imgs:
            src = img.get_attribute("src")
            if src and src.startswith("https://"):
                urls_imagenes.append(src)
        urls_imagenes = list(dict.fromkeys(urls_imagenes))
        if urls_imagenes:
            primera = f"[center][img]{urls_imagenes[0]}[/img][/center]"
            if len(urls_imagenes) > 1:
                resto = "\n".join(f"[center][img]{src}[/img][/center]" for src in urls_imagenes[1:])
                imagenes_juego = f"{primera}\n[spoiler=\"Ver todas las imágenes.\"]\n{resto}\n[/spoiler]"
            else:
                imagenes_juego = primera
    except:
        pass

    # Título del hilo: "Titulo by Empresa [Próx. En GF]"
    titulo_sin_gf = re.sub(r'\s*[-–]\s*(Gamefound|Kickstarter).*$', '', titulo_raw).strip()
    titulo_hilo = f"{titulo_sin_gf} [Próx. En GF]"

    cuerpo = (
        f"[center][size=20pt][color=purple][b]{titulo}[/b][/color][/size][/center]\n\n"
        f"[center][img]{imagen}[/img][/center]\n\n"
        f"[b][u]Tipo de juego / Etiquetas:[/u][/b] {etiquetas}\n\n"
        f"[b][u]Descripción:[/u][/b] {descripcion}\n\n"
        f"[b][u]Empresa editora / Autores:[/u][/b] {empresa}\n\n"
        f"[b][u]Enlace a la precampaña:[/u][/b] {url}\n\n"
        f"[b][u]Fecha inicio:[/u][/b] Por definir\n\n"
        f"[b][u]Idioma del juego:[/u][/b] [en]\n\n"
        f"[b][u]Imágenes del juego:[/u][/b]\n"
        f"{imagenes_juego}"
    )

    estado = ""
    return titulo_hilo, cuerpo, estado


def extraer_fin_campana(page, url):
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    time.sleep(2)
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    time.sleep(2)

    titulo_raw = page.title()
    titulo = re.sub(r'\s*[-–]\s*(Gamefound|Kickstarter).*$', '', titulo_raw).strip()
    titulo = re.sub(r'\s+by\s+.+$', '', titulo).strip()

    empresa_match = re.search(r'\bby\s+(.+?)\s*[-–]\s*(Gamefound|Kickstarter)', titulo_raw)
    empresa = empresa_match.group(1).strip() if empresa_match else "No encontrada"

    backers_raw = ""
    fondos_raw = ""
    porcentaje_raw = ""
    stretch_raw = ""

    try:
        backers_raw = page.locator('h5[data-qa="project-summary-stats:BackersCount"]').inner_text().strip()
    except:
        pass
    try:
        fondos_raw = page.locator('h3[data-qa="project-summary-stats:FundsGathered"]').inner_text().strip()
    except:
        pass
    try:
        porcentaje_raw = page.locator('p[data-qa="project-summary-stats:PercentageOfGoal"]').inner_text().strip()
    except:
        pass
    try:
        stretch_raw = page.locator('p[data-qa="project-summary-stats:StretchGoalsCount"]').inner_text().strip()
    except:
        pass

    # Extraer solo número de backers (ej: "174 backers raised" -> "174")
    backers_num = ""
    m = re.search(r'(\d[\d,\.]*)', backers_raw)
    if m:
        backers_num = m.group(1)

    # Traducir porcentaje y stretch goals
    porcentaje_es = porcentaje_raw
    stretch_es = stretch_raw
    try:
        if porcentaje_raw:
            porcentaje_es = traducir_es(porcentaje_raw)
        if stretch_raw:
            # Extraer los dos números (ej: "2 of 5") y construir la frase directamente
            nums = re.findall(r'\d+', stretch_raw)
            if len(nums) >= 2:
                stretch_es = f"{nums[0]} de {nums[1]} Stretch Goals desbloqueados."
            else:
                stretch_es = stretch_raw
    except:
        pass

    titulo_hilo = f"Gamefound - {titulo}"

    cuerpo = (
        f"[b][u]Estadísticas de fin de campaña:[/u][/b]\n"
        f"🟢 [b][u]Número de mecenas:[/u][/b] {backers_num}\n"
        f"🟢 [b][u]Recaudación total:[/u][/b] {fondos_raw}\n"
        f"🟢 {porcentaje_es}\n"
        f"🟢 {stretch_es}\n"
    )

    estado = ""
    return titulo_hilo, cuerpo, estado

def extraer_datos(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
                locale="es-ES",
                timezone_id="Europe/Madrid",
                geolocation={"latitude": 40.4168, "longitude": -3.7038},
                permissions=["geolocation"]
            )
        page = context.new_page()
        page.goto(url, timeout=60000)
        page.wait_for_load_state("domcontentloaded")
        time.sleep(5)

        plataforma = detectar_plataforma(url)

        if plataforma == "kickstarter":
            titulo_hilo, cuerpo, estado = extraer_kickstarter(page, url)
        elif plataforma == "gamefound":
            titulo_hilo, cuerpo, estado = extraer_gamefound(page, url)
        else:
            titulo_hilo = "Plataforma no reconocida"
            cuerpo = "La URL introducida no es de Kickstarter ni de Gamefound."
            estado = ""

        browser.close()
        return titulo_hilo, cuerpo, estado

def leer_datos_thread():
    url = entry_url.get().strip()
    if not url:
        messagebox.showwarning("URL vacía", "Por favor pega una URL antes de continuar.")
        return

    btn_leer.config(state="disabled", text="Cargando...")
    entry_titulo_hilo.delete(0, tk.END)
    texto_resultado.delete("1.0", tk.END)
    texto_resultado.insert(tk.END, "Extrayendo datos, espera...")
    texto_estado.delete("1.0", tk.END)

    def tarea():
        try:
            titulo_hilo, cuerpo, estado = extraer_datos(url)
            entry_titulo_hilo.delete(0, tk.END)
            entry_titulo_hilo.insert(0, titulo_hilo)
            texto_resultado.delete("1.0", tk.END)
            texto_resultado.insert(tk.END, cuerpo)
            texto_estado.delete("1.0", tk.END)
            texto_estado.insert(tk.END, estado)
        except Exception as e:
            texto_resultado.delete("1.0", tk.END)
            texto_resultado.insert(tk.END, f"Error: {e}")
        finally:
            btn_leer.config(state="normal", text="Leer datos")

    threading.Thread(target=tarea, daemon=True).start()


def leer_precampana_thread():
    url = entry_url.get().strip()
    if not url:
        messagebox.showwarning("URL vacía", "Por favor pega una URL antes de continuar.")
        return
    if detectar_plataforma(url) != "gamefound":
        messagebox.showwarning("Solo Gamefound", "La función de precampaña solo está disponible para Gamefound.")
        return

    btn_precampana.config(state="disabled", text="Cargando...")
    entry_titulo_hilo.delete(0, tk.END)
    texto_resultado.delete("1.0", tk.END)
    texto_resultado.insert(tk.END, "Extrayendo precampaña, espera...")
    texto_estado.delete("1.0", tk.END)

    def tarea():
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)
                context = browser.new_context(
                        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
                        locale="es-ES",
                        timezone_id="Europe/Madrid",
                        geolocation={"latitude": 40.4168, "longitude": -3.7038},
                        permissions=["geolocation"]
                    )
                page = context.new_page()
                page.goto(url, timeout=60000)
                page.wait_for_load_state("domcontentloaded")
                time.sleep(5)
                titulo_hilo, cuerpo, estado = extraer_precampana_gamefound(page, url)
                browser.close()
            entry_titulo_hilo.delete(0, tk.END)
            entry_titulo_hilo.insert(0, titulo_hilo)
            texto_resultado.delete("1.0", tk.END)
            texto_resultado.insert(tk.END, cuerpo)
            texto_estado.delete("1.0", tk.END)
            texto_estado.insert(tk.END, estado)
        except Exception as e:
            texto_resultado.delete("1.0", tk.END)
            texto_resultado.insert(tk.END, f"Error: {e}")
        finally:
            btn_precampana.config(state="normal", text="Leer precampaña")

    threading.Thread(target=tarea, daemon=True).start()


def leer_fin_campana_thread():
    url = entry_url.get().strip()
    if not url:
        messagebox.showwarning("URL vacía", "Por favor pega una URL antes de continuar.")
        return
    if detectar_plataforma(url) != "gamefound":
        messagebox.showwarning("Solo Gamefound", "La función de fin de campaña solo está disponible para Gamefound.")
        return

    btn_fin.config(state="disabled", text="Cargando...")
    entry_titulo_hilo.delete(0, tk.END)
    texto_resultado.delete("1.0", tk.END)
    texto_resultado.insert(tk.END, "Extrayendo fin de campaña, espera...")
    texto_estado.delete("1.0", tk.END)

    def tarea():
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)
                context = browser.new_context(
                        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
                        locale="es-ES",
                        timezone_id="Europe/Madrid",
                        geolocation={"latitude": 40.4168, "longitude": -3.7038},
                        permissions=["geolocation"]
                    )
                page = context.new_page()
                page.goto(url, timeout=60000)
                page.wait_for_load_state("domcontentloaded")
                time.sleep(5)
                titulo_hilo, cuerpo, estado = extraer_fin_campana(page, url)
                browser.close()
            entry_titulo_hilo.delete(0, tk.END)
            entry_titulo_hilo.insert(0, titulo_hilo)
            texto_resultado.delete("1.0", tk.END)
            texto_resultado.insert(tk.END, cuerpo)
            texto_estado.delete("1.0", tk.END)
            texto_estado.insert(tk.END, estado)
        except Exception as e:
            texto_resultado.delete("1.0", tk.END)
            texto_resultado.insert(tk.END, f"Error: {e}")
        finally:
            btn_fin.config(state="normal", text="Leer fin de campaña")

    threading.Thread(target=tarea, daemon=True).start()

def copiar_titulo():
    contenido = entry_titulo_hilo.get().strip()
    if contenido:
        root.clipboard_clear()
        root.clipboard_append(contenido)
        messagebox.showinfo("Copiado", "Título del hilo copiado al portapapeles.")

def copiar_cuerpo():
    contenido = texto_resultado.get("1.0", tk.END).strip()
    if contenido:
        root.clipboard_clear()
        root.clipboard_append(contenido)
        messagebox.showinfo("Copiado", "Texto copiado al portapapeles.")

def copiar_estado():
    contenido = texto_estado.get("1.0", tk.END).strip()
    if contenido:
        root.clipboard_clear()
        root.clipboard_append(contenido)
        messagebox.showinfo("Copiado", "Estado copiado al portapapeles.")

# --- Ventana principal ---
root = tk.Tk()
root.title("Extractor Gamefound / Kickstarter")
root.resizable(True, True)

# Icono de ventana (barra título + barra de tareas)
try:
    root.iconbitmap("favicon.ico")
except Exception:
    pass

# Imagen dslogo22.png centrada antes del primer texto
try:
    from PIL import Image, ImageTk
    img_logo = Image.open("dslogo22.png")
    photo_logo = ImageTk.PhotoImage(img_logo)
    lbl_logo = tk.Label(root, image=photo_logo)
    lbl_logo.image = photo_logo  # Mantener referencia para que no se destruya
    lbl_logo.pack(pady=(10, 0))
except Exception:
    pass

# --- Frame URL ---
frame_url = tk.Frame(root, padx=10, pady=10)
frame_url.pack(fill="x")
tk.Label(frame_url, text="Pega URL Gamefound / Kickstarter:").pack(anchor="w")
entry_url = tk.Entry(frame_url, width=80)
entry_url.pack(fill="x", pady=4)
frame_botones = tk.Frame(frame_url)
frame_botones.pack(anchor="e")
btn_leer = tk.Button(frame_botones, text="📊 Leer datos campaña", command=leer_datos_thread)
btn_leer.pack(side="left", padx=4)
btn_precampana = tk.Button(frame_botones, text="🔭 Leer datos precampaña", command=leer_precampana_thread)
btn_precampana.pack(side="left", padx=4)
btn_fin = tk.Button(frame_botones, text="🏁 Leer datos de fin de campaña", command=leer_fin_campana_thread)
btn_fin.pack(side="left", padx=4)

# --- Frame título hilo ---
frame_titulo = tk.Frame(root, padx=10, pady=6)
frame_titulo.pack(fill="x")
tk.Label(frame_titulo, text="Título del hilo:").pack(anchor="w")
frame_titulo_row = tk.Frame(frame_titulo)
frame_titulo_row.pack(fill="x")
entry_titulo_hilo = tk.Entry(frame_titulo_row, width=70)
entry_titulo_hilo.pack(side="left", fill="x", expand=True)
btn_copiar_titulo = tk.Button(frame_titulo_row, text="📋 Copiar título hilo", command=copiar_titulo)
btn_copiar_titulo.pack(side="left", padx=6)

# --- Frame cuerpo ---
frame_cuerpo = tk.Frame(root, padx=10, pady=10)
frame_cuerpo.pack(fill="both", expand=True)
tk.Label(frame_cuerpo, text="Cuerpo del post:").pack(anchor="w")
texto_resultado = tk.Text(frame_cuerpo, width=90, height=18, wrap="word")
texto_resultado.pack(fill="both", expand=True)
btn_copiar_cuerpo = tk.Button(frame_cuerpo, text="📋 Copiar cuerpo al portapapeles", command=copiar_cuerpo)
btn_copiar_cuerpo.pack(anchor="e", pady=6)

# --- Frame estado ---
frame_estado = tk.Frame(root, padx=10, pady=10)
frame_estado.pack(fill="x")
tk.Label(frame_estado, text="Estado del proyecto:").pack(anchor="w")
texto_estado = tk.Text(frame_estado, width=90, height=5, wrap="word")
texto_estado.pack(fill="x")
btn_copiar_estado = tk.Button(frame_estado, text="📋 Copiar estado al portapapeles", command=copiar_estado)
btn_copiar_estado.pack(anchor="e", pady=6)

lbl_version = tk.Label(root, text="Extractor GF/KS v20", font=("Arial", 7), fg="gray")
lbl_version.pack(anchor="sw", padx=6, pady=(0, 4))

root.mainloop()

