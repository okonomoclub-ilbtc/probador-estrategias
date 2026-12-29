"""
knowledge_base/__init__.py - Orquestador modular de fundamentacion academica (8 categorias del compendio).
"""
import math
import re
from .crypto_assets import FICHAS_CRIPTO
from .equities_indices import FICHAS_EQUITIES
from .commodities_macro import FICHAS_COMMODITIES
from .forex_currencies import FICHAS_FOREX
from .structural_families import clasificar_familia_aed, CATALOGO_FAMILIAS_8

def construir_ficha_investigacion(
    symbol: str,
    asset_class: str,
    hurst: float,
    ac_1: float,
    ac_5: float,
    skew: float = 0.0,
    vol_anual: float = 20.0,
    ac_abs_1: float = 0.0,
) -> dict:
    ac = str(asset_class).lower()
    sym = str(symbol).upper()

    if "cripto" in ac or "crypto" in ac:
        ficha_base = FICHAS_CRIPTO["BTC"] if "BTC" in sym else FICHAS_CRIPTO["DEFAULT"]
    elif "commodit" in ac or "gold" in ac or "oil" in ac or "futuro" in ac or re.search(r"\boro\b", ac):
        ficha_base = FICHAS_COMMODITIES["DEFAULT"]
    elif "forex" in ac or "divisa" in ac or re.search(r"\bfx\b", ac) or "currenc" in ac:
        ficha_base = FICHAS_FOREX["DEFAULT"]
    else:
        ficha_base = FICHAS_EQUITIES["DEFAULT"]

    familia = clasificar_familia_aed(
        hurst=hurst,
        ac_1=ac_1,
        ac_5=ac_5,
        skew=skew,
        vol_anual=vol_anual,
        ac_abs_1=ac_abs_1,
    )
    resultado = ficha_base.copy()
    resultado.update(familia)

    # Combinar referencias especificas del activo con las referencias de la familia estructural
    ref_activo = ficha_base.get("referencia", "")
    ref_fam = familia.get("referencias_familia", "")
    if familia["codigo_familia"] == "NO_CONCLUYENTE":
        resultado["referencia"] = ref_fam
        resultado["hipotesis_economica"] = (
            "Las métricas estadísticas del activo en este tramo son mixtas o no concluyentes; antes de asumir tendencia "
            "o reversión pura, conviene aislar regímenes específicos de volatilidad o ventanas institucionales de calendario."
        )
        resultado["fundamento"] = (
            "En la muestra In-Sample evaluada, el exponente de escalamiento tipo Hurst, las autocorrelaciones direccionales "
            "y el agrupamiento de volatilidad no apuntan de forma unívoca a una sola familia estructural."
        )
        resultado["condicion_apagado"] = (
            "Evitar desplegar reglas direccionales simples o sobre-optimizar parámetros sobre ruido hasta confirmar "
            "un régimen estadísticamente diferenciable en otra ventana o temporalidad."
        )
    elif familia["codigo_familia"] == "REVERSION_LIQUIDEZ":
        resultado["referencia"] = f"{ref_activo} | {ref_fam}" if ref_activo else ref_fam
        resultado["hipotesis_economica"] = (
            "Proveer liquidez en retrocesos agudos de corto plazo dentro de una estructura macro favorable, "
            "capturando la normalización tras ventas forzadas o sobrerreacciones transitorias."
        )
    elif familia["codigo_familia"] == "CONTINUIDAD_MOMENTUM":
        resultado["referencia"] = f"{ref_activo} | {ref_fam}" if ref_activo else ref_fam
        resultado["hipotesis_economica"] = (
            "Capturar la persistencia direccional de impulsos respaldados por difusión gradual de información y flujos sostenidos, "
            "gestionando salidas dinámicas cuando se pierde la estructura."
        )
    elif familia["codigo_familia"] == "REGIMENES_VOLATILIDAD":
        resultado["referencia"] = f"{ref_activo} | {ref_fam}" if ref_activo else ref_fam
        resultado["hipotesis_economica"] = (
            "Adaptar la exposición y las entradas a los cambios de régimen de volatilidad detectados mediante agrupamiento en |r|."
        )
    else:
        resultado["referencia"] = f"{ref_activo} | {ref_fam}" if ref_activo else ref_fam

    resultado["symbol"] = symbol
    resultado["hurst_observado"] = round(float(hurst), 3) if math.isfinite(float(hurst)) else None
    return resultado
