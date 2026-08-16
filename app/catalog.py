"""Canonical SKU list — mirrors docs/medicine_list.md."""

MEDICINES = [
    {"generic_name": "Metformin 500mg", "brands": ["Glycomet", "Glucophage"], "category": "diabetes"},
    {"generic_name": "Metformin 1000mg", "brands": ["Glycomet", "Glycomet-1000"], "category": "diabetes"},
    {"generic_name": "Insulin Glargine", "brands": ["Basalog", "Lantus"], "category": "diabetes"},
    {"generic_name": "Insulin Aspart", "brands": ["Novomix", "NovoMix", "Fiasp"], "category": "diabetes"},
    {"generic_name": "Levothyroxine 25mcg", "brands": ["Thyronorm", "Eltroxin"], "category": "thyroid"},
    {"generic_name": "Levothyroxine 50mcg", "brands": ["Thyronorm", "Eltroxin"], "category": "thyroid"},
    {"generic_name": "Levothyroxine 100mcg", "brands": ["Thyronorm", "Eltroxin"], "category": "thyroid"},
    {"generic_name": "Amlodipine 5mg", "brands": ["Amlong", "Amlodac"], "category": "cardiac"},
    {"generic_name": "Atorvastatin 10mg", "brands": ["Atorva", "Storvas"], "category": "cardiac"},
    {"generic_name": "Atorvastatin 20mg", "brands": ["Atorva", "Storvas"], "category": "cardiac"},
    {"generic_name": "Telmisartan 40mg", "brands": ["Telma", "Telsartan"], "category": "cardiac"},
    {"generic_name": "Telmisartan 80mg", "brands": ["Telma", "Telsartan"], "category": "cardiac"},
    {"generic_name": "Azithromycin 500mg", "brands": ["Azithral", "Azee"], "category": "antibiotic"},
    {"generic_name": "Amoxicillin 500mg", "brands": ["Mox", "Novamox"], "category": "antibiotic"},
    {"generic_name": "Amoxicillin Clavulanic Acid 625mg", "brands": ["Augmentin", "Moxikind-CV", "Moxikind"], "category": "antibiotic"},
    {"generic_name": "Losartan 50mg", "brands": ["Losar", "Repace"], "category": "cardiac"},
    {"generic_name": "Pantoprazole 40mg", "brands": ["Pan", "Pantocid"], "category": "buffer"},
    {"generic_name": "Clopidogrel 75mg", "brands": ["Clopilet", "Deplatt"], "category": "cardiac"},
    {"generic_name": "Rosuvastatin 10mg", "brands": ["Rosuvas", "Crestor"], "category": "cardiac"},
    {"generic_name": "Glimepiride 1mg", "brands": ["Amaryl", "Glimestar"], "category": "diabetes"},
]

SEARCH_URLS = {
    "1mg": "https://www.1mg.com/search/all?name={q}",
    "pharmeasy": "https://pharmeasy.in/search/all?name={q}",
    "netmeds": "https://www.netmeds.com/catalogsearch/result?q={q}",
    "apollo": "https://www.apollopharmacy.in/search-medicine/{q}",
}
