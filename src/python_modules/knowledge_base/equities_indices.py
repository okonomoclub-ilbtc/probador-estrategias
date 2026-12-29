"""
equities_indices.py - Fundamentacion academica curada para Indices Bursatiles y Acciones/ETFs.
"""

FICHAS_EQUITIES = {
    "DEFAULT": {
        "clase": "Índices Bursátiles y Acciones / ETFs",
        "referencia": (
            "Lo & MacKinlay (1990), Review of Financial Studies (lead-lag cross-autocorrelation y sobrerreacción en carteras contrarian); "
            "Lehmann (1990), Quarterly Journal of Economics; Jegadeesh & Titman (1993), Journal of Finance"
        ),
        "hipotesis_economica": "Proveer liquidez en sobrerreacciones bajistas de corto plazo dentro de tendencias alcistas primarias, o capturar momentum intermedio respaldado por flujos institucionales.",
        "fundamento": "Las ventas forzadas por cobertura y rebalanceos institucionales generan desequilibrios transitorios de precios a 1–5 días, mientras que la acumulación gradual crea momentum de 3 a 12 meses.",
        "persistencia": "Comprar exactamente en sesiones de caída brusca y titulares adversos resulta incómodo, lo que frena la saturación masiva del patrón.",
        "condicion_apagado": "Desactivar compras de retroceso si el índice pierde su tendencia alcista secular (ej. SMA 200) o entra en régimen de alta volatilidad sistémica."
    }
}
