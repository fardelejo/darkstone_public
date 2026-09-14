# 🎲 Extractor Gamefound / Kickstarter

[![GitHub](https://img.shields.io/badge/GitHub-darkstone_public-181717?logo=github)](https://github.com/fardelejo/darkstone_public)

Herramienta de escritorio para extraer automáticamente la información de campañas de crowdfunding en **Gamefound** y **Kickstarter**, y formatearla en BBCode listo para pegar en foros SimpleMachines.

---

## ✨ Funcionalidades

- 📊 **Leer datos campaña** — Extrae título, descripción, empresa, fechas, pledge levels, imágenes y estado actual
- 🔭 **Leer datos precampaña** — Extrae información básica de proyectos aún no lanzados (solo Gamefound)
- 🏁 **Leer datos de fin de campaña** — Extrae estadísticas finales: mecenas, recaudación, porcentaje y Stretch Goals (solo Gamefound)

---

## 🖥️ Requisitos previos

- Windows 10/11
- [Python 3.12 o superior](https://www.python.org/downloads/) — marcar **"Add Python to PATH"** durante la instalación

---

## 🚀 Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/fardelejo/darkstone_public.git
cd darkstone_public
```

### 2. Crear el entorno virtual

```cmd
python -m venv venv
venv\Scripts\activate
```

> El prompt cambiará a `(venv)` cuando esté activo.

### 3. Instalar dependencias

```cmd
pip install playwright deep-translator pillow tzdata
```

### 4. Instalar Chromium

```cmd
playwright install chromium
```

---

## ▶️ Ejecución

```cmd
venv\Scripts\activate
python Extractor_GF_KS_v11.py
```

### Acceso rápido (opcional)

Crea un archivo `arrancar.bat` en la carpeta del proyecto con este contenido:

```bat
@echo off
cd /d %~dp0
call venv\Scripts\activate
python Extractor_GF_KS_v11.py
```

A partir de entonces basta con hacer **doble clic** en `arrancar.bat`.

---

## 📁 Archivos necesarios en la carpeta

| Archivo | Descripción |
|---|---|
| `Extractor_GF_KS_v11.py` | Script principal |
| `favicon.ico` | Icono de la ventana |
| `dslogo22.png` | Logo mostrado en la interfaz |

---

## 📦 Dependencias

| Librería | Uso |
|---|---|
| `playwright` | Navegador automatizado para extraer datos |
| `deep-translator` | Traducción automática al español |
| `pillow` | Carga de imágenes en la interfaz |
| `tzdata` | Soporte de zonas horarias en Windows |

---

## 📝 Release Notes


| Versión | Fecha | Cambios |
|---|---|---|
| v20 | 2026-09-14 | Traducciones: caché, pausa entre solicitudes y control de errores para evitar el límite de Google Translate |
| v19 | 2026-03-07 | Idioma del juego: valor por defecto `[en]` |
| v18 | 2026-03-07 | Kickstarter: sin "Meta de financiación"; 6 placeholders de imagen |
| v17 | 2026-03-07 | Kickstarter: fecha fin con regex multilingüe (antes del / by) |
| v16 | 2026-03-07 | Conversión USD→EUR en tiempo real; versión visible en ventana |
| v15 | 2026-03-07 | Chromium: geolocalización España + permisos |
| v14 | 2026-03-07 | Pledge Levels: lista decimal SMF con 🟢 + traducción; estado KS con recaudación/mecenas/días |
| v13 | 2026-03-07 | Pledge Levels: lista decimal con 🟢 + traducción; estado KS completo |
| v12 | 2026-03-07 | Pledge Levels: formato lista BBCode con descripción traducida |
| v11 | 2026-03-01 | Emojis y nuevos textos en los botones |
| v10 | 2026-03-01 | Icono `favicon.ico` + logo `dslogo22.png` en la interfaz |
| v09 | 2026-03-01 | Logo en barra de título y tareas |
| v08 | 2026-03-01 | Stretch Goals: frase construida con números extraídos |
| v07 | 2026-03-01 | Stretch Goals: fuerza literal "Stretch Goals" |
| v06 | 2026-03-01 | Botón "Leer fin de campaña" con estadísticas finales |
| v05 | 2026-02-27 | Recaudación con símbolo de moneda; días restantes en inglés |
| v04 | 2026-02-27 | Días restantes: soporte inglés ("X days left") |
| v03 | 2026-02-26 | Botón "Leer precampaña"; título y cuerpo específicos |
| v01 | 2026-02-26 | Versión inicial |