"""
forex_currencies.py - Fundamentacion academica curada para Divisas (Forex).
"""

FICHAS_FOREX = {
    "DEFAULT": {
        "clase": "Forex (Divisas)",
        "referencia": "Koijen, Moskowitz, Pedersen & Vrugt (2018), Journal of Financial Economics — 'Carry'; Menkhoff et al. (2012), Journal of Financial Economics",
        "hipotesis_economica": "Alinearse con flujos macroeconómicos de divisas impulsados por divergencias de política monetaria y ciclos de tasas reales.",
        "fundamento": "Los bancos centrales ajustan tipos de interés de forma gradual, creando movimientos direccionales persistentes en marcos diarios/4H cuando se filtra el ruido intradía.",
        "persistencia": "Los giros bruscos ante anuncios macroeconómicos y el sobreapalancamiento habitual expulsa a operadores sin control de riesgo.",
        "condicion_apagado": "Pausar señales en períodos de compresión de rango o cuando el spread/swap exceda la tolerancia BEST calculada."
    }
}
