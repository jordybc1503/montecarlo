"""
Simulación de Monte Carlo para el proyecto CASO SMC SAC

Este script realiza una simulación de Monte Carlo con 5,000+ iteraciones
para evaluar el VAN del proyecto bajo incertidumbre, utilizando distribuciones
triangulares para las variables críticas.
"""

import numpy as np
import matplotlib.pyplot as plt
from cash_flow import Params, build_cash_flows, calc_van
from typing import Dict, Any


def run_monte_carlo_simulation(
    n_simulations: int = 10000,
    price_params: tuple = (480, 800, 960),  # (min, mode, max)
    cost_params: tuple = (288, 320, 352),   # (min, mode, max)
    prod_params: tuple = (0.90, 1.00, 1.05),  # (min, mode, max)
    random_seed: int = None
) -> Dict[str, Any]:
    """
    Ejecuta simulación de Monte Carlo con distribuciones triangulares.

    Args:
        n_simulations: Número de iteraciones (mínimo 5,000)
        price_params: (min, mode, max) para precio en US$/TM
        cost_params: (min, mode, max) para costo variable total en US$/TM
        prod_params: (min, mode, max) para factor multiplicador de producción
        random_seed: Semilla para reproducibilidad

    Returns:
        Diccionario con resultados de la simulación
    """

    if random_seed is not None:
        np.random.seed(random_seed)

    # Crear parámetros base
    params = Params()

    # Arrays para almacenar resultados
    van_values = np.zeros(n_simulations)
    price_samples = np.zeros(n_simulations)
    cost_samples = np.zeros(n_simulations)
    prod_samples = np.zeros(n_simulations)

    print(f"\n{'='*80}")
    print(f"SIMULACIÓN DE MONTE CARLO - {n_simulations:,} ITERACIONES")
    print(f"{'='*80}")
    print("\nParámetros de las Distribuciones Triangulares:")
    print(f"  Precio (US$/TM):              Tri({price_params[0]}, {price_params[1]}, {price_params[2]})")
    print(f"  Costo Variable Total (US$/TM): Tri({cost_params[0]}, {cost_params[1]}, {cost_params[2]})")
    print(f"  Factor Producción:            Tri({prod_params[0]:.2f}, {prod_params[1]:.2f}, {prod_params[2]:.2f})")
    print(f"\nEjecutando simulación...")

    # Realizar simulaciones
    for i in range(n_simulations):
        # Generar valores aleatorios con distribución triangular
        price_sim = np.random.triangular(*price_params)
        cost_total_sim = np.random.triangular(*cost_params)
        prod_factor_sim = np.random.triangular(*prod_params)

        # Descomponer costo total en componentes manteniendo proporciones
        # Proporción base: Mat:MOD:Energía = 200:100:20 = 320 total
        ratio_mat = 200.0 / 320.0
        ratio_mod = 100.0 / 320.0
        ratio_energy = 20.0 / 320.0

        cost_mat_sim = cost_total_sim * ratio_mat
        cost_mod_sim = cost_total_sim * ratio_mod
        cost_energy_sim = cost_total_sim * ratio_energy

        # Calcular flujo de caja
        result = build_cash_flows(
            params,
            price=price_sim,
            cost_mat=cost_mat_sim,
            cost_mod=cost_mod_sim,
            cost_energy=cost_energy_sim,
            tons_multiplier=prod_factor_sim
        )

        # Calcular VAN
        van_values[i] = calc_van(result['economic_cf'], params.wacc)

        # Guardar muestras
        price_samples[i] = price_sim
        cost_samples[i] = cost_total_sim
        prod_samples[i] = prod_factor_sim

        # Mostrar progreso cada 1000 iteraciones
        if (i + 1) % 1000 == 0:
            print(f"  Progreso: {i + 1:,} / {n_simulations:,} iteraciones completadas")

    print(f"✓ Simulación completada: {n_simulations:,} iteraciones")

    # Calcular estadísticas del VAN
    van_mean = np.mean(van_values)
    van_std = np.std(van_values)
    van_median = np.median(van_values)
    van_p05 = np.percentile(van_values, 5)
    van_p25 = np.percentile(van_values, 25)
    van_p75 = np.percentile(van_values, 75)
    van_p95 = np.percentile(van_values, 95)
    van_min = np.min(van_values)
    van_max = np.max(van_values)
    prob_positive = np.sum(van_values >= 0) / n_simulations
    prob_negative = np.sum(van_values < 0) / n_simulations

    return {
        'van_values': van_values,
        'van_mean': van_mean,
        'van_std': van_std,
        'van_median': van_median,
        'van_min': van_min,
        'van_max': van_max,
        'van_p05': van_p05,
        'van_p25': van_p25,
        'van_p75': van_p75,
        'van_p95': van_p95,
        'prob_positive': prob_positive,
        'prob_negative': prob_negative,
        'price_samples': price_samples,
        'cost_samples': cost_samples,
        'prod_samples': prod_samples,
        'n_simulations': n_simulations,
        'price_params': price_params,
        'cost_params': cost_params,
        'prod_params': prod_params,
    }


def print_simulation_results(results: Dict[str, Any]):
    """
    Imprime los resultados de la simulación de manera formateada.
    """
    print(f"\n{'='*80}")
    print(f"RESULTADOS DE LA SIMULACIÓN")
    print(f"{'='*80}")

    print(f"\nEstadísticas del VAN ({results['n_simulations']:,} simulaciones):")
    print(f"{'─'*80}")
    print(f"  Media:                    ${results['van_mean']:>15,.2f}")
    print(f"  Desviación Estándar:      ${results['van_std']:>15,.2f}")
    print(f"  Mediana:                  ${results['van_median']:>15,.2f}")
    print(f"{'─'*80}")
    print(f"  Mínimo:                   ${results['van_min']:>15,.2f}")
    print(f"  Percentil 5%:             ${results['van_p05']:>15,.2f}")
    print(f"  Percentil 25%:            ${results['van_p25']:>15,.2f}")
    print(f"  Percentil 75%:            ${results['van_p75']:>15,.2f}")
    print(f"  Percentil 95%:            ${results['van_p95']:>15,.2f}")
    print(f"  Máximo:                   ${results['van_max']:>15,.2f}")
    print(f"{'─'*80}")

    print(f"\nProbabilidades:")
    print(f"{'─'*80}")
    print(f"  P(VAN ≥ 0):               {results['prob_positive']:>15.2%}")
    print(f"  P(VAN < 0):               {results['prob_negative']:>15.2%}")
    print(f"{'─'*80}")

    # Rango intercuartil
    iqr = results['van_p75'] - results['van_p25']
    print(f"\nRango Intercuartil (P75 - P25): ${iqr:,.2f}")

    # Coeficiente de variación
    cv = results['van_std'] / results['van_mean'] if results['van_mean'] != 0 else float('inf')
    print(f"Coeficiente de Variación:        {cv:.2%}")

    print(f"\n{'='*80}")


def plot_van_histogram(results: Dict[str, Any], save_path: str = None):
    """
    Genera un histograma del VAN con estadísticas clave.
    """
    fig, ax = plt.subplots(figsize=(12, 7))

    van_values = results['van_values']

    # Histograma
    n, bins, patches = ax.hist(van_values / 1_000_000, bins=50,
                                color='steelblue', alpha=0.7, edgecolor='black')

    # Colorear barras según VAN positivo/negativo
    for i, patch in enumerate(patches):
        if bins[i] < 0:
            patch.set_facecolor('salmon')
        else:
            patch.set_facecolor('lightgreen')

    # Líneas verticales para estadísticas clave
    ax.axvline(results['van_mean'] / 1_000_000, color='red', linestyle='--',
               linewidth=2, label=f"Media: ${results['van_mean']/1_000_000:.2f}M")
    ax.axvline(results['van_median'] / 1_000_000, color='orange', linestyle='--',
               linewidth=2, label=f"Mediana: ${results['van_median']/1_000_000:.2f}M")
    ax.axvline(results['van_p05'] / 1_000_000, color='purple', linestyle=':',
               linewidth=1.5, label=f"P5: ${results['van_p05']/1_000_000:.2f}M")
    ax.axvline(results['van_p95'] / 1_000_000, color='purple', linestyle=':',
               linewidth=1.5, label=f"P95: ${results['van_p95']/1_000_000:.2f}M")
    ax.axvline(0, color='black', linestyle='-', linewidth=2, alpha=0.5)

    # Etiquetas y título
    ax.set_xlabel('VAN (Millones de US$)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Frecuencia', fontsize=12, fontweight='bold')
    ax.set_title(f'Distribución del VAN - Simulación Monte Carlo ({results["n_simulations"]:,} iteraciones)',
                 fontsize=14, fontweight='bold', pad=20)

    # Leyenda
    ax.legend(loc='upper right', fontsize=10)

    # Grid
    ax.grid(True, alpha=0.3, linestyle='--')

    # Texto con probabilidades
    textstr = f"P(VAN ≥ 0) = {results['prob_positive']:.1%}\nP(VAN < 0) = {results['prob_negative']:.1%}"
    props = dict(boxstyle='round', facecolor='wheat', alpha=0.8)
    ax.text(0.02, 0.98, textstr, transform=ax.transAxes, fontsize=11,
            verticalalignment='top', bbox=props)

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"\n✓ Histograma guardado en: {save_path}")

    plt.show()


def plot_input_distributions(results: Dict[str, Any], save_path: str = None):
    """
    Genera gráficos de las distribuciones de entrada.
    """
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))

    # Precio
    axes[0].hist(results['price_samples'], bins=40, color='skyblue',
                 alpha=0.7, edgecolor='black')
    axes[0].axvline(results['price_params'][1], color='red', linestyle='--',
                    linewidth=2, label='Modo')
    axes[0].set_xlabel('Precio (US$/TM)', fontweight='bold')
    axes[0].set_ylabel('Frecuencia', fontweight='bold')
    axes[0].set_title('Distribución Precio', fontweight='bold')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    # Costo
    axes[1].hist(results['cost_samples'], bins=40, color='lightcoral',
                 alpha=0.7, edgecolor='black')
    axes[1].axvline(results['cost_params'][1], color='red', linestyle='--',
                    linewidth=2, label='Modo')
    axes[1].set_xlabel('Costo Variable Total (US$/TM)', fontweight='bold')
    axes[1].set_ylabel('Frecuencia', fontweight='bold')
    axes[1].set_title('Distribución Costo', fontweight='bold')
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    # Producción
    axes[2].hist(results['prod_samples'], bins=40, color='lightgreen',
                 alpha=0.7, edgecolor='black')
    axes[2].axvline(results['prod_params'][1], color='red', linestyle='--',
                    linewidth=2, label='Modo')
    axes[2].set_xlabel('Factor Producción', fontweight='bold')
    axes[2].set_ylabel('Frecuencia', fontweight='bold')
    axes[2].set_title('Distribución Producción', fontweight='bold')
    axes[2].legend()
    axes[2].grid(True, alpha=0.3)

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"✓ Distribuciones de entrada guardadas en: {save_path}")

    plt.show()


def generate_analysis_report(results: Dict[str, Any]):
    """
    Genera un reporte de análisis respondiendo las preguntas clave.
    """
    print(f"\n{'='*80}")
    print(f"ANÁLISIS DEL PROYECTO BAJO INCERTIDUMBRE")
    print(f"{'='*80}")

    print("\n1. ¿El proyecto es atractivo bajo incertidumbre?")
    print("─" * 80)

    if results['prob_positive'] >= 0.7 and results['van_mean'] > 0:
        print(f"   SÍ. Con un VAN medio de ${results['van_mean']/1_000_000:.2f}M y una probabilidad")
        print(f"   de {results['prob_positive']:.1%} de obtener VAN positivo, el proyecto muestra")
        print("   atractivo financiero bajo incertidumbre.")
    elif results['prob_positive'] >= 0.5:
        print(f"   MODERADAMENTE. La probabilidad de VAN positivo es {results['prob_positive']:.1%},")
        print(f"   pero existe riesgo considerable (VAN medio: ${results['van_mean']/1_000_000:.2f}M).")
    else:
        print(f"   NO. Con probabilidad de VAN positivo de solo {results['prob_positive']:.1%},")
        print("   el proyecto presenta alto riesgo de destruir valor.")

    print("\n2. ¿Qué tan probable es destruir valor?")
    print("─" * 80)
    print(f"   La probabilidad de obtener VAN < 0 es {results['prob_negative']:.1%}.")
    print(f"   En el peor escenario del percentil 5%, el VAN sería ${results['van_p05']/1_000_000:.2f}M.")

    if results['prob_negative'] < 0.3:
        print("   El riesgo de destruir valor es BAJO.")
    elif results['prob_negative'] < 0.5:
        print("   El riesgo de destruir valor es MODERADO, requiere análisis cuidadoso.")
    else:
        print("   El riesgo de destruir valor es ALTO, desaconsejando la inversión.")

    print("\n3. ¿Se justificaría llevar adelante la inversión?")
    print("─" * 80)

    # Criterios de decisión
    van_positive = results['van_mean'] > 0
    prob_high = results['prob_positive'] >= 0.6
    p05_acceptable = results['van_p05'] > -10_000_000  # Pérdida máxima aceptable

    if van_positive and prob_high and p05_acceptable:
        print("   SÍ SE JUSTIFICA. El proyecto cumple con criterios de VAN positivo esperado,")
        print(f"   alta probabilidad de éxito ({results['prob_positive']:.1%}), y pérdida máxima")
        print(f"   controlada (P5: ${results['van_p05']/1_000_000:.2f}M). Se recomienda proceder")
        print("   con la inversión, implementando estrategias de mitigación de riesgo.")
    elif van_positive and prob_high:
        print("   PROBABLEMENTE SÍ. El VAN esperado es positivo y la probabilidad de éxito")
        print("   es aceptable, aunque el percentil 5% muestra pérdidas significativas.")
        print("   Se recomienda evaluar estrategias de cobertura de riesgo.")
    else:
        print("   NO SE JUSTIFICA en las condiciones actuales. El proyecto no cumple con")
        print("   los criterios mínimos de rentabilidad esperada y/o control de riesgo.")
        print("   Se sugiere revisar supuestos o buscar mejoras operativas/comerciales.")

    print(f"\n{'='*80}")


def main():
    """
    Función principal que ejecuta la simulación completa y genera reportes.
    """
    # Configuración de la simulación
    N_SIMULATIONS = 10000  # Usar 10,000 para mayor precisión

    # Parámetros de distribuciones triangulares (actualizado con nuevos escenarios)
    PRICE_PARAMS = (480, 800, 960)      # US$/TM (Pesimista, Esperado, Optimista)
    COST_PARAMS = (288, 320, 352)       # US$/TM (Optimista, Esperado, Pesimista)
    PROD_PARAMS = (0.90, 1.00, 1.05)    # Factor multiplicador (180K/200K/210K TM)

    # Ejecutar simulación
    results = run_monte_carlo_simulation(
        n_simulations=N_SIMULATIONS,
        price_params=PRICE_PARAMS,
        cost_params=COST_PARAMS,
        prod_params=PROD_PARAMS,
        random_seed=42  # Para reproducibilidad
    )

    # Imprimir resultados
    print_simulation_results(results)

    # Generar gráficos
    print(f"\n{'='*80}")
    print("GENERANDO GRÁFICOS")
    print(f"{'='*80}")

    plot_van_histogram(results, save_path='histograma_van.png')
    plot_input_distributions(results, save_path='distribuciones_entrada.png')

    # Generar análisis
    generate_analysis_report(results)

    print(f"\n{'='*80}")
    print("SIMULACIÓN COMPLETADA")
    print(f"{'='*80}\n")


if __name__ == "__main__":
    main()
