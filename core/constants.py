"""Per-dataset eval constants, ported verbatim from ChemX (LLM/src/constants.py).

These define which columns are scored and how each is normalized before matching.
Kept identical to ChemX so our Macro-F1 is directly comparable to the published
single-agent baseline in `metrics/`. Do not "improve" these — fidelity is the point.
"""

DATASETS = ['oxazolidinone', 'benzimidazole', 'cocrystals', 'complexes', 'nanozymes', 'magnetic', 'cytotoxicity', 'seltox', 'synergy']

DATASETS_IDS = {
    'oxazolidinone': 'ai-chem/Oxazolidinones',
    'benzimidazole': 'ai-chem/Benzimidazoles',
    'cocrystals': 'ai-chem/Co-crystals',
    'complexes': 'ai-chem/Complexes',
    'nanozymes': 'ai-chem/Nanozymes',
    'magnetic': 'ai-chem/Nanomag',
    'cytotoxicity': 'ai-chem/Cytotox',
    'seltox': 'ai-chem/SelTox',
    'synergy': 'ai-chem/Synergy',
}

# The chemical fields scored by eval (source/provenance columns are excluded).
EXTRACTED_COLUMNS = {
    'oxazolidinone': ['compound_id', 'smiles', 'target_type', 'target_relation', 'target_value', 'target_units', 'bacteria'],
    'benzimidazole': ['compound_id', 'smiles', 'target_type', 'target_relation', 'target_value', 'target_units', 'bacteria'],
    'cocrystals': ['name_cocrystal', 'ratio_cocrystal', 'name_drug', 'SMILES_drug', 'name_coformer', 'SMILES_coformer', 'photostability_change'],
    'complexes': ['compound_id', 'compound_name', 'SMILES', 'SMILES_type', 'target'],
    'nanozymes': ['formula', 'activity', 'syngony', 'length', 'width', 'depth', 'surface', 'km_value', 'km_unit', 'vmax_value', 'vmax_unit', 'reaction_type', 'c_min', 'c_max', 'c_const', 'c_const_unit', 'ccat_value', 'ccat_unit', 'ph', 'temperature'],
    'magnetic': ["name", "np_core", "np_shell", "core_shell_formula", "np_shell_2", "np_hydro_size", "xrd_scherrer_size", "emic_size", "space_group_core", "space_group_shell", "squid_sat_mag", "squid_rem_mag", "exchange_bias_shift_Oe", "vertical_loop_shift_M_vsl_emu_g", "hc_kOe", "squid_h_max", "zfc_h_meas", "instrument", "fc_field_T", "squid_temperature", "coercivity", "htherm_sar", "mri_r1", "mri_r2"],
    'cytotoxicity': ["material", "shape", "coat_functional_group", "synthesis_method", "surface_charge", "core_nm", "size_in_medium_nm", "hydrodynamic_nm", "potential_mv", "zeta_in_medium_mv", "no_of_cells_cells_well", "human_animal", "cell_source", "cell_tissue", "cell_morphology", "cell_age", "time_hr", "concentration", "test", "test_indicator", "viability_%"],
    'seltox': ["np", "coating", "bacteria", "mdr", "strain", "np_synthesis", "method", "mic_np_µg_ml", "concentration", "zoi_np_mm", "np_size_min_nm", "np_size_max_nm", "np_size_avg_nm", "shape", "time_set_hours", "zeta_potential_mV", "solvent_for_extract", "temperature_for_extract_C", "duration_preparing_extract_min", "precursor_of_np", "concentration_of_precursor_mM", "hydrodynamic_diameter_nm", "ph_during_synthesis"],
    'synergy': ["NP", "bacteria", "strain", "NP_synthesis", "drug", "drug_dose_µg_disk", "NP_concentration_µg_ml", "NP_size_min_nm", "NP_size_max_nm", "NP_size_avg_nm", "shape", "method", "ZOI_drug_mm_or_MIC _µg_ml", "error_ZOI_drug_mm_or_MIC_µg_ml", "ZOI_NP_mm_or_MIC_np_µg_ml", "error_ZOI_NP_mm_or_MIC_np_µg_ml", "ZOI_drug_NP_mm_or_MIC_drug_NP_µg_ml", "error_ZOI_drug_NP_mm_or_MIC_drug_NP_µg_ml", "fold_increase_in_antibacterial_activity", "zeta_potential_mV", "MDR", "FIC", "effect", "time_hr", "coating_with_antimicrobial_peptide_polymers", "combined_MIC", "peptide_MIC", "viability_%", "viability_error"],
}

# Numeric columns get commas converted to periods before matching.
NUMERIC_COLUMNS = {
    'oxazolidinone': ['target_value'],
    'benzimidazole': ['target_value'],
    'cocrystals': [],
    'complexes': ['target'],
    'nanozymes': ['length', 'width', 'depth', 'km_value', 'vmax_value', 'c_min', 'c_max', 'c_const', 'ccat_value', 'ph', 'temperature'],
    'magnetic': ["np_hydro_size", "xrd_scherrer_size", "emic_size", "squid_sat_mag", "squid_rem_mag", "exchange_bias_shift_Oe", "vertical_loop_shift_M_vsl_emu_g", "hc_kOe", "squid_h_max", "zfc_h_meas", "fc_field_T", "squid_temperature", "coercivity", "htherm_sar", "mri_r1", "mri_r2"],
    'cytotoxicity': ["core_nm", "size_in_medium_nm", "hydrodynamic_nm", "potential_mv", "zeta_in_medium_mv", "no_of_cells_cells_well", "time_hr", "concentration", "viability_%"],
    'seltox': ["mdr", "mic_np_µg_ml", "concentration", "zoi_np_mm", "np_size_min_nm", "np_size_max_nm", "np_size_avg_nm", "time_set_hours", "zeta_potential_mV", "temperature_for_extract_C", "duration_preparing_extract_min", "concentration_of_precursor_mM", "hydrodynamic_diameter_nm", "ph_during_synthesis"],
    'synergy': ["drug_dose_µg_disk", "NP_concentration_µg_ml", "NP_size_min_nm", "NP_size_max_nm", "NP_size_avg_nm", "ZOI_drug_mm_or_MIC _µg_ml", "error_ZOI_drug_mm_or_MIC_µg_ml", "ZOI_NP_mm_or_MIC_np_µg_ml", "error_ZOI_NP_mm_or_MIC_np_µg_ml", "ZOI_drug_NP_mm_or_MIC_drug_NP_µg_ml", "error_ZOI_drug_NP_mm_or_MIC_drug_NP_µg_ml", "fold_increase_in_antibacterial_activity", "zeta_potential_mV", "FIC", "time_hr", "combined_MIC", "peptide_MIC", "viability_%", "viability_error"],
}

# SMILES columns get RDKit-canonicalized — but only in the GOLD, per ChemX eval.
SMILES_COLS = {
    'oxazolidinone': ['smiles'],
    'benzimidazole': ['smiles'],
    'cocrystals': ['SMILES_drug', 'SMILES_coformer'],
    'complexes': ['SMILES'],
    'nanozymes': [],
    'magnetic': [],
    'cytotoxicity': [],
    'seltox': [],
    'synergy': [],
}

# Datasets where ChemX appends '.pdf' to the prediction's `pdf` key during eval.
PDF_SUFFIX_DATASETS = ['cytotoxicity', 'seltox', 'synergy', 'magnetic']

# Datasets scored against a fixed article subset stored as src/<ds>_articles.npy in ChemX.
FIXED_ARTICLE_DATASETS = ['magnetic', 'seltox']
