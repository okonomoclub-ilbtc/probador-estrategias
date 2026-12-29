"""
knowledge_base/__init__.py - Orquestador modular de fundamentacion academica y familias estructurales.
"""
from .crypto_assets import FICHAS_CRIPTO
from .equities_indices import FICHAS_EQUITIES
from .commodities_macro import FICHAS_COMMODITIES
from .forex_currencies import FICHAS_FOREX
from .structural_families import clasificar_familia_aed

def construir_ficha_investigacion(symbol: str, asset_class: str, hurst: float, ac_1: float, ac_5: float, skew: float = 0.0) -> dict:
    ac = str(asset_class).lower()
    sym = str(symbol).upper()

    if "cripto" in ac:
        ficha_base = FICHAS_CRIPTO["BTC"] if "BTC" in sym else FICHAS_CRIPTO["DEFAULT"]
    elif "commodit" in ac or "oro" in ac or "futuro" in ac:
        ficha_base = FICHAS_COMMODITIES["DEFAULT"]
    elif "forex" in ac or "divisa" in ac:
        ficha_base = FICHAS_FOREX["DEFAULT"]
    else:
        ficha_base = FICHAS_EQUITIES["DEFAULT"]

    familia = clasificar_familia_aed(hurst=hurst, ac_1=ac_1, ac_5=ac_5, skew=skew)
    resultado = ficha_base.copy()
    resultado.update(familia)

    # Coherencia dinamica: si el activo muestra antipersistencia (REVERSION) en esta ventana, alinear hipotesis y fundamento
    if familia["codigo_familia"] == "REVERSION":
        resultado["hipotesis_economica"] = (
            "Proveer liquidez en retrocesos agudos de corto plazo dentro de una estructura macro favorable, "
            "capturando la normalización tras ventas forzadas o sobrerreacciones transitorias."
        )
        if "commodit" in ac or "forex" in ac:
            resultado["fundamento"] = (
                "Aunque en horizontes largos predominan ciclos macro, en ventanas de corto plazo el activo exhibe "
                "reversión tras excesos de inventario y cobertura (Erb & Harvey 2006; Szymanowska et al. 2014)."
            )

    resultado["symbol"] = symbol
    resultado["hurst_observado"] = round(float(hurst), 3)
    return resultado
