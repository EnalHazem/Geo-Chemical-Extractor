TEST_TYPES = {
    "atterberg": {
        "display_name": "Atterberg Limits",
        "title_keyword": "Casagrande Plasticity Chart",
        "description": "Casagrande Plasticity Chart / Atterberg Limits test with liquid limit, plastic limit, water content, etc.",
        "fields": {
            "borehole": {"label": "Borehole", "type": "string", "desc": "Borehole number/ID"},
            "depth_m": {"label": "Depth (m)", "type": "number", "desc": "Sample depth in meters"},
            "soil_classification": {"label": "Soil Classification", "type": "string", "desc": "Soil group name/symbol (e.g., CL-ML, Silty Clay)"},
            "ll_pct": {"label": "L.L. (%)", "type": "number", "desc": "Liquid Limit percentage"},
            "pl_pct": {"label": "P.L. (%)", "type": "number", "desc": "Plastic Limit percentage"},
            "sl_pct": {"label": "S.L. (%)", "type": "number", "desc": "Shrinkage Limit percentage"},
            "pi_pct": {"label": "P.I. (%)", "type": "number", "desc": "Plasticity Index percentage"},
            "wc_pct": {"label": "wc (%)", "type": "number", "desc": "Water/Moisture Content percentage"},
            "ci": {"label": "Consistency Index (CI)", "type": "number", "desc": "Consistency Index value"},
            "soil_consistency": {"label": "Soil Consistency", "type": "string", "desc": "Soil consistency state (e.g., Hard, Stiff, Soft)"}
        }
    },
    "chemical_water": {
        "display_name": "Chemical Water Compounds",
        "title_keyword": "CHEMICAL WATER COMPOUNDS",
        "description": "Chemical test table for dissolved minerals, salinity, sulphate, and pH in water/soil extract.",
        "fields": {
            "borehole": {"label": "BH", "type": "string", "desc": "Borehole number/ID"},
            "depth_m": {"label": "Depth (m)", "type": "number", "desc": "Depth in meters"},
            "total_soluble_salts_ppm": {"label": "Total Soluble Salts (ppm)", "type": "number", "desc": "Total mineral soluble salts in ppm"},
            "salinity_nacl_ppm": {"label": "Salinity as NaCl (ppm)", "type": "number", "desc": "Salinity as sodium chloride in ppm"},
            "sulphate_so3_ppm": {"label": "Sulphate as SO3 (ppm)", "type": "number", "desc": "Sulphate as sulphur trioxide in ppm"},
            "ph_value": {"label": "pH Value", "type": "number", "desc": "pH value"}
        }
    },
    "ucs": {
        "display_name": "Unconfined Compressive Strength",
        "title_keyword": "Unconfined Compressive Strength",
        "description": "Unconfined Compressive Strength (UCS) test report showing strength and modulus values below a stress-strain curve.",
        "fields": {
            "borehole": {"label": "Borehole / Pit No.", "type": "string", "desc": "Borehole or test pit identifier"},
            "depth_m": {"label": "Depth (m)", "type": "number", "desc": "Sample depth in meters"},
            "sample_description": {"label": "Sample Description", "type": "string", "desc": "Lithology/rock/soil description (e.g., Oolitic Limestone)"},
            "hardness_classification": {"label": "Hardness Classification", "type": "string", "desc": "Hardness grade (e.g., Weak, Moderately Weak)"},
            "test_condition": {"label": "Test Condition", "type": "string", "desc": "Dry or Wet state"},
            "bulk_density_gm_cm3": {"label": "Bulk Density (gm/cm3)", "type": "number", "desc": "Bulk density in grams per cubic centimeter"},
            "qu_kg_cm2": {"label": "qu (kg/cm2)", "type": "number", "desc": "Unconfined compressive strength result"},
            "er_kg_cm2": {"label": "Er (kg/cm2)", "type": "number", "desc": "Modulus of elasticity result"}
        }
    }
}