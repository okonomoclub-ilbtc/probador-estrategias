"""
structural_families.py - Catalogo Academico de las 8 Categorias del Compendio.
Principio de honestidad estadistica: no fuerza una clasificacion si las metricas son ambiguas.
"""

CATALOGO_FAMILIAS_8 = {
    "CONTINUIDAD_MOMENTUM": {
        "nombre_familia": "1. Momentum y Continuidad Direccional (TSMOM / Channel Breakout)",
        "explicacion_conducta": "La serie presenta persistencia direccional coherente (Hurst > 0.56, autocorrelación 1d > -0.01 y 5d > 0.015). Los impulsos tienden a extenderse por difusión lenta de información y flujos institucionales.",
        "referencias_familia": (
            "Moskowitz, Ooi & Pedersen (2012), Journal of Financial Economics; "
            "Brock, Lakonishok & LeBaron (1992), Journal of Finance; "
            "George & Hwang (2004), Journal of Finance ('52-Week High')."
        ),
        "camino_exploracion": (
            "Explora reglas de seguimiento de retorno acumulado en N sesiones, rupturas de máximos móviles desplazados (Donchian/rangos) "
            "o continuidad multi-horizonte, acompañadas de salidas dinámicas por pérdida de estructura (evita operar contra el impulso)."
        ),
        "advertencia_riesgo": "Baja tasa de acierto habitual (35%–45%) y múltiples rupturas falsas en rangos laterales antes de capturar una tendencia de cola derecha."
    },
    "REVERSION_LIQUIDEZ": {
        "nombre_familia": "2. Reversión a la Media y Provisión de Liquidez (Short-Term Reversal / Pullbacks)",
        "explicacion_conducta": "La serie exhibe antipersistencia estructural (Hurst < 0.45 y autocorrelación 1d < -0.03). Las ventas forzadas o desequilibrios temporales de inmediatez tienden a corregirse.",
        "referencias_familia": (
            "Jegadeesh (1990), Journal of Finance; Nagel (2012), Review of Financial Studies ('Evaporating Liquidity'); "
            "Avramov, Chordia & Goyal (2006), Journal of Finance; Coval & Stafford (2007), Journal of Financial Economics; "
            "Klößner, Becker & Friedmann (2012), Journal of Banking & Finance ('Modeling and measuring intraday overreaction of stock prices')."
        ),
        "camino_exploracion": (
            "Explora reglas de retroceso agudo de corto plazo (Z-Score negativo, rachas bajistas consecutivas o cierres en extremos bajos) "
            "preferiblemente condicionadas a una estructura mayor favorable, con salida rápida al normalizarse el precio."
        ),
        "advertencia_riesgo": "Alta sensibilidad a comisiones/spread y riesgo de selección adversa si la caída responde a deterioro fundamental permanente."
    },
    "ACCION_PRECIO_RANGOS": {
        "nombre_familia": "4. Acción del Precio Pura y Estructura de Velas/Rangos (Inside Bars / IBS / Stop Cascades)",
        "explicacion_conducta": "El activo alterna compresiones de rango con activaciones de órdenes stop en niveles clave antes de definir dirección.",
        "referencias_familia": (
            "Crabel (1990), Day Trading with Short Term Price Patterns; "
            "Osler (2005), Journal of International Money and Finance ('Stop-loss orders and price cascades in currency markets' — "
            "específico de FX y continuación por cascadas de stop-loss, no reversión Turtle Soup)."
        ),
        "camino_exploracion": (
            "Explora rupturas tras contracción de rango (Inside Bars / NR7), posición de cierre en el rango diario (IBS) "
            "o dinámicas de barrido y confirmación tras ruptura de mínimos/máximos previos sin depender de osciladores retardados."
        ),
        "advertencia_riesgo": "Alta rotación y exposición a cascadas rápidas de stop-loss (Osler, 2005) si no se acota el riesgo por barra."
    },
    "REGIMENES_VOLATILIDAD": {
        "nombre_familia": "5. Regímenes y Expansión de Volatilidad (Volatility Squeeze / ATR Breakout / Vol-Managed)",
        "explicacion_conducta": "La serie muestra agrupamiento medido de volatilidad (autocorrelación positiva significativa en |r|), donde fases de compresión suelen preceder expansiones.",
        "referencias_familia": (
            "Engle (1982), Econometrica; Bollerslev (1986), Journal of Econometrics; "
            "Moreira & Muir (2017), Journal of Finance ('Volatility-Managed Portfolios' — dimensionamiento inverso a la volatilidad); "
            "Barroso & Santa-Clara (2015), Journal of Financial Economics ('Momentum has its moments' — gestión de riesgo por volatilidad)."
        ),
        "camino_exploracion": (
            "Explora entradas tras compresión de desviación estándar en percentiles bajos, rupturas por expansión de Rango Verdadero (ATR) "
            "o escalado inverso a la volatilidad realizada para evitar colapsos en pánico."
        ),
        "advertencia_riesgo": "Las compresiones indican cuándo puede haber expansión pero no garantizan la dirección inicial (riesgo de head-fakes)."
    },
    "ESTACIONALIDAD_Y_GAPS": {
        "nombre_familia": "3 y 6. Estacionalidad de Calendario y Microestructura Apertura–Cierre (TOM / Overnight / Intraday)",
        "explicacion_conducta": "El activo presenta flujos institucionales recurrentes ligados a ventanas de calendario (fin de mes, día de la semana) o subastas de apertura y cierre.",
        "referencias_familia": (
            "French (1980), Journal of Financial Economics; "
            "Caporale & Plastun (2019), Finance Research Letters (efecto lunes observado únicamente en Bitcoin y no robusto frente a eficiencia); "
            "Lakonishok & Smidt (1988), Review of Financial Studies; McConnell & Xu (2008), Financial Analysts Journal; "
            "Lou, Polk & Skouras (2019), Journal of Financial Economics (overnight vs intradía); "
            "Gao, Han, Li & Zhou (2018), Journal of Financial Economics (momentum intradía: primera media hora predice la última en ETFs de índices)."
        ),
        "camino_exploracion": (
            "Explora ventanas puras de calendario (ej. cambio de mes o día específico de la semana en mercados 24/7), "
            "deriva nocturna (cierre a apertura) o patrones intradía entre la primera y la última media hora de sesión."
        ),
        "advertencia_riesgo": "Bajo ratio señal/ruido diario y vulnerabilidad a eventos macroeconómicos sorpresivos dentro de la ventana fija."
    },
    "NO_CONCLUYENTE": {
        "nombre_familia": "Diagnóstico Neutral: Conducta Mixta / No Concluyente en esta Ventana",
        "explicacion_conducta": (
            "Las métricas medidas en In-Sample no muestran unanimidad fuerte hacia tendencia pura, reversión pura ni agrupamiento de volatilidad "
            "(Hurst en zona intermedia, autocorrelaciones débiles o contradictorias). Por rigor estadístico, el motor evita prescribir un único camino."
        ),
        "referencias_familia": (
            "Bailey, Borwein, López de Prado & Zhu (2014), Notices of the AMS; "
            "McLean & Pontiff (2016), Journal of Finance ('Does Academic Research Destroy Stock Return Predictability?')."
        ),
        "camino_exploracion": (
            "No fuerces reglas sobre ruido. Puedes explorar: (a) filtros de régimen de volatilidad (Categoría 5), "
            "(b) efectos de calendario/microestructura (Categorías 3 y 6), o (c) cambiar de temporalidad o activo."
        ),
        "advertencia_riesgo": "Forzar múltiples combinaciones sobre una serie sin sesgo claro produce sobreajuste artificial (data mining)."
    }
}

def clasificar_familia_aed(
    hurst: float,
    ac_1: float,
    ac_5: float,
    skew: float = 0.0,
    vol_anual: float = 20.0,
    ac_abs_1: float = 0.0,
) -> dict:
    # Criterio estricto: solo clasifica tendencia o reversion cuando Hurst y autocorrelacion son coherentes entre si
    import math
    if not all(math.isfinite(float(x)) for x in (hurst, ac_1, ac_5, skew, vol_anual, ac_abs_1)):
        clave = "NO_CONCLUYENTE"
    else:
        contradiccion_dir = (hurst > 0.56 and ac_1 < -0.02) or (hurst < 0.45 and ac_1 > 0.02)
        if hurst > 0.56 and (ac_1 > -0.01 and ac_5 > 0.015):
            clave = "CONTINUIDAD_MOMENTUM"
        elif hurst < 0.45 and ac_1 < -0.03:
            clave = "REVERSION_LIQUIDEZ"
        elif (not contradiccion_dir) and ac_abs_1 > 0.15:
            clave = "REGIMENES_VOLATILIDAD"
        else:
            # Si Hurst, autocorrelacion y clustering de volatilidad no son univocos, no inventar veredicto
            clave = "NO_CONCLUYENTE"

    res = CATALOGO_FAMILIAS_8[clave].copy()
    res["codigo_familia"] = clave
    return res
