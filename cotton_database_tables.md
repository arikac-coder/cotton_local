# Cotton Database Tables

**Legend:** `PK` = primary key (autoincrement). Values shown as `= "x"` are predetermined or example values.

## Contents

- [Informative lists and metadata](#informative-lists-and-metadata): COLLABORATOR, STATE, INSTITUTION, SITE, STUDY, EXPERIMENT_TYPE, VARIETY, FUNGICIDE, PGR
- [Trial data](#trial-data): TRIAL, PLOT, FUNG_TRT, N_TRT, PGR_TRT, AGRONOMY
- [Response data](#response-data): DISEASE_RESPONSE, YIELD_RESPONSE, PLANT_RESPONSE
- [Data entry structure](#data-entry-structure)

---

## Informative lists and metadata

### COLLABORATOR

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `FIRST_NAME` | | |
| `LAST_NAME` | | |
| `INSTITUTION_ID` | FK → INSTITUTION | |
| `STATE_ID` | FK → STATE | |
| `EMAIL` | | |

### STATE

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `NAME` | | |
| `ABBREVIATION` | | |
| `FP_CODE` | | |

### INSTITUTION

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `NAME` | | |
| `STATE_ID` | FK → STATE | |

### SITE

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `FARM_NAME` | | |
| `INSTITUTION_ID` | FK → INSTITUTION | |
| `LAT` | | |
| `LON` | | |
| `EXP_TYPE` | | |
| `SITE_CODE` | | |
| `SITE_NAME` | | |
| `STATE_ID` | FK → STATE | |

### STUDY

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `NAME` | | |
| `START_YEAR` | | |
| `END_YEAR` | | |

### EXPERIMENT_TYPE

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `DESCRIPTION` | | |

### VARIETY

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `VARIETY` | | |
| `TS_RESISTANCE` | | |
| `AM_RESISTANCE` | | |
| `EXPECTED_TURNOUT` | | |

### FUNGICIDE

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `PRODUCT` | | |
| `ACTIVE_INGREDIENTS` | list | |

### PGR

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `PRODUCT` | | = "Pix" |
| `ACTIVE_INGREDIENTS` | list | = "Mepiquat chloride" |

---

## Trial data

### TRIAL

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `STUDY_ID` | FK → STUDY | |
| `YEAR` | | |
| `SITE_ID` | FK → SITE; UNIQUE, NOT NULL | |
| `COLLAB_ID` | FK → COLLABORATOR | |
| `EXP_TYPE` | | |

### Plot level data

### PLOT

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `STUDY_ID` | FK → STUDY | |
| `YEAR` | | |
| `SITE_ID` | FK → SITE | |
| `PLOT_NUM` | | |
| `PLOT_LEN_FT` | | |
| `PLOT_WID_FT` | | |
| `ROW_SPACING_IN` | | |
| `VARIETY` | | |

### FUNG_TRT

Fungicide applications are recorded as up to four date/rate pairs.

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `STUDY_ID` | FK → STUDY | |
| `YEAR` | | |
| `SITE_ID` | FK → SITE | |
| `PLOT_NUM` | | |
| `BLOCK` | | |
| `PRODUCT` | | |
| `FUNG_DATE_1` … `FUNG_DATE_4` | | |
| `FUNG_RATE_1` … `FUNG_RATE_4` | | |
| `RATE_UNIT` | | = "fl oz/a" |

### N_TRT

Nitrogen applications are recorded as up to two date/rate pairs.

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `STUDY_ID` | FK → STUDY | = NXF |
| `YEAR` | | |
| `SITE_ID` | FK → SITE | |
| `PLOT_NUM` | | |
| `BLOCK` | | |
| `TOTAL_RATE` | | |
| `N_DATE_1`, `N_DATE_2` | | |
| `N_RATE_1`, `N_RATE_2` | | |
| `RATE_UNIT` | | = "kg/ha" |

### PGR_TRT

Plant growth regulator applications are recorded as up to three date/rate pairs.

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `STUDY_ID` | FK → STUDY | = TS_REGIONAL |
| `YEAR` | | |
| `SITE_ID` | FK → SITE | |
| `PLOT_NUM` | | |
| `BLOCK` | | |
| `PRODUCT` | | |
| `PGR_DATE_1` … `PGR_DATE_3` | | |
| `PGR_RATE_1` … `PGR_RATE_3` | | |
| `RATE_UNIT` | | = "oz/a" |

### AGRONOMY

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `STUDY_ID` | FK → STUDY | |
| `YEAR` | | |
| `SITE_ID` | FK → SITE | |
| `CANOPY_CLOSURE` | 0–100 | |
| `FIRST_FLOWER` | | |
| `FIRST_OPEN_BOLL` | | |
| `HARVEST_DATE` | | |
| `PLANT_DATE` | | |
| `IRRIGATION` | | |

---

## Response data

### DISEASE_RESPONSE

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `STUDY_ID` | FK → STUDY | |
| `YEAR` | | |
| `SITE_ID` | FK → SITE | |
| `PLOT_NUM` | | |
| `OBS_DATE` | | |
| `DEFOLIATION` | 0–100 | |
| `LSC_INC` | 0–100 | |
| `LSC_SEV` | 0–100 | |
| `TLS_INC` | 0–100 | |
| `TLS_SEV` | 0–100 | |
| `ARM_INC` | 0–100 | |
| `ARM_SEV` | 0–100 | |

### YIELD_RESPONSE

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `STUDY_ID` | FK → STUDY | |
| `YEAR` | | |
| `SITE_ID` | FK → SITE | |
| `PLOT_NUM` | | |
| `SEED_YIELD_LB_PLOT` | | |
| `SEED_YIELD_LB_A` | | |
| `TURNOUT` | | |
| `LINT_YIELD_LB_PLOT` | | |
| `LINT_YIELD_LB_A` | | |

### PLANT_RESPONSE

| Column | Type / Restriction | Default / Example |
|---|---|---|
| `ID` | PK (autoincrement) | |
| `STUDY_ID` | FK → STUDY | |
| `YEAR` | | |
| `SITE_ID` | FK → SITE | |
| `PLOT_NUM` | | |
| `CANOPY_CLOSURE` | 0–100 | |

---

## Data entry structure

| Section | Contents |
|---|---|
| **Trial form** | Year, Site, State, Cooperator, Study, Trial-level agronomy |
| **Plot treatments** | Variety by plot; fungicide treatment by plot |
| **Responses** | Disease response by plot and observation date; yield response by plot; plant response by plot and observation date |
