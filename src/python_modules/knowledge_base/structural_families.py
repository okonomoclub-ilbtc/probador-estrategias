"""
structural_families.py - Mapeo coherente de conducta estadistica AED a familias estructurales plausibles (sin parametros prefijados).
"""

FAMILIAS_ESTRUCTURALES = {
    "CONTINUIDAD": {
        "nombre_familia": "Continuidad Direccional / Momentum Estructural",
        "explicacion_conducta": "El activo muestra persistencia estadística en sus impulsos (Hurst > 0.54 y autocorrelación positiva sostenida). Los movimientos tienden a extenderse en lugar de revertir de inmediato.",
        "camino_exploracion": (
            "Explora reglas de seguimiento de tendencia o ruptura de rangos multi-sesión únicamente a favor de la estructura macro del activo, "
            "acompañadas de salidas dinámicas por pérdida de soporte (evita entrar contra el impulso principal)."
        ),
        "advertencia_riesgo": "Este tipo de dinámica suele tener tasas de acierto moderadas (35%–45%) y requiere soportar varias pérdidas pequeñas hasta capturar un tramo tendencial largo."
    },
    "REVERSION": {
        "nombre_familia": "Reversión a la Media por Provisión de Liquidez",
        "explicacion_conducta": "El activo exhibe antipersistencia estructural (Hurst < 0.47 o autocorrelación negativa a corto plazo). Las caídas o subidas abruptas tienden a corregirse hacia el equilibrio.",
        "camino_exploracion": (
            "Explora reglas de retroceso agudo dentro de una tendencia primaria favorable (ej. exigir estructura alcista de fondo antes de comprar debilidad), "
            "con salidas rápidas tan pronto el precio recupere su equilibrio de corto plazo."
        ),
        "advertencia_riesgo": "Operar reversión sin un filtro estructural de tendencia mayor expone la cuenta a caídas continuas durante cambios de régimen o crisis."
    },
    "FADE": {
        "nombre_familia": "Fade / Agotamiento de Sobrerreacción Inicial",
        "explicacion_conducta": "El activo presenta alta volatilidad con asimetría marcada o extensiones extremas que tienden a agotarse cuando falta continuidad institucional.",
        "camino_exploracion": (
            "Explora reglas que filtren extensiones extremas tras jornadas de expansión desproporcionada, exigiendo confirmación de rechazo antes de plantear un retorno al rango previo."
        ),
        "advertencia_riesgo": "Requiere control estricto de pérdidas máximas por operación, ya que un movimiento impulsado por noticias fundamentales puede no frenar."
    },
    "RUIDO": {
        "nombre_familia": "Equilibrio Estocástico / Régimen Mixto",
        "explicacion_conducta": "La serie se comporta cerca de un paseo aleatorio en esta temporalidad (Hurst ≈ 0.50), alternando rangos y tendencias sin sesgo direccional incondicional.",
        "camino_exploracion": (
            "Evita forzar reglas simples sobre toda la serie. Si realizas tu reintento fundamentado, filtra estrictamente por regímenes de compresión/expansión de volatilidad "
            "o evalúa otra temporalidad u otro activo con mayor persistencia."
        ),
        "advertencia_riesgo": "Insistir en optimizar reglas sobre series sin ineficiencia estructural es la causa principal de sobreajuste (data mining)."
    }
}

def clasificar_familia_aed(hurst: float, ac_1: float, ac_5: float, skew: float = 0.0) -> dict:
    if hurst < 0.475 or ac_1 < -0.045:
        clave = "REVERSION"
    elif hurst > 0.545 and (ac_1 > 0.0 or ac_5 > 0.03):
        clave = "CONTINUIDAD"
    elif abs(skew) > 0.85 and ac_1 < -0.02:
        clave = "FADE"
    else:
        clave = "RUIDO"
    res = FAMILIAS_ESTRUCTURALES[clave].copy()
    res["codigo_familia"] = clave
    return res
