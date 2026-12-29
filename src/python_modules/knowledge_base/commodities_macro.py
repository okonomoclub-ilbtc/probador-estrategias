"""
commodities_macro.py - Fundamentacion academica curada para Commodities y Futuros Macro.
"""

FICHAS_COMMODITIES = {
    "DEFAULT": {
        "clase": "Commodities y Futuros Macro",
        "referencia": (
            "Moskowitz, Ooi & Pedersen (2012), Journal of Financial Economics — 'Time Series Momentum'; "
            "Erb & Harvey (2006), Financial Analysts Journal — 'The Strategic and Tactical Value of Commodity Futures' (roll return y rebalanceo de cartera)"
        ),
        "hipotesis_economica": "Capturar tendencias macroeconómicas sostenidas originadas por choques de oferta física y coberturas comerciales escalonadas.",
        "fundamento": "El time-series momentum en futuros (Moskowitz et al., 2012) refleja coberturas graduales y ajustes lentos de oferta; Erb & Harvey (2006) destacan que en el contrato individual promedio el exceso de retorno pasivo es cercano a cero, dependiendo de la estructura de curva (roll return) y del rebalanceo.",
        "persistencia": "La baja tasa de acierto en mercados en rango exige disciplina estricta para asumir múltiples pérdidas pequeñas hasta capturar un movimiento prolongado.",
        "condicion_apagado": "Reducir o pausar exposición cuando el rango verdadero (ATR) se comprime por debajo de su régimen histórico o falla la ruptura estructural."
    }
}
