
import pandas as pd
from pathlib import Path
from collections import Counter

FOLDER = Path("/Users/haileylewicki/cheryls-womb/Boston_Project")

# so this code was looking at my two CSVs of data and then compiling the top styles in each city 

CANADA_FILE = FOLDER / "Canada_Architectural_Styles.csv"
USA_FILE = FOLDER / "US_Architectural_Styles.csv"

OUTPUT_FILE = FOLDER / "Top_Architectural_Styles_by_Area.csv"

areas = {
    "NOVA SCOTIA": [
        "Halifax", "Cape Breton", "East Hants",
        "Lunenburg", "West Hants"
    ],
    "NEW BRUNSWICK": [
        "Moncton", "Saint John", "Fredericton",
        "Dieppe", "Riverview"
    ],
    "PRINCE EDWARD ISLAND": [
        "Charlottetown", "Summerside", "Stratford",
        "Three Rivers", "Cornwall"
    ],
    "MAINE": [
        "Portland", "Lewiston", "Bangor",
        "South Portland", "Auburn"
    ],
    "VERMONT": [
        "Burlington", "South Burlington", "Colchester",
        "Rutland", "Bennington"
    ],
    "NEW HAMPSHIRE": [
        "Manchester", "Nashua", "Concord",
        "Dover", "Derry"
    ],
    "MASSACHUSETTS": [
        "Boston", "Worcester", "Springfield",
        "Cambridge", "Lowell"
    ],
    "RHODE ISLAND": [
        "Providence", "Cranston", "Warwick",
        "Pawtucket", "East Providence"
    ],
    "CONNECTICUT": [
        "Bridgeport", "New Haven", "Stamford",
        "Hartford", "Waterbury"
    ]
}

canada = pd.read_csv(CANADA_FILE)
usa = pd.read_csv(USA_FILE)

# Canadian records WOOHO
# we are finally on analysis you should be proud, except the no one reads these. im talking to git hub. 
canada["Map Location"] = (
    canada["COMMUNITY"].fillna("").astype(str)
    if "COMMUNITY" in canada.columns
    else ""
)

if "Community" in canada.columns:
    canada["Map Location"] = (
        canada["Map Location"].replace("", pd.NA)
        .fillna(canada["Community"].astype(str))
    )

canada["Map Jurisdiction"] = (
    canada["Province"].fillna("").astype(str).str.upper()
)

# AMERICA AMERICA AMERICA 
usa["Map Location"] = usa["City"].fillna("").astype(str)
usa["Map Jurisdiction"] = usa["State"].fillna("").astype(str).str.upper()

# should new england just join canada? and should new york be included- hot take yes and no
data = pd.concat([canada, usa], ignore_index=True)

results = []

for jurisdiction, selected_areas in areas.items():

    jurisdiction_data = data[
        data["Map Jurisdiction"].str.upper() == jurisdiction
    ]

    for area in selected_areas:

        # dont care about capitals, dont care about grammar, i need to wash my hair woo hoo
        matching_records = jurisdiction_data[
            jurisdiction_data["Map Location"]
            .str.strip()
            .str.casefold() == area.casefold()
        ]

        style_counts = Counter()

        for _, record in matching_records.iterrows():

            styles = record["Architectural Classifications"]

            if pd.isna(styles):
                continue

            # its 1am im crying
            # styles 
            unique_styles = {
                style.strip()
                for style in str(styles).split(";")
                if style.strip()
            }

            style_counts.update(unique_styles)

        # GOTHIC IS NOT THE SAME AS GOTHIC REVIVAL COLONIAL IS NOT THE SAME AS COLONIAL REVIVAL OKAY OMG

        top_styles = style_counts.most_common(5)

        if top_styles:
            for rank, (style, count) in enumerate(top_styles, start=1):
                results.append({
                    "Jurisdiction": jurisdiction,
                    "Area": area,
                    "Rank": rank,
                    "Architectural Style": style,
                    "Property Count": count,
                    "Matched Records": len(matching_records)
                })

        else:
            results.append({
                "Jurisdiction": jurisdiction,
                "Area": area,
                "Rank": None,
                "Architectural Style": "No classified records found",
                "Property Count": 0,
                "Matched Records": len(matching_records)
            })

results_df = pd.DataFrame(results)

results_df.to_csv(OUTPUT_FILE, index=False)

print("\nTOP ARCHITECTURAL STYLES BY AREA")
print("=" * 60)

for (jurisdiction, area), group in results_df.groupby(
    ["Jurisdiction", "Area"], sort=False
):

    print(f"\n{area}, {jurisdiction}")

    for _, row in group.iterrows():

        if pd.notna(row["Rank"]):
            print(
                f"{int(row['Rank'])}. "
                f"{row['Architectural Style']}: "
                f"{int(row['Property Count'])} properties"
            )
        else:
            print(row["Architectural Style"])

    print(f"Total matched records: {group['Matched Records'].iloc[0]}")

print("\nCompleted GIRL!")
print(f"Results saved to: {OUTPUT_FILE}")

#OH MY GOD CHERYL WE'VE DONE IT! -cheryl is the computer- notice this file is in her womb- thats right 
