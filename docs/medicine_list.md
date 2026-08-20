# Locked Medicine List — MedGuard

Status: **DRAFT — needs final confirmation against live site listings before Phase 1 collector runs.**
Generic + at least one common Indian brand name given for each, per Phase 0 check.

## Diabetes
| # | Generic | Common brand(s) | Notes |
|---|---------|------------------|-------|
| 1 | Metformin 500mg | Glycomet, Glucophage | very high search volume, good baseline SKU |
| 2 | Metformin 1000mg | Glycomet-1000 | |
| 3 | Insulin Glargine | Basalog, Lantus | generic/branded insulin, publicly listed only |
| 4 | Insulin Aspart | Novomix, Fiasp | |

## Thyroid
| # | Generic | Common brand(s) | Notes |
|---|---------|------------------|-------|
| 5 | Levothyroxine 25mcg | Thyronorm, Eltroxin | |
| 6 | Levothyroxine 50mcg | Thyronorm, Eltroxin | |
| 7 | Levothyroxine 100mcg | Thyronorm, Eltroxin | |

## Cardiac / BP
| # | Generic | Common brand(s) | Notes |
|---|---------|------------------|-------|
| 8 | Amlodipine 5mg | Amlong, Amlodac | |
| 9 | Atorvastatin 10mg | Atorva, Storvas | |
| 10 | Atorvastatin 20mg | Atorva, Storvas | |
| 11 | Telmisartan 40mg | Telma, Telsartan | |
| 12 | Telmisartan 80mg | Telma, Telsartan | |

## Antibiotics
| # | Generic | Common brand(s) | Notes |
|---|---------|------------------|-------|
| 13 | Azithromycin 500mg | Azithral, Azee | 3-tablet strip is common pack size — watch for pack-size mismatches across pharmacies (R5 relevant) |
| 14 | Amoxicillin 500mg | Mox, Novamox | |
| 15 | Amoxicillin + Clavulanic Acid 625mg | Augmentin, Moxikind-CV | combination brand — flag if generic matcher struggles |

## Buffer (add if time allows, to reach ~20-25)
| # | Generic | Common brand(s) | Notes |
|---|---------|------------------|-------|
| 16 | Losartan 50mg | Losar, Repace | BP, alternate to Telmisartan |
| 17 | Pantoprazole 40mg | Pan, Pantocid | very high volume, good stress-test SKU |
| 18 | Clopidogrel 75mg | Clopilet, Deplatt | cardiac, prescription-only — confirm public listing |
| 19 | Rosuvastatin 10mg | Rosuvas, Crestor | statin alternate |
| 20 | Glimepiride 1mg | Amaryl, Glimestar | diabetes, sulfonylurea class |

**Action before Phase 1 collector runs:** manually search each generic + brand name on all 4 target sites, confirm it resolves to a real product page, and strike any SKU that isn't publicly listed on a given pharmacy (record per-pharmacy gaps in `collectors.md`, not silently — the schema matcher expects this).
