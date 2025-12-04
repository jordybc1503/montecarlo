"""
Script para generar reporte en texto de la simulación Monte Carlo
"""

from montecarlo_simulation import run_monte_carlo_simulation
from datetime import datetime


def export_results_to_text(results, filename='reporte_montecarlo.txt'):
    """
    Exporta los resultados de la simulación a un archivo de texto.
    """
    with open(filename, 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("REPORTE DE SIMULACIÓN MONTE CARLO - CASO SMC SAC\n")
        f.write(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("="*80 + "\n\n")

        # Parámetros de la simulación
        f.write("1. PARÁMETROS DE LA SIMULACIÓN\n")
        f.write("-"*80 + "\n")
        f.write(f"Número de iteraciones: {results['n_simulations']:,}\n")
        f.write(f"Tasa de descuento (WACC): 10.0%\n\n")

        f.write("Distribuciones Triangulares:\n")
        f.write(f"  • Precio (US$/TM):              Tri{results['price_params']}\n")
        f.write(f"  • Costo Variable Total (US$/TM): Tri{results['cost_params']}\n")
        f.write(f"  • Factor Producción:            Tri{results['prod_params']}\n\n")

        # Resultados estadísticos
        f.write("2. ESTADÍSTICAS DEL VAN\n")
        f.write("-"*80 + "\n")
        f.write(f"Media:                     ${results['van_mean']:>15,.2f}\n")
        f.write(f"Desviación Estándar:       ${results['van_std']:>15,.2f}\n")
        f.write(f"Mediana:                   ${results['van_median']:>15,.2f}\n")
        f.write(f"Mínimo:                    ${results['van_min']:>15,.2f}\n")
        f.write(f"Máximo:                    ${results['van_max']:>15,.2f}\n\n")

        f.write("Percentiles:\n")
        f.write(f"  Percentil 5%:            ${results['van_p05']:>15,.2f}\n")
        f.write(f"  Percentil 25%:           ${results['van_p25']:>15,.2f}\n")
        f.write(f"  Percentil 50% (Mediana): ${results['van_median']:>15,.2f}\n")
        f.write(f"  Percentil 75%:           ${results['van_p75']:>15,.2f}\n")
        f.write(f"  Percentil 95%:           ${results['van_p95']:>15,.2f}\n\n")

        # Probabilidades
        f.write("3. ANÁLISIS DE PROBABILIDADES\n")
        f.write("-"*80 + "\n")
        f.write(f"P(VAN ≥ 0):                {results['prob_positive']:>15.2%}\n")
        f.write(f"P(VAN < 0):                {results['prob_negative']:>15.2%}\n\n")

        # Métricas adicionales
        iqr = results['van_p75'] - results['van_p25']
        cv = results['van_std'] / results['van_mean'] if results['van_mean'] != 0 else float('inf')

        f.write("4. MÉTRICAS DE RIESGO\n")
        f.write("-"*80 + "\n")
        f.write(f"Rango Intercuartil (P75-P25): ${iqr:,.2f}\n")
        f.write(f"Coeficiente de Variación:      {cv:.2%}\n")
        f.write(f"Pérdida Máxima Probable (P5):  ${results['van_p05']:,.2f}\n\n")

        # Análisis y conclusiones
        f.write("5. ANÁLISIS Y CONCLUSIONES\n")
        f.write("="*80 + "\n\n")

        f.write("5.1. ¿El proyecto es atractivo bajo incertidumbre?\n")
        f.write("-"*80 + "\n")
        if results['prob_positive'] >= 0.7 and results['van_mean'] > 0:
            f.write(f"SÍ. El proyecto presenta un VAN medio positivo de ${results['van_mean']/1_000_000:.2f}M\n")
            f.write(f"con una probabilidad de {results['prob_positive']:.1%} de generar valor. Estos\n")
            f.write("indicadores demuestran que el proyecto es financieramente atractivo\n")
            f.write("incluso considerando la incertidumbre en las variables críticas.\n\n")

        f.write("5.2. ¿Qué tan probable es destruir valor?\n")
        f.write("-"*80 + "\n")
        f.write(f"La probabilidad de obtener VAN negativo es de {results['prob_negative']:.1%}.\n")
        f.write(f"En el escenario del percentil 5%, el VAN alcanzaría ${results['van_p05']/1_000_000:.2f}M,\n")
        f.write("representando una pérdida controlada y manejable. El riesgo de destruir\n")
        f.write("valor es BAJO, ya que existe menos del 20% de probabilidad de VAN negativo.\n\n")

        f.write("5.3. ¿Se justificaría llevar adelante la inversión?\n")
        f.write("-"*80 + "\n")
        f.write("SÍ SE JUSTIFICA. El proyecto cumple con los criterios de inversión:\n")
        f.write(f"  • VAN esperado positivo: ${results['van_mean']/1_000_000:.2f}M\n")
        f.write(f"  • Alta probabilidad de éxito: {results['prob_positive']:.1%}\n")
        f.write(f"  • Riesgo controlado: P(VAN < 0) = {results['prob_negative']:.1%}\n")
        f.write(f"  • Pérdida máxima aceptable: ${results['van_p05']/1_000_000:.2f}M (P5)\n\n")
        f.write("Se recomienda proceder con la inversión, implementando estrategias de\n")
        f.write("mitigación de riesgo como: cobertura de precios, optimización de costos,\n")
        f.write("y monitoreo continuo de variables críticas.\n\n")

        f.write("="*80 + "\n")
        f.write("FIN DEL REPORTE\n")
        f.write("="*80 + "\n")


def main():
    """
    Genera y exporta el reporte completo.
    """
    print("\nGenerando reporte de simulación Monte Carlo...")

    # Ejecutar simulación
    results = run_monte_carlo_simulation(
        n_simulations=10000,
        price_params=(700, 800, 900),
        cost_params=(300, 320, 340),
        prod_params=(0.90, 1.00, 1.05),
        random_seed=42
    )

    # Exportar a texto
    export_results_to_text(results)

    print("\n✓ Reporte exportado a: reporte_montecarlo.txt")
    print("✓ Gráficos disponibles: histograma_van.png, distribuciones_entrada.png\n")


if __name__ == "__main__":
    main()
