from dataclasses import dataclass, field
import numpy as np
from typing import Dict, Any

@dataclass
class Params:
    """
    DATOS GENERALES del proyecto según el Excel CASO SMC SAC
    """
    # Precios y costos unitarios
    price_base: float = 800.0
    cost_mat_per_tm: float = 200.0       # Costo Materia Prima por TM
    cost_mod_per_tm: float = 100.0       # MOD por TM
    cost_energy_per_tm: float = 20.0     # Energía por TM

    # Inversiones y depreciación
    capex: float = 36_000_000.0          # Inversión Equipo
    dep_years: int = 5                   # Período de depreciación
    salvage_value: float = 2_000_000.0   # Valor de Reventa Equipo

    # Capital de trabajo (días)
    days_ar: int = 56                    # Días Cobranza (8*7)
    days_ap: int = 28                    # Días Pago a Proveedores
    days_supplies: int = 7               # Días Inventario de Suministros
    days_wip_fg: int = 16                # Días PP y PT (Productos en Proceso y Terminados)

    # Costos de oportunidad
    consulting_cost: float = 120_000.0   # Costo de consultoría (costo hundido, no se incluye)
    truck_rent: float = 200_000.0        # Alquiler Camiones (costo de oportunidad)
    lost_operating_cf: float = 1_600_000.0  # Pérdida Flujo Operativo

    # Parámetros financieros
    wacc: float = 0.10                   # CPPC
    tax_rate: float = 0.30               # Tasa de Impuesto a la Renta

    # Perfil de producción base (años 1 a 5 en TM)
    tons_base: np.ndarray = field(default_factory=lambda: np.array([45_000, 40_000, 30_000, 20_000, 10_000], dtype=float))


def build_cash_flows(params: Params, price: float = None, cost_mat: float = None,
                     cost_mod: float = None, cost_energy: float = None,
                     tons_multiplier: float = 1.0) -> Dict[str, Any]:
    """
    Replica exactamente la estructura del Excel CASO SMC SAC y devuelve
    los flujos de caja económicos completos.

    Args:
        params: Parámetros del proyecto
        price: Precio por TM (si None, usa params.price_base)
        cost_mat: Costo de materiales por TM (si None, usa params.cost_mat_per_tm)
        cost_mod: Costo de MOD por TM (si None, usa params.cost_mod_per_tm)
        cost_energy: Costo de energía por TM (si None, usa params.cost_energy_per_tm)
        tons_multiplier: Factor multiplicador para las toneladas producidas

    Returns:
        Diccionario con todos los cálculos intermedios y el flujo de caja económico
    """

    # Usar valores por defecto si no se especifican
    if price is None:
        price = params.price_base
    if cost_mat is None:
        cost_mat = params.cost_mat_per_tm
    if cost_mod is None:
        cost_mod = params.cost_mod_per_tm
    if cost_energy is None:
        cost_energy = params.cost_energy_per_tm

    n_years = 5

    # ============================================================================
    # BLOQUE 1: INGRESOS
    # ============================================================================
    tons = params.tons_base * tons_multiplier  # TM por año (1..5)
    revenues = price * tons                     # Ventas totales por año

    # ============================================================================
    # BLOQUE 2: COSTOS
    # ============================================================================
    # Costos variables por categoría
    mat_costs = cost_mat * tons
    mod_costs = cost_mod * tons
    energy_costs = cost_energy * tons

    # Costo total de producción (sin depreciación)
    total_prod_costs = mat_costs + mod_costs + energy_costs

    # ============================================================================
    # BLOQUE 3: DEPRECIACIÓN
    # ============================================================================
    depr_annual = params.capex / params.dep_years
    depreciation = np.full(n_years, depr_annual)

    # ============================================================================
    # BLOQUE 4: CAPITAL DE TRABAJO
    # ============================================================================
    # Según Excel: Cuentas por pagar = (Materiales + Energía) / 360 * días
    days_factor = 1.0 / 360.0

    # Costo total de producción (incluyendo depreciación para PP y PT)
    total_prod_costs_with_depr = total_prod_costs + depreciation

    accounts_receivable = revenues * params.days_ar * days_factor
    supplies_inv = mat_costs * params.days_supplies * days_factor
    wip_fg_inv = total_prod_costs_with_depr * params.days_wip_fg * days_factor
    accounts_payable = (mat_costs + energy_costs) * params.days_ap * days_factor

    kt_total = accounts_receivable + supplies_inv + wip_fg_inv - accounts_payable    # Inversión adicional en KT
    kt_additional = np.zeros(n_years + 1)
    kt_additional[0] = kt_total[0]  # Inversión inicial año 0

    for t in range(1, n_years):
        kt_additional[t] = kt_total[t] - kt_total[t-1]

    # Año 5: no hay inversión adicional (se recupera todo al final)
    kt_additional[5] = 0.0

    # ============================================================================
    # BLOQUE 5: FLUJO OPERATIVO
    # ============================================================================
    # Utilidad operativa antes de impuestos (EBIT)
    ebit = revenues - total_prod_costs - depreciation

    # Impuesto a la renta (se calcula siempre, incluso si EBIT es negativo)
    # Si EBIT < 0, el impuesto es negativo (beneficio tributario)
    taxes = ebit * params.tax_rate

    # Utilidad operativa después de impuestos
    net_op_income = ebit - taxes

    # Flujo de caja de operación (+ depreciación)
    op_cf = net_op_income + depreciation

    # ============================================================================
    # BLOQUE 6: FLUJO DE INVERSIÓN
    # ============================================================================
    # Inversión en equipos (año 0)
    investment_equip = np.zeros(n_years + 1)
    investment_equip[0] = -params.capex

    # Inversión en KT (años 0 a 4)
    investment_kt = -kt_additional

    # Recuperación de KT (año 5)
    # Según Excel: =-SUMA(D76:H76) = suma de inversiones años 0 a 4
    kt_recovery = np.zeros(n_years + 1)
    kt_recovery[5] = -np.sum(investment_kt[0:5])  # Negativo de la suma de inversiones 0-4

    # Valor de salvamento neto (año 5)
    # Valor libro al final = CAPEX - depreciación acumulada
    accumulated_depr = np.sum(depreciation)
    book_value = params.capex - accumulated_depr  # = 0 si depreciación completa
    gain_on_sale = params.salvage_value - book_value
    tax_on_gain = gain_on_sale * params.tax_rate
    salvage_net = params.salvage_value - tax_on_gain

    salvage_flow = np.zeros(n_years + 1)
    salvage_flow[5] = salvage_net

    # Flujo de caja de inversión total
    investment_cf = investment_equip + investment_kt + kt_recovery + salvage_flow

    # ============================================================================
    # BLOQUE 7: COSTOS DE OPORTUNIDAD
    # ============================================================================
    # Alquiler perdido (después de impuestos)
    truck_rent_lost = np.zeros(n_years + 1)
    truck_rent_lost[1:] = -params.truck_rent * (1 - params.tax_rate)

    # Pérdida de flujo operativo
    op_cf_lost = np.zeros(n_years + 1)
    op_cf_lost[1:] = -params.lost_operating_cf

    # ============================================================================
    # FLUJO DE CAJA ECONÓMICO TOTAL
    # ============================================================================
    # Año 0: solo inversión
    # Años 1-5: operación + inversión + oportunidades perdidas
    economic_cf = np.zeros(n_years + 1)
    economic_cf[0] = investment_cf[0]

    for t in range(1, n_years + 1):
        economic_cf[t] = op_cf[t-1] + investment_cf[t] + truck_rent_lost[t] + op_cf_lost[t]

    # ============================================================================
    # RETORNAR TODOS LOS RESULTADOS
    # ============================================================================
    return {
        # Ingresos
        'tons': tons,
        'price': price,
        'revenues': revenues,

        # Costos
        'mat_costs': mat_costs,
        'mod_costs': mod_costs,
        'energy_costs': energy_costs,
        'total_prod_costs': total_prod_costs,
        'depreciation': depreciation,

        # Capital de trabajo
        'accounts_receivable': accounts_receivable,
        'supplies_inv': supplies_inv,
        'wip_fg_inv': wip_fg_inv,
        'accounts_payable': accounts_payable,
        'kt_total': kt_total,
        'kt_additional': kt_additional,

        # Flujo operativo
        'ebit': ebit,
        'taxes': taxes,
        'net_op_income': net_op_income,
        'op_cf': op_cf,

        # Flujo de inversión
        'investment_equip': investment_equip,
        'investment_kt': investment_kt,
        'kt_recovery': kt_recovery,
        'salvage_net': salvage_net,
        'salvage_flow': salvage_flow,
        'investment_cf': investment_cf,

        # Costos de oportunidad
        'truck_rent_lost': truck_rent_lost,
        'op_cf_lost': op_cf_lost,

        # Flujo económico total
        'economic_cf': economic_cf,
    }

def calc_van(cash_flows: np.ndarray, tasa: float) -> float:
    """
    Calcula el VAN (Valor Actual Neto) a partir de un vector de flujos [año0..N].

    Args:
        cash_flows: Array con flujos de caja desde año 0 hasta N
        tasa: Tasa de descuento (WACC)

    Returns:
        VAN del proyecto
    """
    periods = np.arange(len(cash_flows))
    return np.sum(cash_flows / (1 + tasa) ** periods)


def calc_tir(cash_flows: np.ndarray) -> float:
    """
    Calcula la TIR (Tasa Interna de Retorno) de un proyecto.

    Args:
        cash_flows: Array con flujos de caja desde año 0 hasta N

    Returns:
        TIR del proyecto (como decimal, ej: 0.15 = 15%)
    """
    return np.irr(cash_flows) if hasattr(np, 'irr') else np.roots(np.poly1d(cash_flows[::-1]))


def monte_carlo_simulation(params: Params, n_simulations: int = 10000,
                          price_mean: float = None, price_std: float = None,
                          cost_mat_mean: float = None, cost_mat_std: float = None,
                          cost_mod_mean: float = None, cost_mod_std: float = None,
                          cost_energy_mean: float = None, cost_energy_std: float = None,
                          tons_mean: float = 1.0, tons_std: float = 0.0,
                          distribution: str = 'normal') -> Dict[str, Any]:
    """
    Ejecuta una simulación de Montecarlo sobre el flujo de caja económico.

    Args:
        params: Parámetros base del proyecto
        n_simulations: Número de simulaciones a ejecutar
        price_mean: Media del precio (si None, usa params.price_base)
        price_std: Desviación estándar del precio
        cost_mat_mean: Media del costo de materiales (si None, usa params.cost_mat_per_tm)
        cost_mat_std: Desviación estándar del costo de materiales
        cost_mod_mean: Media del costo de MOD (si None, usa params.cost_mod_per_tm)
        cost_mod_std: Desviación estándar del costo de MOD
        cost_energy_mean: Media del costo de energía (si None, usa params.cost_energy_per_tm)
        cost_energy_std: Desviación estándar del costo de energía
        tons_mean: Media del multiplicador de toneladas
        tons_std: Desviación estándar del multiplicador de toneladas
        distribution: Tipo de distribución ('normal', 'triangular', 'uniform')

    Returns:
        Diccionario con resultados de la simulación:
        - van_values: Array con todos los VANs calculados
        - van_mean: VAN promedio
        - van_std: Desviación estándar del VAN
        - van_percentiles: Percentiles del VAN (5, 25, 50, 75, 95)
        - prob_positive_van: Probabilidad de VAN positivo
        - economic_cf_samples: Muestra de flujos de caja (primeros 100)
    """

    # Valores por defecto
    if price_mean is None:
        price_mean = params.price_base
    if price_std is None:
        price_std = 0.0
    if cost_mat_mean is None:
        cost_mat_mean = params.cost_mat_per_tm
    if cost_mat_std is None:
        cost_mat_std = 0.0
    if cost_mod_mean is None:
        cost_mod_mean = params.cost_mod_per_tm
    if cost_mod_std is None:
        cost_mod_std = 0.0
    if cost_energy_mean is None:
        cost_energy_mean = params.cost_energy_per_tm
    if cost_energy_std is None:
        cost_energy_std = 0.0

    van_values = np.zeros(n_simulations)
    economic_cf_samples = []

    for i in range(n_simulations):
        # Generar valores aleatorios según distribución
        if distribution == 'normal':
            price_sim = np.random.normal(price_mean, price_std)
            cost_mat_sim = np.random.normal(cost_mat_mean, cost_mat_std)
            cost_mod_sim = np.random.normal(cost_mod_mean, cost_mod_std)
            cost_energy_sim = np.random.normal(cost_energy_mean, cost_energy_std)
            tons_mult_sim = np.random.normal(tons_mean, tons_std)
        elif distribution == 'triangular':
            # Para triangular: (min, mode, max) = (mean - sqrt(6)*std, mean, mean + sqrt(6)*std)
            price_sim = np.random.triangular(price_mean - price_std * 1.5, price_mean, price_mean + price_std * 1.5)
            cost_mat_sim = np.random.triangular(cost_mat_mean - cost_mat_std * 1.5, cost_mat_mean, cost_mat_mean + cost_mat_std * 1.5)
            cost_mod_sim = np.random.triangular(cost_mod_mean - cost_mod_std * 1.5, cost_mod_mean, cost_mod_mean + cost_mod_std * 1.5)
            cost_energy_sim = np.random.triangular(cost_energy_mean - cost_energy_std * 1.5, cost_energy_mean, cost_energy_mean + cost_energy_std * 1.5)
            tons_mult_sim = np.random.triangular(tons_mean - tons_std * 1.5, tons_mean, tons_mean + tons_std * 1.5)
        elif distribution == 'uniform':
            # Para uniforme: (min, max) = (mean - sqrt(3)*std, mean + sqrt(3)*std)
            price_sim = np.random.uniform(price_mean - price_std * 1.732, price_mean + price_std * 1.732)
            cost_mat_sim = np.random.uniform(cost_mat_mean - cost_mat_std * 1.732, cost_mat_mean + cost_mat_std * 1.732)
            cost_mod_sim = np.random.uniform(cost_mod_mean - cost_mod_std * 1.732, cost_mod_mean + cost_mod_std * 1.732)
            cost_energy_sim = np.random.uniform(cost_energy_mean - cost_energy_std * 1.732, cost_energy_mean + cost_energy_std * 1.732)
            tons_mult_sim = np.random.uniform(tons_mean - tons_std * 1.732, tons_mean + tons_std * 1.732)
        else:
            raise ValueError(f"Distribución '{distribution}' no soportada. Use 'normal', 'triangular' o 'uniform'.")

        # Asegurar valores positivos
        price_sim = max(price_sim, 0.01)
        cost_mat_sim = max(cost_mat_sim, 0.0)
        cost_mod_sim = max(cost_mod_sim, 0.0)
        cost_energy_sim = max(cost_energy_sim, 0.0)
        tons_mult_sim = max(tons_mult_sim, 0.01)

        # Calcular flujo de caja con valores simulados
        result = build_cash_flows(params, price_sim, cost_mat_sim, cost_mod_sim,
                                 cost_energy_sim, tons_mult_sim)
        economic_cf = result['economic_cf']

        # Calcular VAN
        van_values[i] = calc_van(economic_cf, params.wacc)

        # Guardar muestra de flujos (primeros 100)
        if i < 100:
            economic_cf_samples.append(economic_cf)

    # Calcular estadísticas
    van_mean = np.mean(van_values)
    van_std = np.std(van_values)
    van_percentiles = np.percentile(van_values, [5, 25, 50, 75, 95])
    prob_positive_van = np.sum(van_values > 0) / n_simulations

    return {
        'van_values': van_values,
        'van_mean': van_mean,
        'van_std': van_std,
        'van_percentiles': van_percentiles,
        'prob_positive_van': prob_positive_van,
        'economic_cf_samples': np.array(economic_cf_samples),
        'n_simulations': n_simulations,
    }


def fmt(value):
    """
    Formatea valores monetarios para impresión.
    """
    if abs(value) >= 1_000_000:
        return f"${value/1_000_000:>10,.2f}M"
    elif abs(value) >= 1_000:
        return f"${value/1_000:>10,.1f}K"
    else:
        return f"${value:>10,.2f}"


def print_cash_flow_table(result: Dict[str, Any], params: Params):
    """
    Imprime una tabla formateada con los resultados del flujo de caja,
    similar al formato del Excel.

    Args:
        result: Diccionario con los resultados de build_cash_flows()
        params: Parámetros del proyecto
    """
    print("\n" + "="*100)
    print(f"{'CASO SMC SAC - FLUJO DE CAJA ECONÓMICO':^100}")
    print(f"{'(Expresado en US$)':^100}")
    print("="*100)

    # Años
    years = ["Año 0", "Año 1", "Año 2", "Año 3", "Año 4", "Año 5"]

    print(f"\n{'CONCEPTO':<40} {years[0]:>12} {years[1]:>12} {years[2]:>12} {years[3]:>12} {years[4]:>12} {years[5]:>12}")
    print("-"*100)

    # INGRESOS
    print(f"{'INGRESOS':<40}")
    print(f"{'  Producción (TM)':<40} {'':>12}", end="")
    for i in range(5):
        print(f"{result['tons'][i]:>12,.0f}", end="")
    print()
    print(f"{'  Precio ($/TM)':<40} {'':>12}", end="")
    for i in range(5):
        print(f"{result['price']:>12,.2f}", end="")
    print()
    print(f"{'  Ventas Totales':<40} {'':>12}", end="")
    for i in range(5):
        print(f"{fmt(result['revenues'][i])}", end="")
    print()

    # COSTOS
    print(f"\n{'COSTOS DE PRODUCCIÓN':<40}")
    print(f"{'  Materiales':<40} {'':>12}", end="")
    for i in range(5):
        print(f"{fmt(result['mat_costs'][i])}", end="")
    print()
    print(f"{'  Mano de Obra':<40} {'':>12}", end="")
    for i in range(5):
        print(f"{fmt(result['mod_costs'][i])}", end="")
    print()
    print(f"{'  Energía':<40} {'':>12}", end="")
    for i in range(5):
        print(f"{fmt(result['energy_costs'][i])}", end="")
    print()
    print(f"{'  Depreciación':<40} {'':>12}", end="")
    for i in range(5):
        print(f"{fmt(result['depreciation'][i])}", end="")
    print()

    # CAPITAL DE TRABAJO
    print(f"\n{'CAPITAL DE TRABAJO':<40}")
    print(f"{'  Inversión en KT':<40} {fmt(-result['kt_additional'][0])}", end="")
    for i in range(1, 6):
        print(f"{fmt(-result['kt_additional'][i])}", end="")
    print()
    print(f"{'  Recuperación de KT':<40} {'':>12}", end="")
    for i in range(5):
        print(f"{'':>12}", end="")
    print(f"{fmt(result['kt_recovery'][5])}")

    # FLUJO OPERATIVO
    print(f"\n{'FLUJO OPERATIVO':<40}")
    print(f"{'  EBIT':<40} {'':>12}", end="")
    for i in range(5):
        print(f"{fmt(result['ebit'][i])}", end="")
    print()
    print(f"{'  Impuestos':<40} {'':>12}", end="")
    for i in range(5):
        print(f"{fmt(-result['taxes'][i])}", end="")
    print()
    print(f"{'  Utilidad Neta Operativa':<40} {'':>12}", end="")
    for i in range(5):
        print(f"{fmt(result['net_op_income'][i])}", end="")
    print()
    print(f"{'  Flujo de Caja Operativo':<40} {'':>12}", end="")
    for i in range(5):
        print(f"{fmt(result['op_cf'][i])}", end="")
    print()

    # FLUJO DE INVERSIÓN
    print(f"\n{'FLUJO DE INVERSIÓN':<40}")
    print(f"{'  Inversión en Equipos':<40} {fmt(result['investment_equip'][0])}", end="")
    for i in range(1, 6):
        print(f"{fmt(result['investment_equip'][i])}", end="")
    print()
    print(f"{'  Valor de Salvamento Neto':<40} {'':>12}", end="")
    for i in range(5):
        print(f"{'':>12}", end="")
    print(f"{fmt(result['salvage_net'])}")

    # COSTOS DE OPORTUNIDAD
    print(f"\n{'COSTOS DE OPORTUNIDAD':<40}")
    print(f"{'  Alquiler Perdido':<40} {'':>12}", end="")
    for i in range(1, 6):
        print(f"{fmt(result['truck_rent_lost'][i])}", end="")
    print()
    print(f"{'  Pérdida Flujo Operativo':<40} {'':>12}", end="")
    for i in range(1, 6):
        print(f"{fmt(result['op_cf_lost'][i])}", end="")
    print()

    # FLUJO ECONÓMICO
    print(f"\n{'='*100}")
    print(f"{'FLUJO DE CAJA ECONÓMICO':<40}", end="")
    for i in range(6):
        print(f"{fmt(result['economic_cf'][i])}", end="")
    print()
    print("="*100)

    # VAN y TIR
    van = calc_van(result['economic_cf'], params.wacc)
    print(f"\n{'VAN (WACC=' + f'{params.wacc*100:.1f}%)' + ':':<40} {fmt(van)}")
    print("="*100)


def main():
    """
    Función principal para ejecutar el cálculo del flujo de caja y
    simulaciones de Montecarlo.
    """
    # Crear parámetros base
    params = Params()

    print("\n" + "="*100)
    print(f"{'ANÁLISIS FINANCIERO - CASO SMC SAC':^100}")
    print("="*100)

    # === 1. CÁLCULO DETERMINÍSTICO ===
    print("\n1. FLUJO DE CAJA DETERMINÍSTICO (Valores Base)")
    result = build_cash_flows(params)
    print_cash_flow_table(result, params)

    # === 2. SIMULACIÓN MONTECARLO ===
    print("\n\n2. SIMULACIÓN DE MONTECARLO")
    print("-"*100)

    # Definir incertidumbre en variables clave (ejemplo)
    # Puedes ajustar estos valores según tus supuestos
    mc_result = monte_carlo_simulation(
        params,
        n_simulations=10000,
        price_mean=params.price_base,
        price_std=100.0,              # Precio puede variar ±100
        cost_mat_mean=params.cost_mat_per_tm,
        cost_mat_std=20.0,            # Costo de materiales puede variar ±20
        cost_mod_mean=params.cost_mod_per_tm,
        cost_mod_std=10.0,            # Costo de MOD puede variar ±10
        cost_energy_mean=params.cost_energy_per_tm,
        cost_energy_std=5.0,          # Costo de energía puede variar ±5
        tons_mean=1.0,
        tons_std=0.1,                 # Producción puede variar ±10%
        distribution='normal'
    )

    print(f"\nRESULTADOS DE LA SIMULACIÓN ({mc_result['n_simulations']:,} iteraciones):")
    print("-"*100)
    print(f"{'VAN Promedio:':<40} {fmt(mc_result['van_mean'])}")
    print(f"{'Desviación Estándar:':<40} {fmt(mc_result['van_std'])}")
    print(f"{'Probabilidad VAN > 0:':<40} {mc_result['prob_positive_van']*100:>10,.2f}%")
    print(f"\n{'PERCENTILES DEL VAN:':<40}")
    print(f"{'  Percentil 5%:':<40} {fmt(mc_result['van_percentiles'][0])}")
    print(f"{'  Percentil 25%:':<40} {fmt(mc_result['van_percentiles'][1])}")
    print(f"{'  Percentil 50% (Mediana):':<40} {fmt(mc_result['van_percentiles'][2])}")
    print(f"{'  Percentil 75%:':<40} {fmt(mc_result['van_percentiles'][3])}")
    print(f"{'  Percentil 95%:':<40} {fmt(mc_result['van_percentiles'][4])}")
    print("="*100)

    # === 3. ANÁLISIS DE SENSIBILIDAD ===
    print("\n\n3. ANÁLISIS DE SENSIBILIDAD (Variación del Precio)")
    print("-"*100)
    print(f"{'Precio ($/TM)':<20} {'VAN':>20}")
    print("-"*100)

    prices = np.linspace(600, 1000, 9)
    for price in prices:
        result_sens = build_cash_flows(params, price=price)
        van_sens = calc_van(result_sens['economic_cf'], params.wacc)
        print(f"{price:<20,.2f} {fmt(van_sens)}")

    print("="*100)


if __name__ == "__main__":
    main()
