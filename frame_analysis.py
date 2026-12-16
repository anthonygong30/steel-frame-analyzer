import os
import math
import matplotlib.pyplot as plt
from anastruct import SystemElements

# Create output folder for charts
os.makedirs("images", exist_ok=True)

# ==============================================================================
# 1. CONSTANTS & AISC STEEL CATALOG (ASTM A992 Steel, SI Units)
# ==============================================================================
E = 200e6                        # Young's Modulus (kN/m^2) = 200 GPa
FY_MPA = 345.0                   # Yield Strength (MPa) = 50 ksi
ALLOWABLE_STRESS = 0.6 * FY_MPA  # Simplified ASD Bending Limit = 207.0 MPa

# Approximate AISC W-shape properties (A in m^2, I in m^4, Sx in m^3, weight in kg/m)
SECTIONS = {
    "W10x19": {"A": 0.003626, "I": 4.01e-5, "Sx": 3.08e-4, "wt": 28.3},
    "W12x22": {"A": 0.004181, "I": 6.49e-5, "Sx": 4.16e-4, "wt": 32.7},
    "W12x26": {"A": 0.004935, "I": 8.49e-5, "Sx": 5.47e-4, "wt": 38.7},
    "W14x30": {"A": 0.005710, "I": 1.21e-4, "Sx": 6.88e-4, "wt": 44.6},
    "W14x38": {"A": 0.007226, "I": 1.60e-4, "Sx": 8.95e-4, "wt": 56.5},
    "W16x40": {"A": 0.007613, "I": 2.16e-4, "Sx": 1.06e-3, "wt": 59.5},
    "W16x50": {"A": 0.009484, "I": 2.74e-4, "Sx": 1.33e-3, "wt": 74.4},
    "W18x55": {"A": 0.010450, "I": 3.70e-4, "Sx": 1.61e-3, "wt": 81.8},
}

BRACE_SEC = {"name": "L3x3x1/4", "A": 0.000929, "wt": 7.3}

# Illustrative equivalent lateral wind loads (kN) for default 2-story benchmark
DEFAULT_WIND_ZONES = {
    "Inland (Moderate Wind)":   [18.0, 12.0],
    "Coastal (Hurricane Zone)": [36.0, 24.0],
}


# ==============================================================================
# 2. HELPER FUNCTIONS FOR SAFE USER INPUT
# ==============================================================================
def get_float_input(prompt, default):
    raw = input(f"{prompt} [default: {default}]: ").strip()
    if not raw:
        return default
    try:
        val = float(raw)
        return val if val > 0 else default
    except ValueError:
        print(f"  Invalid number. Using default ({default}).")
        return default


def get_int_input(prompt, default, min_val=1, max_val=6):
    raw = input(f"{prompt} [default: {default}]: ").strip()
    if not raw:
        return default
    try:
        val = int(raw)
        if min_val <= val <= max_val:
            return val
        print(f"  Please keep between {min_val} and {max_val}. Using default ({default}).")
        return default
    except ValueError:
        print(f"  Invalid integer. Using default ({default}).")
        return default


# ==============================================================================
# 3. HAND-CALCULATION VERIFICATION (Cantilever Column Benchmark)
# ==============================================================================
def run_verification():
    P = 25.0   # Tip load (kN)
    L = 4.0    # Column height (m)
    sec = SECTIONS["W12x26"]
    EA = E * sec["A"]
    EI = E * sec["I"]

    hand_mm = ((P * (L ** 3)) / (3.0 * EI)) * 1000.0

    ss = SystemElements(EA=EA, EI=EI)
    ss.add_element(location=[[0, 0], [0, L]])
    ss.add_support_fixed(node_id=ss.find_node_id([0, 0]))
    ss.point_load(node_id=ss.find_node_id([0, L]), Fx=P)
    ss.solve()
    fea_mm = abs(ss.get_node_displacements(ss.find_node_id([0, L]))["ux"]) * 1000.0

    pct_diff = abs(fea_mm - hand_mm) / hand_mm * 100.0

    print("\n" + "=" * 75)
    print("FEA BENCHMARK VERIFICATION (Fixed Cantilever Column, W12x26)")
    print("=" * 75)
    print(f"Hand Calculation (PL^3 / 3EI): {hand_mm:.4f} mm")
    print(f"anaStruct FEA Result:          {fea_mm:.4f} mm")
    print(f"Percent Difference:            {pct_diff:.4f}%\n")


# ==============================================================================
# 4. MULTI-STORY PORTAL FRAME ANALYZER
# ==============================================================================
def analyze_frame(section_name, braced, n_stories, h_story, span, wind_loads):
    sec = SECTIONS[section_name]
    EA = E * sec["A"]
    EI = E * sec["I"]
    total_h = n_stories * h_story
    drift_limit_mm = (total_h * 1000.0) / 400.0

    ss = SystemElements(EA=EA, EI=EI)
    main_element_ids = []
    beam_ids = []

    # Build stories dynamically from bottom to top
    for s in range(n_stories):
        y_bot = s * h_story
        y_top = (s + 1) * h_story

        c_left = ss.add_element(location=[[0, y_bot], [0, y_top]])
        c_right = ss.add_element(location=[[span, y_bot], [span, y_top]])
        beam = ss.add_element(location=[[0, y_top], [span, y_top]])

        main_element_ids.extend([c_left, c_right, beam])
        beam_ids.append(beam)

        if braced:
            EA_brace = E * BRACE_SEC["A"]
            ss.add_truss_element(location=[[0, y_bot], [span, y_top]], EA=EA_brace)
            ss.add_truss_element(location=[[span, y_bot], [0, y_top]], EA=EA_brace)

    # Calculate total steel weight (kg)
    total_weight = (2 * n_stories * h_story + n_stories * span) * sec["wt"]
    if braced:
        brace_len = math.hypot(span, h_story)
        total_weight += (2 * n_stories * brace_len) * BRACE_SEC["wt"]

    # Fixed base supports at ground level
    ss.add_support_fixed(node_id=ss.find_node_id([0, 0]))
    ss.add_support_fixed(node_id=ss.find_node_id([span, 0]))

    # Gravity loads: 20 kN/m on interior floors, 15 kN/m on the roof
    for idx, b_id in enumerate(beam_ids):
        q_val = -15.0 if idx == n_stories - 1 else -20.0
        ss.q_load(q=q_val, element_id=b_id)

    # Lateral wind loads at each story level
    for s in range(n_stories):
        y_top = (s + 1) * h_story
        ss.point_load(node_id=ss.find_node_id([0, y_top]), Fx=wind_loads[s])

    ss.solve()

    # Roof lateral drift (mm)
    roof_node = ss.find_node_id([span, total_h])
    drift_mm = abs(ss.get_node_displacements(roof_node)["ux"]) * 1000.0

    # Peak bending moment (kNm) across main frame members only
    max_moment = 0.0
    for el in ss.get_element_results():
        if el["id"] in main_element_ids:
            m_peak = max(abs(el.get("Mmax") or 0.0), abs(el.get("Mmin") or 0.0))
            if m_peak > max_moment:
                max_moment = m_peak

    # Peak bending stress (MPa)
    max_stress_mpa = (max_moment / sec["Sx"]) / 1000.0

    passes_all = (drift_mm <= drift_limit_mm) and (max_stress_mpa <= ALLOWABLE_STRESS)

    return {
        "ss": ss,
        "section": section_name,
        "braced": braced,
        "weight_kg": total_weight,
        "drift_mm": drift_mm,
        "drift_limit_mm": drift_limit_mm,
        "stress_mpa": max_stress_mpa,
        "pass": passes_all,
    }


def run_optimization_suite(title, n_stories, h_story, span, wind_loads):
    drift_limit = (n_stories * h_story * 1000.0) / 400.0
    print("=" * 85)
    print(f"OPTIMIZATION: {title}")
    print(f"Geometry: {n_stories} stories x {h_story} m height, {span} m span | Drift Limit (H/400): {drift_limit:.1f} mm")
    print("=" * 85)
    print(f"{'Section':<8} | {'System':<9} | {'Weight (kg)':>11} | {'Drift (mm)':>10} | {'Stress (MPa)':>12} | {'Status':>6}")
    print("-" * 85)

    runs = []
    for braced in [False, True]:
        sys_label = "Braced" if braced else "Unbraced"
        for sec_name in SECTIONS:
            res = analyze_frame(sec_name, braced, n_stories, h_story, span, wind_loads)
            runs.append(res)
            status = "PASS" if res["pass"] else "FAIL"
            print(
                f"{sec_name:<8} | {sys_label:<9} | {res['weight_kg']:>11.1f} | "
                f"{res['drift_mm']:>10.2f} | {res['stress_mpa']:>12.1f} | {status:>6}"
            )

    passing_u = [r for r in runs if not r["braced"] and r["pass"]]
    passing_b = [r for r in runs if r["braced"] and r["pass"]]
    best_u = min(passing_u, key=lambda r: r["weight_kg"]) if passing_u else None
    best_b = min(passing_b, key=lambda r: r["weight_kg"]) if passing_b else None

    print("-" * 85)
    if best_u:
        print(f"Lightest Passing Unbraced: {best_u['section']} ({best_u['weight_kg']:.1f} kg, {best_u['drift_mm']:.2f} mm)")
    else:
        print("Lightest Passing Unbraced: NONE (All tested sections failed)")
    if best_b:
        print(f"Lightest Passing Braced:   {best_b['section']} ({best_b['weight_kg']:.1f} kg, {best_b['drift_mm']:.2f} mm)")
    else:
        print("Lightest Passing Braced:   NONE (All tested sections failed)")
    if best_u and best_b:
        saved_kg = best_u["weight_kg"] - best_b["weight_kg"]
        saved_pct = (saved_kg / best_u["weight_kg"]) * 100.0
        print(f"--> Bracing Steel Savings: {saved_kg:.1f} kg ({saved_pct:.1f}% lighter)\n")
    else:
        print()

    return runs


def save_tradeoff_plot(runs, title, filename):
    u_runs = [r for r in runs if not r["braced"]]
    b_runs = [r for r in runs if r["braced"]]
    drift_limit = runs[0]["drift_limit_mm"]

    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.scatter(
        [r["weight_kg"] for r in u_runs],
        [r["drift_mm"] for r in u_runs],
        color="#1f77b4", s=80, label="Unbraced Moment Frame", zorder=3
    )
    ax.scatter(
        [r["weight_kg"] for r in b_runs],
        [r["drift_mm"] for r in b_runs],
        color="#2ca02c", s=80, marker="s", label="Cross-Braced Frame (L3x3x1/4)", zorder=3
    )

    for r in runs:
        ax.annotate(
            r["section"],
            (r["weight_kg"], r["drift_mm"]),
            textcoords="offset points", xytext=(6, 4), fontsize=8
        )

    ax.axhline(drift_limit, color="red", linestyle="--", linewidth=1.5, label=f"H/400 Drift Limit ({drift_limit:.1f} mm)")
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_xlabel("Total Steel Weight (kg)", fontsize=10)
    ax.set_ylabel("Roof Lateral Drift (mm)", fontsize=10)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend()
    fig.savefig(filename, dpi=300, bbox_inches="tight")
    plt.close(fig)


# ==============================================================================
# 5. INTERACTIVE MENU
# ==============================================================================
if __name__ == "__main__":
    print("\n=== 2D STEEL PORTAL FRAME OPTIMIZER ===")
    print("1. Default Portfolio Benchmark (2-Story, Inland vs. Coastal Wind)")
    print("2. Custom Building & Wind Mode (Interactive Inputs)")
    mode = input("Select mode (1 or 2) [default: 1]: ").strip()

    run_verification()

    if mode == "2":
        print("\n--- Custom Building Setup (Press Enter to keep defaults) ---")
        n_stories = get_int_input("Number of stories (1-6)", 2, min_val=1, max_val=6)
        h_story = get_float_input("Story height in meters", 4.0)
        span = get_float_input("Bay span in meters", 6.0)
        wind_floor = get_float_input("Lateral wind load per interior floor in kN", 30.0)

        # Roof carries half the tributary wind height of an interior floor
        wind_loads = [wind_floor] * (n_stories - 1) + [wind_floor * 0.5]

        custom_runs = run_optimization_suite(
            f"Custom {n_stories}-Story Frame (Wind={wind_floor} kN/floor)",
            n_stories, h_story, span, wind_loads
        )
        save_tradeoff_plot(
            custom_runs,
            f"Steel Weight vs. Roof Drift ({n_stories}-Story Custom Frame)",
            "images/custom_tradeoff_weight_vs_drift.png"
        )
        print("Saved custom chart to 'images/custom_tradeoff_weight_vs_drift.png'.")

    else:
        all_results = {}
        for zone_name, loads in DEFAULT_WIND_ZONES.items():
            all_results[zone_name] = run_optimization_suite(zone_name, 2, 4.0, 6.0, loads)

        coastal_runs = all_results["Coastal (Hurricane Zone)"]
        save_tradeoff_plot(
            coastal_runs,
            "Steel Weight vs. Roof Lateral Drift (Coastal Hurricane Wind Zone)",
            "images/tradeoff_weight_vs_drift.png"
        )

        # Save Unbraced vs. Braced W12x26 comparison plots
        coastal_u_w12 = next(r for r in coastal_runs if not r["braced"] and r["section"] == "W12x26")["ss"]
        coastal_b_w12 = next(r for r in coastal_runs if r["braced"] and r["section"] == "W12x26")["ss"]

        fig2 = coastal_u_w12.show_displacement(show=False)
        fig2.savefig("images/coastal_unbraced_w12x26_sway.png", dpi=300, bbox_inches="tight")
        plt.close(fig2)

        fig3 = coastal_b_w12.show_displacement(show=False)
        fig3.savefig("images/coastal_braced_w12x26_sway.png", dpi=300, bbox_inches="tight")
        plt.close(fig3)

        fig4 = coastal_b_w12.show_bending_moment(show=False)
        fig4.savefig("images/coastal_braced_w12x26_moment.png", dpi=300, bbox_inches="tight")
        plt.close(fig4)

        print("All 4 portfolio charts saved to the 'images/' folder.")