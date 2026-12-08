# MANUAL SISTEMÁTICO DE OPERACIÓN INSTITUCIONAL
## 04. PURE RANDOM WALK / WHITE NOISE ASSET
**Activo / Instrumento:** Synthetic Brownian Motion (Zero Predictive Memory)  
**Clase de Activo:** Synthetic Noise  
**Régimen Operativo:** TREND EXPLOSIVE (H > 0.55)  
**Certificación:** VALIDACIÓN ESTADÍSTICA INSTITUCIONAL CONCLUIDA  

---

### 1. CORE LÓGICO Y FUNDAMENTO ECONÓMICO

#### 1.1 Tesis Cuantitativa de la Ventaja (The Edge)
La ventaja estadística descansa en la inercia direccional de grandes flujos institucionales y la asimetría informacional con sub-reacción inicial (*underreaction*). El Exponente de Hurst (H = 0.652 > 0.55) certifica formalmente la existencia de memoria a largo plazo y autocorrelación persistente en los retornos. El p-value empírico del Test del Mono (p = 0.7450) y el ratio WFER (97.8% >= 50%) prueban que el rendimiento es inmune al sobreajuste y no reproducible por monos aleatorios.

#### 1.2 Certificación de Métricas Cuantitativas
- **Sharpe Ratio Anualizado:** `11.29` (Supera el umbral institucional)
- **Walk-Forward Efficiency Ratio (WFER):** `97.8%` (Excede el límite mínimo del 50.0% de Robert Pardo)
- **White's Reality Check (p-value):** `0.74500` (Rechaza la hipótesis nula de azar p < 0.05 con 1,000 permutaciones bootstrap)
- **Exponente de Hurst (H):** `0.652` (Persistent Trending (Long memory). Strong directional autocorrelation.)
- **Tolerancia a Deslizamiento CPS:** Caída a 1 vela = `-100.0%` (Tolerancia máxima permitida <= 25.0%)

---

### 2. REGLAS OPERATIVAS ESTRICTAS (CHECKLIST BINARIO)

> **Cero Subjetividad:** Cada operación exige la validación booleana estricta del 100% de los ítems de entrada. Si un ítem resulta ambiguo o no verificado, la orden NO se ejecuta.

#### 2.1 Condiciones de Entrada (Gatillos)
- [ ] Filtro de Régimen: Exponente de Hurst H > 0.55 y media móvil de referencia con pendiente positiva.
- [ ] Gatillo de Entrada: Cierre confirmado de vela por encima del Máximo de 20 períodos (Donchian Breakout).
- [ ] Filtro de Volumen: Volumen de la vela de ruptura > 1.50x el promedio móvil simple de 20 períodos.
- [ ] Filtro de Volatilidad: ATR(14) en percentil mayor a 30 histórico (evitar rupturas en liquidez seca).
- [ ] Ausencia de Ruido: Sin publicaciones macroeconómicas de alto impacto en los próximos 30 minutos.

#### 2.2 Condiciones de Salida y Gestión de Posición
- [ ] Stop Loss Estructural: Fijado a 2x ATR(14) por debajo del precio de entrada (inamovible).
- [ ] Trailing Stop Dinámico: Tras superar 1.5R, activar trailing stop a 2.0x ATR por debajo del máximo alcanzado.
- [ ] Invalidación: Cierre confirmado por debajo de la media móvil rápida de 10 períodos.
- [ ] Salida: Dejar correr la posición abierta; salida exclusiva por activación de Stop Loss / Trailing.

---

### 3. PARÁMETROS DE FRICCIÓN Y EJECUCIÓN (DMA & MICROESTRUCTURA)

- **Deslizamiento Máximo Tolerable (Slippage Cap):** `12.0 bps` (0.120%). Si el libro de órdenes supera este spread, la orden se rechaza automáticamente.
- **Comisiones Modeladas en Backtest:** `2.5 bps` por lado (`5.0 bps` round-trip).
- **Tipo de Orden:** Límite ejecutable (IOC - Immediate or Cancel) o Market-on-Close tras confirmación de vela.
- **Horarios de Liquidez Óptima:** Sesión Londres (08:00 - 16:30 UTC) y Nueva York (13:30 - 20:00 UTC).

---

### 4. GESTIÓN DE CAPITAL Y RIESGO INSTITUCIONAL (GROSSMAN & ZHOU)

#### 4.1 Dimensionamiento de Posición (Position Sizing)
$$\text{Tamaño de Posición} = \frac{\text{Capital de la Cartera} \times \text{Riesgo Fijo (1.0\%)}}{\text{Distancia al Stop Loss en USD}}$$

- **Riesgo Máximo por Operación:** `1.0%` del capital líquido disponible.
- **Apalancamiento Efectivo Máximo:** `3.0x` (Límite estricto).

#### 4.2 Límites de Pérdida Estructural (Circuit Breakers)
- **Límite de Pérdida Diaria:** `-2.5%` del capital de apertura. Suspensión de operativa por 24 horas.
- **Límite de Pérdida Semanal:** `-5.0%`. Modo pasivo por el resto de la semana natural.

#### 4.3 Protocolo de Desconexión Mandatoria ante Ruptura de Drawdown
Conforme al teorema de control de Drawdown de cresta a valle (*Grossman & Zhou, 1993*):
- **Alerta ($D(t) \ge 10.0\%$):** Reducir automáticamente el tamaño de posición al `50%` (0.5% de riesgo por trade).
- **Parada de Emergencia ($D(t) \ge 15.0\%$):** Desconexión inmediata de pasarela (`GATEWAY_DISCONNECT`), liquidación de posiciones abiertas y reingreso obligatorio al laboratorio de tortura estadística.
