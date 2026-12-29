"""
forex_currencies.py - Fundamentacion academica curada para Divisas (Forex).
"""

FICHAS_FOREX = {
    "DEFAULT": {
        "clase": "Forex (Divisas)",
        "referencia": (
            "Koijen, Moskowitz, Pedersen & Vrugt (2018), Journal of Financial Economics — 'Carry' (multi-activo: requiere diferenciales de tasas/yields); "
            "Menkhoff, Sarno, Schmeling & Schrimpf (2012), Journal of Financial Economics — 'Currency Momentum Strategies' (momentum cross-sectional, distinto del carry)"
        ),
        "hipotesis_economica": "Alinearse con flujos macroeconómicos de divisas impulsados por divergencias de política monetaria y ciclos de tasas reales.",
        "fundamento": "La literatura documenta tanto primas cross-sectional de momentum en cestas de divisas (Menkhoff et al., 2012) como primas de carry multi-activo (Koijen et al., 2018); sobre un único cruce OHLCV solo puede evaluarse persistencia direccional de serie temporal.",
        "persistencia": "Los giros bruscos ante anuncios macroeconómicos y el sobreapalancamiento habitual expulsa a operadores sin control de riesgo.",
        "condicion_apagado": "Pausar señales en períodos de compresión de rango o cuando el spread/swap exceda la tolerancia BEST calculada."
    }
}
