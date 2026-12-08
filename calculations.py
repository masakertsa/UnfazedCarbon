"""
UnfazedCarbon: Parametric Mass Compaction, Thermal Crash-Dump & Charging Calculator
Copyright (c) 2026 masakertsa (MIT License)
"""

import argparse


def calculate_unfazed_carbon(
    target_range_km: float = 450.0,
    baseline_vehicle_mass_kg: float = 2000.0,
    baseline_battery_kwh: float = 75.0,
    baseline_battery_mass_kg: float = 480.0,
    replaced_steel_rails_kg: float = 140.0,
    num_ion_tanks: int = 4,
    tank_volume_l: float = 4.8,
    cacl2_concentration: float = 0.30,
    charge_time_penalty_pct: float = 27.0,
) -> dict:
    # 1. Ion Reservoir Physics (4 x 4.8 L = 19.2 L 30% CaCl2 solution)
    total_ion_volume_l = num_ion_tanks * tank_volume_l
    solution_density_kg_l = 1.28  # ~30% CaCl2 at 20 C (freezing point ~ -40 C)
    total_ion_mass_kg = total_ion_volume_l * solution_density_kg_l
    specific_heat_kj_kgk = 2.75  # kJ/(kg*K) for 30% CaCl2 brine

    # Crash dump thermal sink capacity (50 K temperature rise without boiling; bp ~ 115 C)
    delta_t_crash_k = 50.0
    crash_heat_sink_mj = (total_ion_mass_kg * specific_heat_kj_kgk * delta_t_crash_k) / 1000.0
    crash_heat_sink_kwh = crash_heat_sink_mj / 3.6

    # Maximum theoretical hydrogen content in water fraction (for electrolysis buffer)
    water_mass_kg = total_ion_mass_kg * (1.0 - cacl2_concentration)
    max_h2_yield_kg = water_mass_kg * (2.016 / 18.015)
    h2_chemical_energy_kwh = max_h2_yield_kg * 33.33

    # 2. Iterative Mass Compaction (Snowball Effect for Equivalent Range)
    # Baseline consumption scales roughly with vehicle mass (70% mass-dependent, 30% aero)
    base_consumption_kwh_100km = (baseline_battery_kwh / target_range_km) * 100.0
    structural_cell_specific_energy_kwh_kg = 0.45  # Effective net added mass per kWh inside C/C beams
    dc_dc_and_foil_housing_kg = 17.0

    required_kwh = baseline_battery_kwh
    for _ in range(15):
        added_cc_mass_kg = required_kwh * structural_cell_specific_energy_kwh_kg
        new_system_mass_kg = added_cc_mass_kg + total_ion_mass_kg + dc_dc_and_foil_housing_kg
        new_vehicle_mass_kg = (
            baseline_vehicle_mass_kg
            - baseline_battery_mass_kg
            - replaced_steel_rails_kg
            + new_system_mass_kg
        )
        mass_ratio = new_vehicle_mass_kg / baseline_vehicle_mass_kg
        adjusted_consumption = base_consumption_kwh_100km * (0.30 + 0.70 * mass_ratio)
        required_kwh = (adjusted_consumption * target_range_km) / 100.0

    mass_saved_kg = baseline_vehicle_mass_kg - new_vehicle_mass_kg
    mass_saved_pct = (mass_saved_kg / baseline_vehicle_mass_kg) * 100.0

    # 3. Real-World Charging Time Comparison (10-80% SOC)
    baseline_charge_min = 30.0
    raw_rate_factor = 1.0 + (charge_time_penalty_pct / 100.0)
    capacity_ratio = required_kwh / baseline_battery_kwh
    real_world_charge_min = baseline_charge_min * raw_rate_factor * capacity_ratio
    net_charge_time_diff_pct = ((real_world_charge_min - baseline_charge_min) / baseline_charge_min) * 100.0

    return {
        "total_ion_volume_l": round(total_ion_volume_l, 2),
        "total_ion_mass_kg": round(total_ion_mass_kg, 2),
        "crash_heat_sink_mj": round(crash_heat_sink_mj, 2),
        "crash_heat_sink_kwh": round(crash_heat_sink_kwh, 2),
        "max_h2_yield_kg": round(max_h2_yield_kg, 2),
        "h2_chemical_energy_kwh": round(h2_chemical_energy_kwh, 1),
        "required_kwh": round(required_kwh, 1),
        "new_system_mass_kg": round(new_system_mass_kg, 1),
        "new_vehicle_mass_kg": round(new_vehicle_mass_kg, 1),
        "mass_saved_kg": round(mass_saved_kg, 1),
        "mass_saved_pct": round(mass_saved_pct, 1),
        "real_world_charge_min": round(real_world_charge_min, 1),
        "net_charge_time_diff_pct": round(net_charge_time_diff_pct, 1),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="UnfazedCarbon Parametric Calculator")
    parser.add_argument("--range", type=float, default=450.0, help="Target driving range in km")
    parser.add_argument("--mass", type=float, default=2000.0, help="Baseline EV mass in kg")
    parser.add_argument("--kwh", type=float, default=75.0, help="Baseline EV battery capacity in kWh")
    args = parser.parse_args()

    res = calculate_unfazed_carbon(
        target_range_km=args.range,
        baseline_vehicle_mass_kg=args.mass,
        baseline_battery_kwh=args.kwh,
    )

    print("=== UnfazedCarbon System Summary ===")
    print(f"Ion Buffer Reservoir : {res['total_ion_volume_l']} L ({res['total_ion_mass_kg']} kg)")
    print(f"Crash Dump Heat Sink : {res['crash_heat_sink_mj']} MJ ({res['crash_heat_sink_kwh']} kWh)")
    print(f"Max H2 Electrolysis  : {res['max_h2_yield_kg']} kg ({res['h2_chemical_energy_kwh']} kWh)")
    print(f"Required Pack Size   : {res['required_kwh']} kWh (vs. {args.kwh} kWh baseline)")
    print(f"Total Vehicle Mass   : {res['new_vehicle_mass_kg']} kg (-{res['mass_saved_kg']} kg / -{res['mass_saved_pct']}%)")
    print(f"Real-World 10-80% DC : {res['real_world_charge_min']} min ({res['net_charge_time_diff_pct']:+.1f}% net vs. baseline)")
