"""
crypto_assets.py - Fundamentacion academica curada para Criptomonedas.
"""

FICHAS_CRIPTO = {
    "DEFAULT": {
        "clase": "Criptomonedas",
        "referencia": "Liu & Tsyvinski (2021), Review of Financial Studies — 'Risks and Returns of Cryptocurrency'; Liu, Tsyvinski & Wu (2022), Journal of Finance",
        "hipotesis_economica": "Capturar ciclos de momentum y derrame de liquidez impulsados por flujos de adopción y atención del mercado, permaneciendo fuera durante fases de contracción.",
        "fundamento": "La investigación empírica en activos digitales demuestra persistencia direccional en horizontes semanales y ausencia de reversión fiable en altcoins cuando el activo líder pierde tendencia.",
        "persistencia": "La volatilidad extrema y los retrocesos profundos expulsan a participantes sin reglas objetivas de apagado, preservando la prima para sistemas disciplinados.",
        "condicion_apagado": "Suspender exposición larga cuando Bitcoin o el activo operado pierde su estructura tendencial primaria o cuando los costes de ejecución superan el umbral BEST."
    },
    "BTC": {
        "clase": "Criptomonedas (Activo Líder · Bitcoin)",
        "referencia": (
            "Liu & Tsyvinski (2021), Review of Financial Studies; "
            "Detzel, Liu, Strauss, Zhou & Zhu (2021), Financial Management — 'Learning and predictability via technical analysis: Evidence from bitcoin and stocks with hard-to-value fundamentals'; "
            "Borgards (2021), North American Journal of Economics and Finance"
        ),
        "hipotesis_economica": "Explotar la persistencia de flujos institucionales y ciclos de halving/liquidez global en el activo con mayor profundidad del ecosistema.",
        "fundamento": "Bitcoin actúa como factor común principal del mercado cripto; sus rupturas sostenidas con estructura alcista presentan colas derechas positivas documentadas.",
        "persistencia": "Los períodos prolongados de consolidación lateral y correcciones del 25%–35% generan abandono psicológico en operadores discrecionales.",
        "condicion_apagado": "Apagar entradas tendenciales al perder la media estructural de medio plazo o ante contracción severa de liquidez."
    }
}
