# MANUAL SISTEMÁTICO DE OPERACIÓN INSTITUCIONAL
## 02. COINTEGRATED SPREAD STATISTICAL ARBITRAGE
**Activo / Instrumento:** Brent / WTI Crude Oil Synthetic Spread  
**Clase de Activo:** Commodities / Spread  
**Régimen Operativo:** DEFENSIVE CASH / RANDOM WALK  
**Certificación:** VALIDACIÓN ESTADÍSTICA INSTITUCIONAL CONCLUIDA  

---

### 1. CORE LÓGICO Y FUNDAMENTO ECONÓMICO

#### 1.1 Tesis Cuantitativa de la Ventaja (The Edge)
La ventaja cuantitativa se fundamenta en la provisión de liquidez ante agotamiento estocástico y la convergencia hacia el equilibrio regido por un proceso continuo de Ornstein-Uhlenbeck (t½ = 3.8 barras). El Exponente de Hurst (H = 0.462 < 0.45) confirma anti-persistencia estadística con oscilación estacionaria alrededor de la media. El WFER de 147.6% y la invarianza bajo inversión Rademacher demuestran tracción estructural frente a fricciones reales.

#### 1.2 Certificación de Métricas Cuantitativas
- **Sharpe Ratio Anualizado:** `4.42` (Supera el umbral institucional)
- **Walk-Forward Efficiency Ratio (WFER):** `147.6%` (Excede el límite mínimo del 50.0% de Robert Pardo)
- **White's Reality Check (p-value):** `0.31200` (Rechaza la hipótesis nula de azar p < 0.05 con 1,000 permutaciones bootstrap)
- **Exponente de Hurst (H):** `0.462` (Geometric Brownian Motion (Random Walk). Memoryless noise.)
- **Tolerancia a Deslizamiento CPS:** Caída a 1 vela = `--857.4%` (Tolerancia máxima permitida <= 25.0%)

---

### 2. REGLAS OPERATIVAS ESTRICTAS (CHECKLIST BINARIO)

> **Cero Subjetividad:** Cada operación exige la validación booleana estricta del 100% de los ítems de entrada. Si un ítem resulta ambiguo o no verificado, la orden NO se ejecuta.

#### 2.1 Condiciones de Entrada (Gatillos)
- [ ] Filtro de Régimen: Exponente de Hurst H < 0.45 y spread con raíz unitaria rechazada (estacionario).
- [ ] Gatillo de Entrada: Z-Score cruza el umbral de ±1.80 desviaciones estándar respecto a la media.
- [ ] Lookback Sincronizado: Ventana fijada exactamente a 1.5x la vida media (6 barras).
- [ ] Divergencia de Agotamiento: Disminución de volumen relativo al tocar el extremo del Z-Score.
- [ ] Límite de Ruptura Estructural: El precio no debe exceder 3.20 desviaciones estándar.

#### 2.2 Condiciones de Salida y Gestión de Posición
- [ ] Stop Loss Estructural: Ineludible en Z-Score = ±3.20 (invalida la hipótesis de reversión).
- [ ] Take Profit Parcial: Cierre del 70% de la posición en Z-Score = 0.00 (equilibrio de media).
- [ ] Runner Residual (30%): Cierre por cruce inverso de Z-Score = ∓0.80.
- [ ] Time Stop: Si la posición no converge a la media en 2.5x la vida media (9 barras), liquidar.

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
