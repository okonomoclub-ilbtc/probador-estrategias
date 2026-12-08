/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import { ScientificPaper } from './types';

export const SCIENTIFIC_PAPERS: ScientificPaper[] = [
  {
    id: 'pardo_2008',
    citation: 'Pardo, R. (2008). The Evaluation and Optimization of Trading Strategies (2nd ed.). John Wiley & Sons.',
    authors: 'Robert Pardo',
    year: 2008,
    title: 'The Evaluation and Optimization of Trading Strategies: Walk-Forward Analysis and Out-of-Sample Verification',
    journal: 'Wiley Trading Series',
    doi: '10.1002/9781119196969',
    pipelinePhase: 'FASE 1',
    moduleAttached: 'Módulos 1 y 2: Backtesting Split & Walk-Forward Efficiency (WFER)',
    mathematicalFormula: 'WFER = \\frac{\\text{CAGR}_{\\text{OOS}}}{\\text{CAGR}_{\\text{IS}}} = \\frac{\\mu_{\\text{OOS}} \\cdot 252}{\\mu_{\\text{IS}} \\cdot 252} \\ge 0.50',
    institutionalThreshold: 'WFER >= 50% (Si WFER < 50%, el sistema se clasifica como inadaptable y sobreajustado)',
    methodologicalCritique: 'Demuestra que la optimización lineal estática genera invariablemente curvas irreales de sobreajuste. Establece el protocolo obligatorio de ventanas deslizantes (Rolling/Anchored) y el ratio WFER para medir si el Alfa sobrevive a datos no vistos.'
  },
  {
    id: 'lopez_de_prado_2014',
    citation: 'López de Prado, M. (2014). The Deflated Sharpe Ratio: Correcting for Selection Bias and Backtest Overfitting. Journal of Financial Data Science / SSRN.',
    authors: 'Marcos López de Prado',
    year: 2014,
    title: 'The Deflated Sharpe Ratio: Correcting for Selection Bias, Non-Normality and Backtest Overfitting',
    journal: 'Journal of Portfolio Management, 40(5), 94-107',
    doi: '10.3905/jpm.2014.40.5.094',
    pipelinePhase: 'FASE 1',
    moduleAttached: 'Módulo 3: Matrices de Estabilidad Paramétrica & Deflación de Sharpe',
    mathematicalFormula: 'DSR = \\text{PSR}\\left( \\widehat{SR}_0 \\right) = \\Phi\\left( \\frac{(\\widehat{SR} - \\widehat{SR}_0)\\sqrt{T-1}}{\\sqrt{1 - \\gamma_3 \\widehat{SR} + \\frac{\\gamma_4 - 1}{4}\\widehat{SR}^2}} \\right)',
    institutionalThreshold: 'Sensibilidad Paramétrica: Variación ±5% no debe destruir Profit Factor en >30% ni invertir el signo de Sharpe.',
    methodologicalCritique: 'Prueba matemáticamente que probar N combinaciones de parámetros garantiza encontrar un Sharpe alto por azar puro. El ratio de Sharpe observado debe ser desinflado (Deflated Sharpe Ratio) teniendo en cuenta la asimetría (skewness γ3) y la curtosis (γ4).'
  },
  {
    id: 'lopez_de_prado_2018',
    citation: 'López de Prado, M. (2018). Advances in Financial Machine Learning. John Wiley & Sons.',
    authors: 'Marcos López de Prado',
    year: 2018,
    title: 'Advances in Financial Machine Learning: Combinatorial Purged Cross-Validation (CPCV), Purging and Embargo (Chapters 7 & 12)',
    journal: 'Wiley Finance',
    doi: '10.1002/9781119482109',
    pipelinePhase: 'FASE 2',
    moduleAttached: 'Módulo CPCV: Combinatorial Purged Cross-Validation con Purging y Embargo',
    mathematicalFormula: '\\Lambda = \\binom{N}{k}, \\quad \\text{Purge}(\\tau) = [t_{s} - h, t_{s}], \\quad \\text{Embargo}(\\tau) = [t_{e}, t_{e} + \\delta]',
    institutionalThreshold: '>75% de las trayectorias combinatorias OOS deben retener Sharpe Ratio positivo.',
    methodologicalCritique: 'La validación cruzada estándar de k-folds destruye la estructura temporal y sufre de fuga de información (leakage). CPCV simula múltiples trayectorias históricas alternativas purgando solapamientos de etiquetas y aplicando un embargo posterior.'
  },
  {
    id: 'aronson_2006',
    citation: 'Aronson, D. (2006). Evidence-Based Technical Analysis: Applying the Scientific Method and Statistical Inference to Trading Signals. John Wiley & Sons.',
    authors: 'David Aronson',
    year: 2006,
    title: 'Evidence-Based Technical Analysis: White\'s Reality Check and Monte Carlo Permutation Testing',
    journal: 'Wiley Trading',
    doi: '10.1002/9781118268391',
    pipelinePhase: 'FASE 1',
    moduleAttached: 'Módulo 4: Test del Mono (Permutation Bootstrap & White\'s Reality Check)',
    mathematicalFormula: 'p\\text{-value} = \\frac{1}{B} \\sum_{b=1}^{B} \\mathbb{I}\\left( SR^{(b)}_{\\text{shuffled}} \\ge SR_{\\text{observed}} \\right) < 0.05',
    institutionalThreshold: 'p-value < 0.05 para rechazar la hipótesis nula de habilidad nula (Alpha = 0).',
    methodologicalCritique: 'Establece el método científico formal contra la ilusión cognitiva del análisis técnico discrecional. Al desordenar aleatoriamente los retornos 1,000 veces, se demuestra si el rendimiento es fruto de la habilidad predictiva o de una casualidad estadística.'
  },
  {
    id: 'grossman_zhou_1993',
    citation: 'Grossman, S. J., & Zhou, Z. (1993). Optimal Investment Strategies for Controlling Drawdowns. Mathematical Finance, 3(3), 241-276.',
    authors: 'Sanford J. Grossman, Zhongquan Zhou',
    year: 1993,
    title: 'Optimal Investment Strategies for Controlling Drawdowns under Peak-to-Trough Constraints',
    journal: 'Mathematical Finance',
    doi: '10.1111/j.1467-9965.1993.tb00087.x',
    pipelinePhase: 'FASE 1',
    moduleAttached: 'Módulo 5: Desgaste del Edge y Control Estricto de Max Drawdown Asintótico',
    mathematicalFormula: 'D(t) = 1 - \\frac{W(t)}{\\max_{0 \\le s \\le t} W(s)} \\le D_{\\max}, \\quad \\lim_{\\text{friction} \\to \\infty} SR(t) \\to -\\infty',
    institutionalThreshold: 'Tolerancia a deslizamiento: Retención de Sharpe > 60% ante 8 bps de slippage stocástico.',
    methodologicalCritique: 'Formaliza matemáticamente que los límites de drawdown de cresta a valle condicionan la supervivencia del fondo institucional. Si el modelo se quiebra bajo un estrés de fricción y colas anchas, el sistema no es invertible.'
  },
  {
    id: 'johnson_2010',
    citation: 'Johnson, B. (2010). Algorithmic Trading and DMA: An Introduction to Direct Access Trading Strategies. 4Myeloma Press.',
    authors: 'Barry Johnson',
    year: 2010,
    title: 'Algorithmic Trading and DMA: Microstructure, Slippage and Execution Latency Decay',
    journal: 'Institutional Trading Literature',
    doi: 'ISBN: 978-0-9563992-0-5',
    pipelinePhase: 'FASE 2',
    moduleAttached: 'Módulo CPS (Combinatorial Penalty Score): Latencia y Desgaste de Ejecución',
    mathematicalFormula: '\\Delta PF_{\\text{lag}=1} = \\frac{PF_0 - PF_1}{PF_0} \\le 0.25',
    institutionalThreshold: 'Degradación de Profit Factor con 1 vela de retraso debe ser < 25%.',
    methodologicalCritique: 'Expone que muchas estrategias que parecen rentables en backtest descansan en la hipótesis irreal de ejecución instantánea al precio de cierre. En microestructura real, un retraso de milisegundos o 1 vela destruye el Alfa de baja capacidad.'
  },
  {
    id: 'grech_mazur_2013',
    citation: 'Grech, D., & Mazur, Z. (2013). On the Selection of Trading Strategies Based on the Hurst Exponent. Physica A: Statistical Mechanics and its Applications, 392(10), 2470-2481.',
    authors: 'Dariusz Grech, Zygmunt Mazur',
    year: 2013,
    title: 'On the Selection of Trading Strategies Based on the Hurst Exponent and Fractal Memory',
    journal: 'Physica A: Statistical Mechanics and its Applications',
    doi: '10.1016/j.physa.2013.01.037',
    pipelinePhase: 'FASE 3',
    moduleAttached: 'Paso A: Medición del ADN Estocástico del Activo (Exponente de Hurst H)',
    mathematicalFormula: '\\mathbb{E}\\left[ \\frac{R(n)}{S(n)} \\right] = C \\cdot n^H, \\quad H = \\lim_{n \\to \\infty} \\frac{\\ln(R/S)}{\\ln(n)}',
    institutionalThreshold: 'H > 0.55: Tendencial | H < 0.45: Reversión a la Media | 0.45 <= H <= 0.55: Ruido Blanco (Defensive Cash)',
    methodologicalCritique: 'Demuestra la ineficacia de forzar una estrategia arbitraria sobre un activo cuyo régimen estocástico no coincide con su lógica. El cálculo del exponente de Hurst pre-clasifica la física fractal del mercado antes de comprometer capital.'
  },
  {
    id: 'bailey_lopez_de_prado_2012',
    citation: 'Bailey, D. H., & López de Prado, M. (2012). The Sharpe Ratio Efficient Frontier. Journal of Risk, 15(2), 13-44.',
    authors: 'David H. Bailey, Marcos López de Prado',
    year: 2012,
    title: 'The Sharpe Ratio Efficient Frontier and the Haircut Sharpe Ratio',
    journal: 'The Journal of Risk',
    doi: '10.21314/JOR.2012.247',
    pipelinePhase: 'FASE 2',
    moduleAttached: 'ANOVA de Regímenes & Descomposición Alfa vs Beta',
    mathematicalFormula: 'R_t = \\alpha + \\beta R_{m,t} + \\sum_{j} \\gamma_j \\cdot \\text{Regime}_j + \\epsilon_t',
    institutionalThreshold: 'Beta residual con mercado < 0.65 y F-stat ANOVA con retornos no correlacionados en Bear.',
    methodologicalCritique: 'Aísla si la rentabilidad reportada es Alfa puro o un subproducto pasivo del Beta del activo o de un ciclo alcista sostenido. Rechaza estrategias que se benefician exclusivamente del régimen alcista del índice general.'
  },
  {
    id: 'engle_granger_1987',
    citation: 'Engle, R. F., & Granger, C. W. (1987). Co-Integration and Error Correction: Representation, Estimation, and Testing. Econometrica, 55(2), 251-276.',
    authors: 'Robert F. Engle, Clive W. J. Granger (Premios Nobel)',
    year: 1987,
    title: 'Co-Integration and Error Correction: Representation, Estimation, and Testing',
    journal: 'Econometrica',
    doi: '10.2307/1913236',
    pipelinePhase: 'FASE 3',
    moduleAttached: 'Paso B: Cointegración de Spreads & Velocidad de Reversión Ornstein-Uhlenbeck',
    mathematicalFormula: 'dX_t = \\lambda (\\mu - X_t)dt + \\sigma dW_t, \\quad t_{1/2} = \\frac{\\ln(2)}{\\lambda}',
    institutionalThreshold: 'Enrutamiento a Z-Score ±1.8 con lookback adaptativo = 1.5 * t_{1/2}',
    methodologicalCritique: 'Fundamenta que el arbitraje estadístico de reversión a la media solo es riguroso si las series comparten un vector de cointegración estacionario. La calibración dinámica del lookback a la vida media (half-life) evita estimar ventanas arbitrarias.'
  }
];
