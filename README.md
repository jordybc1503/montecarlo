# Simulación Monte Carlo - CASO SMC SAC

Proyecto de análisis financiero con simulación de Monte Carlo para evaluación de inversión bajo incertidumbre.

## 📁 Estructura del Proyecto

```
montecarlo/
├── cash_flow.py                    # Modelo de flujo de caja (replica Excel)
├── test_cash_flow.py              # Tests de validación vs Excel
├── montecarlo_simulation.py       # Simulación Monte Carlo principal
├── export_report.py               # Generador de reportes
├── requirements.txt               # Dependencias
├── histograma_van.png            # Gráfico de distribución del VAN
├── distribuciones_entrada.png    # Gráficos de variables de entrada
└── reporte_montecarlo.txt        # Reporte completo en texto
```

## 🚀 Instalación

1. Crear y activar entorno virtual:
```bash
python -m venv .venv
source .venv/bin/activate  # En Linux/Mac
```

2. Instalar dependencias:
```bash
pip install -r requirements.txt
```

## 📊 Uso

### 1. Validar el modelo (vs Excel)
```bash
python test_cash_flow.py
```
Este script verifica que el flujo de caja coincida exactamente con el Excel en 3 casos:
- Caso base (Precio=800)
- Precio bajo (Precio=480)
- Costos altos (Mat=220, MOD=110, Energía=22)

### 2. Ejecutar simulación Monte Carlo
```bash
python montecarlo_simulation.py
```
Ejecuta 10,000 iteraciones con distribuciones triangulares:
- **Precio**: Tri(700, 800, 900) US$/TM
- **Costo Variable Total**: Tri(300, 320, 340) US$/TM
- **Factor Producción**: Tri(0.90, 1.00, 1.05)

Genera:
- Estadísticas completas del VAN
- Histograma del VAN (histograma_van.png)
- Gráficos de distribuciones de entrada (distribuciones_entrada.png)
- Análisis de decisión

### 3. Generar reporte completo
```bash
python export_report.py
```
Genera `reporte_montecarlo.txt` con análisis detallado.

### 4. Uso programático

```python
from cash_flow import Params, build_cash_flows, calc_van

# Calcular flujo de caja con parámetros específicos
params = Params()
result = build_cash_flows(
    params,
    price=750.0,
    cost_mat=210.0,
    cost_mod=105.0,
    cost_energy=21.0,
    tons_multiplier=0.95
)

# Calcular VAN
van = calc_van(result['economic_cf'], params.wacc)
print(f"VAN: ${van:,.2f}")
```

## 📈 Resultados de la Simulación

### Estadísticas del VAN (10,000 iteraciones)
- **Media**: $3.36M
- **Desviación Estándar**: $3.46M
- **Mediana**: $3.30M
- **Percentil 5%**: -$2.29M
- **Percentil 95%**: $9.21M

### Probabilidades
- **P(VAN ≥ 0)**: 82.4%
- **P(VAN < 0)**: 17.6%

### Conclusiones
✅ **El proyecto SÍ se justifica**:
- VAN esperado positivo
- Alta probabilidad de éxito (>80%)
- Riesgo de pérdida bajo (<20%)
- Pérdida máxima controlada (P5: -$2.29M)

## 🔧 Parámetros del Modelo

### Datos Generales (Clase `Params`)
```python
price_base = 800.0              # US$/TM
cost_mat_per_tm = 200.0        # US$/TM
cost_mod_per_tm = 100.0        # US$/TM
cost_energy_per_tm = 20.0      # US$/TM
capex = 36_000_000.0           # US$
dep_years = 5
salvage_value = 2_000_000.0    # US$
wacc = 0.10                     # 10%
tax_rate = 0.30                 # 30%
```

### Perfil de Producción
| Año | Producción (TM) |
|-----|----------------|
| 1   | 45,000        |
| 2   | 40,000        |
| 3   | 30,000        |
| 4   | 20,000        |
| 5   | 10,000        |

## 📝 Tests Incluidos

El archivo `test_cash_flow.py` valida 4 casos:
1. ✓ Flujo de caja caso base
2. ✓ Componentes individuales (KT, depreciación, etc.)
3. ✓ Escenario precio bajo (480 US$/TM)
4. ✓ Escenario costos altos (+10%)

Ejecutar con: `python test_cash_flow.py`

## 📚 Funciones Principales

### `build_cash_flows(params, price, cost_mat, cost_mod, cost_energy, tons_multiplier)`
Construye el flujo de caja económico completo.

**Retorna diccionario con**:
- `economic_cf`: Flujo de caja económico (años 0-5)
- `revenues`, `mat_costs`, `mod_costs`, `energy_costs`
- `ebit`, `taxes`, `net_op_income`, `op_cf`
- `kt_total`, `kt_recovery`
- `salvage_net`
- Y más...

### `calc_van(cash_flows, tasa)`
Calcula el Valor Actual Neto.

### `monte_carlo_simulation(...)`
Ejecuta simulación completa de Monte Carlo (en `montecarlo_simulation.py`).

## 🎯 Características del Modelo

- ✅ Replica exactamente el Excel CASO SMC SAC
- ✅ Incluye capital de trabajo detallado
- ✅ Considera beneficio tributario en pérdidas (año 5)
- ✅ Cálculo correcto de salvamento neto
- ✅ Distribuciones triangulares para incertidumbre
- ✅ Tests exhaustivos de validación
- ✅ Visualizaciones automáticas
- ✅ Reportes exportables

## 📊 Archivos Generados

1. **histograma_van.png**: Distribución del VAN con percentiles
2. **distribuciones_entrada.png**: Distribuciones de precio, costo y producción
3. **reporte_montecarlo.txt**: Análisis completo en texto

## 🔍 Notas Técnicas

- **Distribución Triangular**: Apropiada cuando se conocen valores min, mode, max sin datos históricos
- **Semilla aleatoria**: Fijada en 42 para reproducibilidad
- **Precisión**: Diferencias <$0.50 vs Excel por redondeo decimal
- **Impuestos**: Se calcula beneficio tributario en EBIT negativo

## 📞 Soporte

Para preguntas o issues, revisar:
1. Los tests: `python test_cash_flow.py`
2. El flujo de caja base: `python -c "from cash_flow import *; params=Params(); r=build_cash_flows(params); print(r['economic_cf'])"`
3. La simulación: `python montecarlo_simulation.py`

---

**Versión**: 1.0
**Última actualización**: Diciembre 2025
