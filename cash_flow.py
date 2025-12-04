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


if __name__ == "__main__":
    # Ejemplo de uso simple
    params = Params()
    result = build_cash_flows(params)
    van = calc_van(result['economic_cf'], params.wacc)

    print("\n" + "="*80)
    print(f"{'FLUJO DE CAJA ECONÓMICO - CASO SMC SAC':^80}")
    print("="*80)
    print(f"\nFlujo de Caja (años 0-5):")
    for i, cf in enumerate(result['economic_cf']):
        print(f"  Año {i}: ${cf:>15,.2f}")
    print(f"\nVAN (WACC={params.wacc*100:.1f}%): ${van:>15,.2f}")
    print("="*80)
