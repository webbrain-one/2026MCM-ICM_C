

<h1 align="center">Detrás de las Puntuaciones del Salón de Baile:<br/>Reconstruyendo la Votación de los Fans y Diseñando Reglas Más Justas para DWTS</h1>

<p align="center">
  <img src="https://img.shields.io/badge/MCM/ICM-2026-blue?style=flat-square" alt="MCM/ICM 2026"/>
  <img src="https://img.shields.io/badge/Problem-C-orange?style=flat-square" alt="Problema C"/>
  <img src="https://img.shields.io/badge/Award-Finalist_(F)-brightgreen?style=flat-square" alt="Finalista"/>
  <img src="https://img.shields.io/badge/Team-2627351-purple?style=flat-square" alt="Equipo 2627351"/>
  <img src="https://img.shields.io/badge/School-Hunan_University-red?style=flat-square" alt="Universidad de Hunan"/>
</p>

<p align="center"><b>Problema C MCM/ICM 2026 | Premio Finalista (F) | Equipo 2627351 | Universidad de Hunan</b></p>

<p align="center">
  <img src="F_Award_2627351.png" width="480" alt="Certificado de Finalista 2026 MCM"/>
</p>

<p align="center">
  <a href="2627351_submitted_paper.pdf"><code>Artículo Completo (PDF)</code></a> |
  <a href="README.zh.md">README en chino</a>
</p>

---

## Tabla de Contenidos

- [Resumen](#abstract)
- [Flujo de Trabajo General](#overall-workflow)
- [Modelos Principales](#core-models)
  - [Modelo I: Inferencia de Voto de Fans (Tarea 1)](#model-i-fan-vote-inference-via-feasible-set-and-likelihood-models-task-1)
  - [Modelo II: Análisis Contrafactual (Tarea 2)](#model-ii-voting-mechanism-audit-via-counterfactual-analysis-task-2)
  - [Modelo III: Modelo de Efectos Mixtos (Tarea 3)](#model-iii-impact-of-pros-and-celebrity-characteristics-mixed-effects-model-task-3)
  - [Modelo IV: Regla MARS (Tarea 4)](#model-iv-proposed-weekly-voting-rule-mars-soft-disagreement-task-4)
- [Dependencias de las Tareas](#task-dependencies)
- [Reproducción](#reproduction)
- [Estructura del Repositorio](#repository-structure)
- [Mapeo Artículo-Código](#paper-to-code-mapping)
- [Notas de Reproducibilidad](#reproducibility-notes)
- [Epílogo](#后日谈)
- [Licencia](#license)

---

## Resumen

En la era del entretenimiento digital, los concursos de baile televisivos combinan la evaluación profesional con la participación del público, sin embargo, los totales de los votos de la audiencia suelen permanecer ocultos para los espectadores y competidores. Esta falta de transparencia dificulta comprender si las eliminaciones semanales reflejan la calidad de la danza, la popularidad, o ambas. Para abordar este problema, analizamos datos de competencia a nivel de temporada y de semana, y construimos un marco de modelado que infiere el apoyo oculto de los fans y evalúa cómo diferentes reglas de votación moldean los resultados.

- **Tarea 1**: Inferimos el apoyo oculto de los fans mediante una estrategia de dos partes. El **Modelo de Conjunto Factible** cuantifica la incertidumbre a través de restricciones de eliminación, y el **Modelo de Verosimilitud** produce reconstrucciones puntuales estables. El Modelo A es factible en el **96.6%** de las semanas y su punto representativo coincide con la eliminación observada en el **98.8%** de las semanas factibles, mientras que el Modelo B coincide con las eliminaciones observadas en el **97.7%** de las semanas. Una verificación predictiva una semana por adelantado sobre **213** semanas elegibles de eliminación simple produce tasas de acierto de **98.59%** para Porcentaje y **78.87%** para Rango. La incertidumbre es cuantificada y permanece no trivial, con un ancho promedio de intervalo de **0.1267** y una entropía normalizada media de **0.9344**.

- **Tarea 2**: Realizamos **simulaciones contrafactuales semanales** para comparar dos reglas de agregación comunes, **Rango** y **Porcentaje**. El Porcentaje muestra una alineación más fuerte con los fans, con un $`\rho_{\text{fan}}`$ promedio cercano a **0.78** frente a aproximadamente **0.70** bajo Rango. Las reglas discrepan en el **18.94%** de las semanas de análisis, y en esos conflictos el Porcentaje retiene empíricamente al competidor con mayor cuota de fans. Nos referimos a este mecanismo como **absorción de varianza**.

- **Tarea 3**: Ajustamos un **modelo de efectos mixtos** para separar las diferencias estables entre profesionales y competidores del ruido semana a semana. El ajuste dentro de la muestra alcanza un **RMSE de 0.6075** para jueces y **0.5740** para fans. El $`R^2`$ condicional permanece sustancialmente mayor que el $`R^2`$ marginal para ambos resultados, mostrando que los efectos aleatorios persistentes explican una varianza significativa más allá de las covariables observadas.

- **Tarea 4**: Introducimos **MARS-Soft+Disagreement**, un mecanismo revisado de eliminación semanal que añade protección limitada cuando el fuerte apoyo de los jueces entra en conflicto con un apoyo inferido de fans anormalmente bajo. La sintonización en temporadas tempranas selecciona $`\alpha=0.20`$, $`\beta=0.20`$, $`p=2`$. En temporadas retenidas, la regla logra un **RescueRate de 0.789** manteniendo una interrupción moderada con **ChangeRate de 0.385** y preservando una pequeña brecha de equilibrio con $`\Delta\rho=0.210`$. Con un **FII no trivial de 0.161**, los resultados sugieren una mejora en la equidad y transparencia sin eliminar el papel significativo de la participación de la audiencia.

**Palabras clave**: Inferencia de voto de fans, Simulación de eliminación, Comparación de reglas de votación, Efectos jerárquicos, Diseño orientado a la equidad

---

## Flujo de Trabajo General

<p align="center">
  <img src="paper/workflow_flowchart.png" width="520" alt="Flujo de Trabajo General"/>
</p>

> Limpieza de Datos → Modelo I (Inferencia de Voto de Fans) → Modelo II (Comparación de Reglas Contrafactuales) + Modelo III (Análisis de Efectos Mixtos) → Modelo IV (Diseño de Nueva Regla)

---

## Modelos Principales

### Modelo I: Inferencia de Voto de Fans mediante Modelos de Conjunto Factible y Verosimilitud (Tarea 1)

> **Objetivo**: Inferir la cuota semanal de votos de fans de cada competidor a partir de las puntuaciones disponibles de los jueces y los resultados de eliminación semanales.

<p align="center">
  <img src="paper/model_flowchart.png" width="580" alt="Diagrama de Flujo del Modelo Tarea 1"/>
</p>

**Marco de Dos Modelos**:
- **Modelo A (Conjunto Factible)**: Un modelo de intervalo basado en restricciones que define un conjunto factible de vectores de cuota de fans y produce estimaciones de intervalo mediante restricciones lineales.
- **Modelo B (Verosimilitud)**: Un modelo de estimación puntual basado en verosimilitud que aplica una verosimilitud Plackett–Luce para obtener estimaciones puntuales de cuota de fans.

**Ecuación Central**:

$$C_{i,s,t} = w \, j_{i,s,t} + (1-w) \, p_{i,s,t}$$

donde $`j_{i,s,t}`$ es la señal softmax de los jueces, $`p_{i,s,t}`$ es la cuota de votos de fans, y $`w`$ es el peso de mezcla.

| Métrica | Valor |
|--------|-------|
| Tasa de Factibilidad del Modelo A ($`FR_A`$) | 96.6% (255 / 264 semanas) |
| Validez del Punto Representativo del Modelo A ($`VR_A`$) | 98.8% (252 / 255 semanas) |
| Consistencia de Eliminación del Modelo B ($`EC_B`$) | 97.7% (258 / 264 semanas) |
| Ancho Promedio de Intervalo ($`\bar w`$) | 0.1267 |
| Entropía Normalizada Media ($`\tilde H`$) | 0.9344 |

**Verificación Predictiva una Semana por Adelante** (213 semanas elegibles de eliminación simple):

| Regla | Tasa de Acierto | Rango Promedio Predicho del Eliminado |
|------|----------|--------------------------------|
| Porcentaje | 98.59% | 1.0141 |
| Rango | 78.87% | 1.1737 |

**Código**: [`src/model_task1.py`](src/model_task1.py) | **Resultados**: [`results/task1/`](results/task1/) | **Figuras**: [`figures/task1/`](figures/task1/)

---

### Modelo II: Auditoría del Mecanismo de Votación mediante Análisis Contrafactual (Tarea 2)

> **Objetivo**: Comparar tres reglas de eliminación bajo el mismo conjunto de información y cuantificar diferencias sistemáticas y amplificación de fans.

<p align="center">
  <img src="paper/three_rules_pie.png" width="700" alt="Tres Reglas de Eliminación"/>
</p>

**Tres Reglas**:

| Regla | Puntuación Combinada | Decisión de Eliminación |
|------|----------------|----------------------|
| **Rango** | $`S^A_i = r_J(i) + r_F(i)`$ | Mínimo $`S^A_i`$ |
| **Porcentaje (50-50)** | $`S^B_i = \frac{1}{2}\frac{J_i}{\sum J_k} + \frac{1}{2}F_i`$ | Mínimo $`S^B_i`$ |
| **Salvamento de Jueces (Bottom2)** | Primero identificar los dos últimos bajo $`S^B_i`$ | Los jueces eligen quién se queda |

**Hallazgos Clave**:
- Coeficiente promedio de sesgo de fans del Porcentaje $`\rho_{\text{fan}} = 0.7770`$ (entrada $`F^P`$) / **0.7827** (entrada $`F^R`$), frente a **0.6998** / **0.6976** bajo Rango.
- Las reglas de Rango y Porcentaje producen eliminaciones diferentes en **50 de 264** semanas de análisis, lo que corresponde a una tasa de conflicto del **18.94%**.
- En cada semana de conflicto, la regla de Porcentaje retiene al competidor con mayor cuota de fans (**50 de 50** bajo ambas entradas).
- **Absorción de Varianza**: Los totales de los jueces suelen estar estrechamente agrupados, mientras que las cuotas de fans son mucho más desiguales. Dado que el método Porcentaje suma las dos cuotas directamente, incluso una brecha moderada en los votos de fans puede superar un déficit sustancial en las puntuaciones de los jueces e invertir quién es eliminado.

**Recomendaciones de Política**: (1) Retornar a la **agregación por Rango** para reducir la amplificación estructural de fans; (2) **Fortalecer la intervención de los jueces más allá de Bottom2** cuando sea necesario.

**Código**: [`src/model_task2.py`](src/model_task2.py) | **Resultados**: [`results/task2/`](results/task2/) | **Figuras**: [`figures/task2/`](figures/task2/)

---

### Modelo III: Impacto de las Características de Profesionales y Celebidades — Modelo de Efectos Mixtos (Tarea 3)

> **Objetivo**: Separar las diferencias estables entre profesionales y competidores del ruido semana a semana, comparando efectos sobre las puntuaciones de los jueces y sobre las cuotas de fans inferidas.

**Especificación del Modelo**:

$$y^J = \beta_0^J + \mathbf{x}^\top \boldsymbol{\beta}^J + \alpha_s + u_p + u_c + \varepsilon$$

$$y^F = \beta_0^F + \mathbf{x}^\top \boldsymbol{\beta}^F + \alpha_s + u_p + u_c + \varepsilon$$

donde $`u_p`$ es la intersección aleatoria del profesional, $`u_c`$ es la intersección aleatoria de la celebridad, y $`\alpha_s`$ es el efecto fijo de la temporada.

| Métrica | Jueces | Fans |
|--------|--------|------|
| RMSE | 0.6075 | 0.5740 |
| $`R^2_{\text{marg}}`$ | 0.2376 | 0.1324 |
| $`R^2_{\text{cond}}`$ | 0.6035 | 0.3202 |

**Hallazgos Clave**:
- $`R^2_{\text{cond}} \gg R^2_{\text{marg}}`$: Las diferencias persistentes entre profesionales y celebridades explican mucho más allá de las covariables observadas.
- Los efectos de los profesionales son más pronunciados para los jueces que para los fans, lo que sugiere que los profesionales influyen más fuertemente en las puntuaciones de los jueces que en la votación de los fans.
- La edad tiene un coeficiente negativo para ambos resultados. Algunas categorías industriales (p. ej., Modelo) son negativas para ambos, mientras que otras (p. ej., Atleta) difieren en dirección.

| Variable | Jueces: $`\hat\beta`$ [IC 95%] | Fans: $`\hat\beta`$ [IC 95%] |
|----------|-------------------------------|------------------------------|
| Edad (z) | −0.475 [−0.547, −0.402] | −0.254 [−0.318, −0.190] |
| Semana | −0.081 [−0.093, −0.068] | −0.122 [−0.139, −0.105] |
| Industria: Modelo | −0.543 [−0.927, −0.159] | −0.703 [−1.059, −0.346] |
| Industria: Atleta | −0.264 [−0.466, −0.061] | 0.008 [−0.170, 0.186] |

**Código**: [`src/model_task3.py`](src/model_task3.py) | **Resultados**: [`results/task3/`](results/task3/) | **Figuras**: [`figures/task3/`](figures/task3/)

---

### Modelo IV: Regla Semanal de Votación Propuesta — MARS-Soft+Disagreement (Tarea 4)

> **Objetivo**: Diseñar una regla de votación semanal que preserve la transparencia y estabilidad de la agregación por rango mientras aborda las discrepancias entre jueces y fans.

<p align="center">
  <img src="paper/Proposed_Weekly_Voting_Adjustment_Mechanism.png" width="700" alt="Vista General del Mecanismo MARS-Soft+Disagreement"/>
</p>

**Definición de la Regla**:

Puntuación base $`S^0_i = R_J(i) + R_F(i)`$, con un término de protección suave y con puerta:

$$q_i = \frac{R_J(i)-1}{n-1}, \quad g_i = \left(1 - \frac{q_i}{\alpha}\right)_+^{p}, \quad d_i = \frac{\max(0,\, R_F(i)-R_J(i))}{n-1}$$

$$S_i = S^{0}_i - \lambda_t \, g_i \, d_i, \quad \lambda_t = \beta n$$

Cuando un competidor no está en la fracción superior $`\alpha`$ según los jueces o cuando jueces y fans coinciden ($`R_F(i) \le R_J(i)`$), el bono desaparece y la regla se reduce a la línea base de suma de rangos.

**Métricas de Evaluación**:
- **RescueRate**: Fracción de competidores eliminados por la línea base que están en el top-3 de los jueces pero no son eliminados por MARS.
- **Brecha de equilibrio** $`\Delta\rho`$: Promedio de $`|\rho_J - \rho_F|`$, donde $`\rho_J`$ y $`\rho_F`$ son correlaciones de Spearman entre $`S_i`$ y los rangos de jueces/fans.
- **FII**: Índice de Impacto de Fans, la tasa a la que pequeñas perturbaciones en la cuota de fans cambian la eliminación.
- **ChangeRate**: Fracción de semanas donde MARS cambia el conjunto de eliminación de la línea base.

| División | Semanas | RescueRate | $`\Delta\rho`$ | ChangeRate |
|-------|-------|------------|----------------|------------|
| Entrenamiento (S1–S17) | 134 | 0.588 | 0.186 | 0.299 |
| Prueba (S18–S34) | 130 | 0.789 | 0.210 | 0.385 |

Parámetros óptimos: $`\alpha = 0.20`$, $`\beta = 0.20`$, $`p = 2`$ | FII de Prueba = **0.161**

**Código**: [`src/model_task4.py`](src/model_task4.py) | **Resultados**: [`results/task4/`](results/task4/) | **Figuras**: [`figures/task4/`](figures/task4/)

---

## Dependencias de las Tareas

```
Tarea 1 (Estimación de voto de fans → fan_vote_estimates.csv)
  ├── Tarea 2 (Comparación contrafactual de reglas, usando cuotas de fans estimadas)
  ├── Tarea 3 (Análisis de efectos mixtos, usando cuotas de fans + datos limpios)
  └── Tarea 4 (Nueva regla MARS, usando cuotas de fans estimadas)
```

---

## Reproducción

### Entorno

```bash
pip install numpy scipy pandas statsmodels matplotlib seaborn
```

### Ejecución

```bash
# Tarea 1: Inferencia de voto de fans (Modelo A + B)
python src/model_task1.py

# Tarea 2: Comparación contrafactual de reglas (depende de la salida de la Tarea 1)
python src/model_task2.py

# Tarea 3: Análisis de efectos mixtos
python src/model_task3.py

# Tarea 4: Diseño de nueva regla MARS (depende de la salida de la Tarea 1)
python src/model_task4.py
```

> Semilla aleatoria: `SEED = 42` para reproducibilidad completa.

---

## Estructura del Repositorio

```
.
├── README.md                              # Este archivo
├── README.zh.md                           # Versión en chino
├── LICENSE                                # Licencia MIT
├── .gitignore
├── F_Award_2627351.pdf/png                # Certificado de finalista
├── 2627351_submitted_paper.pdf            # Artículo completo (34 páginas)
│
├── paper/                                 # Código fuente LaTeX
│   ├── mcmthesis.tex                      # Archivo principal
│   ├── mcmthesis.cls                      # Clase de documento
│   ├── model1_task1_section_revised_en_concise_no_parentheses_fig2_in_model_overview.tex
│   ├── model1_keyeqs_notation_compact_v3_no_parentheses.tex
│   ├── section5_all.tex                   # Sección 5: Tarea 2 Contrafactual
│   ├── task4.tex                          # Sección 6: Tarea 3 Efectos Mixtos
│   ├── section7_all.tex                   # Sección 7: Tarea 4 Regla MARS
│   ├── section_sensitivity.tex            # Análisis de sensibilidad
│   ├── section_9_model_evaluation.tex     # Evaluación del modelo
│   ├── references.tex                     # Referencias
│   ├── appendix_task4_fixed_effects_full_v2.tex  # Apéndice
│   ├── AI_report.tex                      # Informe de uso de IA
│   ├── workflow_flowchart*.pdf/png        # Diagrama de flujo
│   ├── model_flowchart*.pdf/png           # Diagrama de flujo del modelo Tarea 1
│   ├── three_rules_pie.pdf/png            # Resumen de tres reglas
│   ├── Proposed_Weekly_Voting_Adjustment_Mechanism.pdf/png
│   ├── figs_sec5_candidates/              # Figuras TikZ candidatas Tarea 2
│   ├── figs_sec7_candidates/              # Figuras PDF candidatas Tarea 4
│   └── ...
│
├── problems/                              # Archivos de enunciado del problema
│   ├── 2026_MCM_Problem_C.pdf
│   ├── 2026_MCM_Problem_C_Data.csv
│   └── ...
│
├── data/                                  # Datos
│   ├── raw/                               # Datos crudos
│   ├── cleaned/                           # Datos limpios
│   ├── figures/                           # Figuras EDA
│   ├── clean_data.py                      # Script de limpieza
│   ├── audit_cleaned_data.py              # Script de auditoría de datos
│   ├── cleaning_log.md                    # Registro de limpieza
│   └── data_audit_report.md               # Informe de auditoría
│
├── src/                                   # Código fuente
│   ├── model_task1.py                     # Tarea 1: Inferencia de voto de fans
│   ├── model_task2.py                     # Tarea 2: Comparación contrafactual
│   ├── model_task3.py                     # Tarea 3: Análisis de efectos mixtos
│   ├── model_task4.py                     # Tarea 4: Diseño de regla MARS
│   ├── make_task2_figs.m                  # Plotting MATLAB Tarea 2
│   ├── make_task4_figs.m                  # Plotting MATLAB Tarea 4
│   ├── make_paper_figs.m                  # Generación de figuras del artículo
│   └── ...
│
├── results/                               # Resultados (CSV/JSON)
│   ├── task1/                             # Tarea 1: estimaciones de voto de fans, sensibilidad
│   ├── task2/                             # Tarea 2: resultados contrafactuales, sesgo
│   ├── task3/                             # Tarea 3: coeficientes de efectos mixtos, CV
│   └── task4/                             # Tarea 4: búsqueda de parámetros MARS, resultados semanales
│
└── figures/                               # Figuras
    ├── task1/                             # Figuras Tarea 1
    ├── task2/                             # Figuras Tarea 2 (PDF + PNG + TikZ)
    ├── task3/                             # Figuras Tarea 3
    ├── task4/                             # Figuras Tarea 4
    ├── paper/                             # Figuras EDA estilo artículo
    ├── presentation/                      # Figuras estilo presentación
    └── *.pdf, *.tikz                      # Figuras finales del artículo y código TikZ
```

---

## Mapeo Artículo-Código

| Sección del Artículo | Tarea | Código | Resultados | Figuras |
|---|---|---|---|---|
| Sección 4: Modelo I | Tarea 1 — Inferencia de Voto de Fans | [`src/model_task1.py`](src/model_task1.py) | [`results/task1/`](results/task1/) | [`figures/task1/`](figures/task1/) |
| Sección 5: Contrafactual | Tarea 2 — Comparación de Reglas | [`src/model_task2.py`](src/model_task2.py) | [`results/task2/`](results/task2/) | [`figures/task2/`](figures/task2/) |
| Sección 6: Efectos Mixtos | Tarea 3 — Efectos de Pro & Celeb | [`src/model_task3.py`](src/model_task3.py) | [`results/task3/`](results/task3/) | [`figures/task3/`](figures/task3/) |
| Sección 7: Regla MARS | Tarea 4 — Diseño de Nueva Regla | [`src/model_task4.py`](src/model_task4.py) | [`results/task4/`](results/task4/) | [`figures/task4/`](figures/task4/) |

---

## Notas de Reproducibilidad

- Semilla aleatoria: `SEED = 42`
- Registro de limpieza de datos: [`data/cleaning_log.md`](data/cleaning_log.md)
- Cuadrícula de parámetros Tarea 4: [`results/task4/task4_param_grid_train.csv`](results/task4/task4_param_grid_train.csv)
- Sin dependencias del sistema adicionales; Python 3.8+ es suficiente.

---

## Epílogo
>A continuación, registro mis experiencias y lecciones aprendidas liderando mi equipo en la competencia MCM/ICM por primera vez (y también mi primera competencia de modelado matemático). Durante el período de preparación, escribí un [Tutorial MCM/ICM](https://my.feishu.cn/wiki/Uf8bwIfQ6iEO6gkELgOcLl4onzc?from=from_copylink) en Feishu para establecer la comprensión inicial de la competencia y los roles de los compañeros (por supuesto, también es útil para uno mismo). Puedes considerarlo como un recurso para comprender la competencia MCM/ICM, o como una guía para reproducir un artículo con Premio O (que podría ayudarte a reproducir nuestro artículo).

### ¿Renacido y ganando un F en 3 días de preparación para MCM?
>Sí, no escuchaste mal. Solo tuvimos tres días entre ver el problema de modelado matemático por primera vez y comenzar la competencia. A continuación, explicaré el método de preparación intensiva más eficiente.

#### Reproducir un artículo con Premio O
>Acompañamos el [repositorio](https://github.com/alectimison-maker/mcm2025-olympics.git) que usamos durante la reproducción (aunque su utilidad es limitada).

Con gran respeto por los autores de artículos con Premio O, primero busqué en línea los [artículos con Premio O](https://github.com/dick20/MCM-ICM) publicados oficialmente por la organización. Realicé una traducción y lectura preliminar (sin necesidad de entender los principios detallados), solo para comprender qué secciones debe tener un artículo con Premio O. Luego, utilicé Codex para realizar un análisis profundo del artículo. Codex generó código directamente siguiendo la estructura del artículo, ejecutó el código y generó gráficos; luego comparé los resultados con el artículo original para realizar correcciones y guía. Vale la pena mencionar que la sección de limpieza de datos del Problema C requiere atención especial, ya que los datos sucios impactan enormemente en los resultados de modelado posteriores. La limpieza de datos se delegó completamente a la IA, y se compiló un registro de limpieza para su inclusión en el artículo. Afortunadamente, obtuvimos resultados y gráficos muy similares a los del artículo original, lo que indica que la reproducción fue un éxito (la reproducción del artículo solo nos tomó una tarde).

#### Estilo de lenguaje y estilo de gráficos del artículo
Durante la lectura de artículos anteriores con Premio O, descubrí dos detalles que afectan significativamente la percepción visual del artículo: la consistencia en el estilo de lenguaje y el estilo de los gráficos. Si ya has leído nuestro artículo con Premio F, notarás que los gráficos utilizan una paleta de tonos azul verdoso (consistente en todo el documento), y el estilo de lenguaje prefiere oraciones cortas con énfasis en la lógica entre frases. Esto también fue inspirado por los artículos con Premio O: **Lo que necesitamos puede no ser gráficos que muestren habilidades técnicas, sino una consistencia cromática en todo el documento que resulte más cómoda; el lenguaje narrativo no necesita ser excesivamente complejo, contar la historia de la manera más clara y accesible es más importante.**

#### ¿Cómo utilizar bien la IA para ganar este "Concurso de IA"?
- **En la era del Vibe Coding, la competencia MCM/ICM es en realidad una competencia de ingeniería de prompts.** Poder redactar buenos prompts permite que la IA haga casi cualquier cosa por ti. Para acelerar el proceso de decisión, comparación, limpieza de datos, modelado y generación de gráficos durante la competencia, **desarrollé un conjunto de [skills](https://github.com/alectimison-maker/MCM-ICM_Agent_Skills.git) específicamente para MCM/ICM** (aunque aún perfectibles, fueron muy efectivos durante las primeras 2 horas del concurso). Durante este tiempo, utilizamos múltiples IAs (principalmente ChatGPT y Gemini) en un enfoque de "cerebro izquierdo-derecho" para reducir alucinaciones y formular propuestas. Esto casi **no requiere un conocimiento profundo de modelado específico**, aunque notarás que algunos esquemas de modelado proporcionados por la IA son demasiado complejos (poco amigables para la redacción) o demasiado novedosos para confirmar su viabilidad. Optimizar los prompts según sus propuestas es necesario para alcanzar el resultado deseado.
- Gráficos con IA: Todos los diagramas de flujo de nuestro artículo fueron generados con la función de dibujo de ChatGPT. Elegí primero alimentar al GPT con imágenes de ejemplo del efecto cromático deseado (extraídas de artículos anteriores con Premio O, prestando atención a la consistencia cromática) y luego describir los pasos del diagrama de flujo (por supuesto, si usas skills puedes hacerlo de una sola vez). Los gráficos que muestran los resultados del modelado en el artículo fueron generados con Python (probé MATLAB pero la exportación visual no fue satisfactoria). La selección y combinación de diferentes tipos de gráficos también requiere decisiones (notarás que dibujamos muchos gráficos descartados hhh), evitando siempre gráficos de baja densidad de información o tipos demasiado comunes.

#### ¿De dónde viene la lógica del artículo?
Después de que la IA generó una gran cantidad de gráficos basados en los resultados del modelo y proporcionó los correspondientes textos del artículo, revisamos la lógica (no solo dentro de los párrafos, sino también entre ellos). Descubrimos muchas falacias lógicas, gráficos que no explicaban los problemas, y rupturas de conexión entre secciones. Sin embargo, no descartamos las imágenes que considerábamos bien dibujadas, sino que adoptamos un enfoque de **cambio de perspectiva interpretativa** para conectarlas con los problemas y integrarlas en nuestro artículo. Debido a la complejidad del modelado, no podemos entender todos los principios subyacentes, por lo que utilizamos un enfoque de análisis e inferencia multi-agente para identificar problemas lógicos, simplificar y corregir simultáneamente (ya que la IA tiende a hacer las cosas más complejas con cada iteración). El último día, pasé todo el día corrigiendo errores lógicos y reescribiendo el artículo, logrando un resultado viable.

#### El arte de la notación simplificada
Un punto frustrante durante la competencia fue la dificultad para unificar la notación de diferentes modelos correspondientes a distintas tareas (debido a la alta complejidad del modelo). Por lo tanto, la redacción de la notación fue lo que se determinó al final. Algunos modelos con múltiples fórmulas complejas resolvieron este problema insertando una pequeña tabla de notación en cada subsección, lo que evitó que los evaluadores tuvieran que buscar extensivamente tablas de correspondencia anteriores para una lectura difícil. Así, la tabla principal de notación solo necesita contener símbolos importantes y universales.

#### Colaboración del equipo
Durante los tres días de preparación, ya habíamos determinado la plantilla LaTeX, la división de tareas de cada persona, las normas para push/merge/pull en GitHub, el uso de herramientas relacionadas, etc. La simulación de reproducción del artículo aumentó la coordinación entre todos. Elegimos participar presencialmente para fomentar la comunicación y retroalimentación instantáneas. Afortunadamente, mis compañeros fueron muy eficientes, ahorrándome mucha carga de trabajo en las etapas finales.

#### Flexibilidad de roles
Durante el período de preparación, nuestro equipo de tres personas asignó dos roles a cada miembro. Por ejemplo, yo simultáneamente asumí el rol de programador y redactor (aunque también hice aproximadamente la mitad del modelado hhh). No delegar completamente un aspecto a una sola persona evitó tiempos de espera innecesarios y ahorró costos de comunicación.

---

## Licencia

Este proyecto está licenciado bajo la [Licencia MIT](LICENSE).
