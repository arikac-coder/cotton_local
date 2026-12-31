#################### Part 1: Plot Trial Locations ####################
## Let's start by  mapping the states involved in this study
## And adding points for each trial location


#Import libraries
import os
import time

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
import requests
from geopandas.geodataframe import GeoDataFrame

#Get the array of states from the cotton_sites (trials) table
#Load in the file
trials = pd.read_excel("data/cotton_sites.xlsx", header=1)
print(trials.head())

#Fix spelling and stray spaces so names match the Census names
trials['State'] = trials['State'].str.strip().replace({'Tulsa': 'Oklahoma'})

#Create states array and print the number of unique states and their names
states = trials['State'].dropna().unique()
print(len(states), sorted(states))

#Load the US state shape file from Census
shapefile_path = "data/cb_2022_us_state_5m.zip"
states_gdf: GeoDataFrame = gpd.read_file(shapefile_path)

npmti_states = states_gdf[states_gdf['NAME'].isin(states)]

#Any names here did not match a Census state
print("Unmatched states:", set(states) - set(states_gdf['NAME']))
print(len(npmti_states), "state shapes loaded")

# Plot the map
fig, ax = plt.subplots(1, 1, figsize=(15, 8))

npmti_states.plot(ax=ax, color='#f2f2f2', edgecolor='black', linewidth=0.8)

# Label each state with its abbreviation
# representative_point() always falls inside the shape, unlike a centroid
for _, row in npmti_states.iterrows():
    point = row.geometry.representative_point()
    ax.annotate(row['STUSPS'], xy=(point.x, point.y),
                ha='right', va='center', fontsize=10, fontweight='bold', color='darkblue')

# Overlay the trial sites
# x is longitude and y is latitude; convert to the same CRS as the state shapes
sites = gpd.GeoDataFrame(
    trials,
    geometry=gpd.points_from_xy(trials['Long'], trials['Lat']),
    crs='EPSG:4326'
).to_crs(npmti_states.crs)

sites.plot(ax=ax, color='darkorange', edgecolor='orange', markersize=50, zorder=3,
           label='Trial site')
ax.legend(loc='lower left')

ax.set_title('NPMTI Cotton Management Trial Locations (2021-2025)', fontsize=14)
ax.axis('off')
plt.tight_layout()
plt.savefig('results/trials_map.png', dpi=150, bbox_inches='tight')
plt.show()

# Number of trials at each location by year
trials_by_year = pd.crosstab(trials['State'], trials['Year'],
                             margins=True, margins_name='Total')
trials_by_year.index.name = 'Location'
print(trials_by_year)
trials_by_year.to_csv('results/trials_by_location_year.csv')

# Number of trials (years) at each location
location_trial_counts = trials.groupby(['Lat', 'Long']).size().sort_values(ascending=False)
print(location_trial_counts)

#############################Part 2: Fetch NASA POWER Weather Data#########################
# --- Step 1: NASA POWER config ---

#One row per unique location, as an array of [latitude, longitude] pairs
sites = trials[['Lat', 'Long']].dropna().drop_duplicates().to_numpy()
print(len(sites), "unique sites")
print(sites)

#One location per state: the first coordinates listed for it, rounded to 1 decimal
locations = (trials.dropna(subset=['State', 'Lat', 'Long'])
             .drop_duplicates('State')[['Lat', 'Long']].round(1).to_numpy())
print(len(locations), "unique locations")
print(locations)


NASA_POWER_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"

NASA_VARIABLES = [
    "T2M", #Temp at 2m mean C
    "T2M_MAX", #Temp at 2m max C
    "T2M_MIN", #Temp at 2m min C
    "T2MDEW", #Dew point temp at 2m C, humidity proxy
    "RH2M", #Relative humidity at 2m mean %
    "PRECTOTCORR", #Precipitation corrected mm/day
]

#30 year range
YEARS = list(range(1995, 2026))
CHECKPOINT_FILE = "data/climate_records_checkpoint.csv"

# --- Step 3: Single-request fetch (all years at once) ---
def fetch_weather(lat, lon, years, retries=3):
    """
    Fetches daily NASA POWER data for the full date range in ONE request,
    then filters to relevant growing season months (May–October) per year.
    """
    start_date = f"{min(years)}0501"
    end_date   = f"{max(years)}1031"

    params = {
        "parameters": ",".join(NASA_VARIABLES),
        "community": "AG",
        "longitude": lon,
        "latitude": lat,
        "start": start_date,
        "end": end_date,
        "format": "JSON",
        "time-standard": "LST",
    }

    for attempt in range(1, retries + 1):
        try:
            # Tuple timeout: 10s to connect, 90s to read
            response = requests.get(NASA_POWER_URL, params=params, timeout=(10, 90))
            response.raise_for_status()
            break
        except requests.exceptions.Timeout:
            print(f"    Timeout on attempt {attempt}/{retries}. Waiting 10s...")
            time.sleep(10)
        except requests.exceptions.HTTPError as e:
            print(f"    HTTP error: {e}")
            raise
    else:
        raise RuntimeError(f"All {retries} attempts timed out for ({lat:.4f}, {lon:.4f})")

    data = response.json()['properties']['parameter']
    df_all = pd.DataFrame(data)
    df_all.index = pd.to_datetime(df_all.index, format='%Y%m%d')
    df_all = df_all.replace(-999, pd.NA)

    # Filter to growing season months only (May=5 through October=10)
    df_all = df_all[df_all.index.month.isin(range(5, 11))]
    df_all['year'] = df_all.index.year

    return df_all

# --- Step 4: Pull weather data for each rounded location ---
# Resume from the checkpoint file so finished locations aren't fetched again
if os.path.exists(CHECKPOINT_FILE):
    climate = pd.read_csv(CHECKPOINT_FILE, parse_dates=['date'])
else:
    climate = pd.DataFrame(columns=['lat', 'lon'])

done = set(zip(climate['lat'], climate['lon']))

for i, (lat, lon) in enumerate(locations, start=1):
    lat, lon = float(lat), float(lon)
    if (lat, lon) in done:
        print(f"[{i}/{len(locations)}] ({lat}, {lon}) already saved, skipping")
        continue

    print(f"[{i}/{len(locations)}] Fetching ({lat}, {lon})...")
    df = fetch_weather(lat, lon, YEARS).rename_axis('date').reset_index()
    df.insert(0, 'lat', lat)
    df.insert(1, 'lon', lon)

    # Append this location to the checkpoint file right away
    df.to_csv(CHECKPOINT_FILE, mode='a', index=False,
              header=not os.path.exists(CHECKPOINT_FILE))
    time.sleep(1)  # Short pause between requests

# Reload so every column has a consistent numeric/date type
climate = pd.read_csv(CHECKPOINT_FILE, parse_dates=['date'])
# The checkpoint may hold extra points from earlier runs, so keep only the current locations
climate = climate.merge(pd.DataFrame(locations, columns=['lat', 'lon']), on=['lat', 'lon'])
print(climate.shape)
print(climate.head())

#Dendogram and clustering

import matplotlib.patches as mpatches
import numpy as np
from scipy.cluster.hierarchy import (
    dendrogram,
    fcluster,
    leaves_list,
    linkage,
    set_link_color_palette,
)
from sklearn.preprocessing import StandardScaler

# ── 1. Average the daily weather into one row per location ────────────────────
features = [
    'T2M', 'T2M_MAX', 'T2M_MIN', 'T2MDEW',
    'RH2M', 'PRECTOTCORR'
]

wv_clean = climate.dropna(subset=features).copy()
site_climate = wv_clean.groupby(['lat', 'lon'])[features].mean()

# State name for each location, used as the point label
site_states = (trials.dropna(subset=['Lat', 'Long'])
               .assign(lat=lambda d: d['Lat'].round(1), lon=lambda d: d['Long'].round(1))
               .groupby(['lat', 'lon'])['State'].first())
site_climate['State'] = site_states.reindex(site_climate.index)

# ── 2. Standardize and cluster the locations (Ward linkage) ───────────────────
k = 3
X_scaled = StandardScaler().fit_transform(site_climate[features])
Z = linkage(X_scaled, method='ward')
raw_labels = fcluster(Z, t=k, criterion='maxclust')

# Number clusters left to right along the dendrogram so both figures use the same colors
order = list(dict.fromkeys(raw_labels[leaves_list(Z)]))
site_climate['cluster'] = [order.index(label) for label in raw_labels]

# Give every daily record its location's cluster (used by the summaries below)
wv_clean = wv_clean.join(site_climate['cluster'], on=['lat', 'lon'])

print(site_climate[['State', 'cluster']])

cluster_colors = {0: '#61b17f', 1: '#a06bccd3', 2: '#d6604d'}
cluster_labels = {0: 'Hot and humid', 1: 'Hot and dry', 2: 'Cooler and humid'}

# ── 3. Dendrogram of the locations ────────────────────────────────────────────
cut_height = (Z[-k, 2] + Z[-(k - 1), 2]) / 2
set_link_color_palette([cluster_colors[i] for i in sorted(cluster_colors)])

fig, ax = plt.subplots(figsize=(12, 6))
dendrogram(
    Z,
    ax=ax,
    labels=[f"{r.State} ({lat}, {lon})" for (lat, lon), r in site_climate.iterrows()],
    leaf_rotation=45,
    leaf_font_size=9,
    color_threshold=cut_height,
    above_threshold_color='grey',   # links above the cut stay neutral gray
)
plt.setp(ax.get_xticklabels(), ha='right')
ax.axhline(y=cut_height, color='red', linestyle='--', linewidth=1,
           label=f'Cut for k={k}')
ax.set_title('Hierarchical Clustering of Trial Locations (Ward Linkage)', fontsize=14)
ax.set_ylabel('Distance')
ax.legend()
plt.tight_layout()
plt.savefig('results/cotton_climate_dendrogram.png', dpi=150, bbox_inches='tight')
plt.show()

# ── 4. Map the locations, colored by cluster ──────────────────────────────────
points = site_climate.reset_index()
points = gpd.GeoDataFrame(
    points,
    geometry=gpd.points_from_xy(points['lon'], points['lat']),
    crs='EPSG:4326'
).to_crs(npmti_states.crs)

fig, ax = plt.subplots(1, 1, figsize=(15, 8))
npmti_states.plot(ax=ax, color='#f2f2f2', edgecolor='black', linewidth=0.8)

for cluster_id, color in cluster_colors.items():
    points[points['cluster'] == cluster_id].plot(
        ax=ax, color=color, edgecolor='black', markersize=120, zorder=3
    )

# Label each state with its abbreviation
for _, row in npmti_states.iterrows():
    point = row.geometry.representative_point()
    ax.annotate(row['STUSPS'], xy=(point.x, point.y),
                ha='center', va='center', fontsize=11, fontweight='bold', color='darkblue')

patches = [mpatches.Patch(color=color, label=cluster_labels[i])
           for i, color in cluster_colors.items()]
ax.legend(handles=patches, loc='lower left', fontsize=10, title='Clusters')
ax.set_title('Cotton Trial Locations by Climate Cluster (K=3)', fontsize=14)
ax.axis('off')
plt.tight_layout()
plt.savefig('results/cotton_climate_clusters_map.png', dpi=150, bbox_inches='tight')
plt.show()

# ── Cluster summary statistics ────────────────────────────────────────────────

# Mean of each feature per cluster (in original, unscaled units — easier to interpret)
cluster_summary = wv_clean.groupby('cluster')[features].mean()
print("Cluster means (original units):")
print(cluster_summary.round(2))

# If you also want median, std, min, max, count per cluster:
cluster_summary_full = wv_clean.groupby('cluster')[features].agg(['mean', 'median', 'std', 'min', 'max'])
print("\nFull summary stats per cluster:")
print(cluster_summary_full.round(2))

# Cluster sizes
print("\nCluster sizes:")
print(wv_clean['cluster'].value_counts().sort_index())

# Optional: save to CSV for easier viewing
cluster_summary.to_csv('results/cluster_means.csv')
cluster_summary_full.to_csv('results/cluster_summary_full.csv')


# ── Config ────────────────────────────────────────────────────────────────────
cluster_colors = {0: '#61b17f', 1: '#a06bccd3', 2: '#d6604d'}
cluster_labels  = {0: 'Hot and humid', 1: 'Hot and dry', 2: 'Cooler and humid'}

features = [
    'T2M', 'T2M_MAX', 'T2M_MIN', 'T2MDEW', 'RH2M',
    'PRECTOTCORR',
]

feature_labels = {
    'T2M':               'Mean Temp (°C)',
    'T2M_MAX':           'Max Temp (°C)',
    'T2M_MIN':           'Min Temp (°C)',
    'T2MDEW':            'Dew Point (°C)',
    'RH2M':              'Rel. Humidity (%)',
    'PRECTOTCORR':       'Precipitation (mm)',
}

# ── Pre-group data once (avoids repeated df filtering inside the loop) ─────────
clusters = sorted(cluster_colors.keys())
grouped = {c: wv_clean[wv_clean['cluster'] == c][features].dropna() for c in clusters}
colors   = [cluster_colors[c] for c in clusters]

# Rainfall is plotted as May-October totals: one value per location per year
season_rain = wv_clean.groupby(['cluster', 'lat', 'lon', 'year'])['PRECTOTCORR'].sum()

box_style = {
    "patch_artist": True,
    "widths": 0.6,
    "medianprops": {"color": 'white', "linewidth": 2},
    "whiskerprops": {"linewidth": 1},
    "capprops": {"linewidth": 1},
    "flierprops": {"marker": 'o', "markersize": 2, "linestyle": 'none', "markeredgewidth": 0.5},
}

# ── Figure ────────────────────────────────────────────────────────────────────
n_cols = 4
n_rows = int(np.ceil(len(features) / n_cols))

fig, axes = plt.subplots(n_rows, n_cols, figsize=(n_cols * 4, n_rows * 3.5),
                         constrained_layout=True)
axes_flat = axes.flatten()

for ax, feat in zip(axes_flat, features):
    if feat == 'PRECTOTCORR':
        values = [season_rain.loc[c].values for c in clusters]
    else:
        values = [grouped[c][feat].values for c in clusters]
    bp = ax.boxplot(values, **box_style)

    for patch, flier, color in zip(bp['boxes'], bp['fliers'], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.85)
        flier.set(markerfacecolor=color, markeredgecolor=color)

    ax.set_title(feature_labels[feat], fontsize=10, fontweight='bold', pad=6)
    ax.set_xticks([])
    ax.spines[['top', 'right']].set_visible(False)
    ax.tick_params(axis='y', labelsize=8)

    if feat == 'PRECTOTCORR':
        ax.set_title('May–Oct Rainfall Total (mm)', fontsize=10, fontweight='bold', pad=6)

for ax in axes_flat[len(features):]:
    ax.set_visible(False)

# ── Legend ────────────────────────────────────────────────────────────────────
patches = [mpatches.Patch(color=cluster_colors[c], label=cluster_labels[c]) for c in clusters]
fig.legend(handles=patches, loc='lower right', bbox_to_anchor=(1.0, 0.02),
           fontsize=10, title='Clusters', title_fontsize=10, frameon=True)

fig.suptitle('Climate Clusters by Variable', fontsize=14, fontweight='bold')
plt.savefig('results/cluster_summary_faceted.png', dpi=150, bbox_inches='tight')
plt.show()

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

# ── Compute cluster means ─────────────────────────────────────────────────────
cluster_summary = wv_clean.groupby('cluster')[features].mean()

# ── Config ────────────────────────────────────────────────────────────────────
cluster_colors = {0: '#61b17f', 1: '#a06bccd3', 2: '#d6604d'}
cluster_labels  = {0: 'Hot and humid', 1: 'Hot and dry', 2: 'Cooler and humid'}

feature_labels = {
    'T2M':               'Mean Temp (°C)',
    'T2M_MAX':           'Max Temp (°C)',
    'T2M_MIN':           'Min Temp (°C)',
    'T2MDEW':            'Dew Point (°C)',
    'RH2M':              'Rel. Humidity (%)',
    'PRECTOTCORR':       'Precipitation (mm)',
}

clusters  = sorted(cluster_colors.keys())
n_clusters = len(clusters)
n_features = len(features)

# ── Build cell text & colors ──────────────────────────────────────────────────
# Table layout: rows = features, cols = clusters
cell_text   = []   # display strings
font_colors = []   # per-cell font color
face_colors = []   # per-cell background color

for feat in features:
    row_vals = [cluster_summary.loc[c, feat] for c in clusters]
    min_val, max_val = min(row_vals), max(row_vals)

    row_text  = []
    row_font  = []
    row_face  = []

    for c, val in zip(clusters, row_vals):
        row_text.append(f"{val:.2f}")
        row_font.append(cluster_colors[c])

        if val == max_val:
            row_face.append('#fff3cd')   # soft amber  → max
        elif val == min_val:
            row_face.append('#d6eaf8')   # soft blue   → min
        else:
            row_face.append('white')

    cell_text.append(row_text)
    font_colors.append(row_font)
    face_colors.append(row_face)

# ── Draw table ────────────────────────────────────────────────────────────────
col_labels = [cluster_labels[c] for c in clusters]
row_labels  = [feature_labels[f] for f in features]

fig, ax = plt.subplots(figsize=(13, 5))
ax.axis('off')

table = ax.table(
    cellText=cell_text,
    rowLabels=row_labels,
    colLabels=col_labels,
    cellLoc='center',
    rowLoc='right',
    loc='center',
)

table.auto_set_font_size(False)
table.set_fontsize(10)
table.scale(1.2, 1.6)

# ── Style header row ──────────────────────────────────────────────────────────
for col_idx, c in enumerate(clusters):
    cell = table[0, col_idx]
    cell.set_facecolor(cluster_colors[c])
    cell.set_text_props(color='white', fontweight='bold')

# ── Style row label column ────────────────────────────────────────────────────
for row_idx in range(1, n_features + 1):
    cell = table[row_idx, -1]
    cell.set_facecolor('#f2f2f2')
    cell.set_text_props(fontweight='bold', color='#333333')

# ── Apply font & background colors to data cells ─────────────────────────────
for row_idx, (row_font, row_face, row_text_list) in enumerate(
        zip(font_colors, face_colors, cell_text), start=1):
    for col_idx, (fcolor, bcolor) in enumerate(zip(row_font, row_face)):
        cell = table[row_idx, col_idx]
        cell.set_facecolor(bcolor)
        cell.set_text_props(color=fcolor, fontweight='bold')

# ── Legend ────────────────────────────────────────────────────────────────────
cluster_patches = [
    mpatches.Patch(color=cluster_colors[c], label=cluster_labels[c])
    for c in clusters
]
highlight_patches = [
    mpatches.Patch(color='#fff3cd', label='Max value', edgecolor='grey'),
    mpatches.Patch(color='#d6eaf8', label='Min value', edgecolor='grey'),
]
ax.legend(
    handles=cluster_patches + highlight_patches,
    loc='lower center',
    bbox_to_anchor=(0.5, -0.08),
    ncol=len(clusters) + 2,
    fontsize=9,
    frameon=False,
)

fig.suptitle('Cluster Mean Summary — Growing Season Climate Variables',
             fontsize=13, fontweight='bold', y=0.97)

plt.savefig('results/cluster_summary_table.png', dpi=150, bbox_inches='tight')
plt.show()
