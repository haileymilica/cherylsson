
import pandas as pd
from pathlib import Path

folder = Path(__file__).parent

# the purpose of this code block was to search the PEI historical registry and then create a csv with the data after, i ran into a lot of issues though
# the pei website thought my code was a robot and yeah

canada = pd.read_csv(folder / "Canada_Architectural_Styles.csv")
usa = pd.read_csv(folder / "US_Architectural_Styles.csv")

# OH CANADA OUR HOME AND NATIVE LAND
canada["Map Location"] = canada["COMMUNITY"]
canada["Map Location"] = canada["Map Location"].replace("", pd.NA)
canada["Map Location"] = canada["Map Location"].fillna(canada["Community"])
canada["Region"] = canada["Province"]

# cheryl, cue star spangled banner i dont know the lyrics tho bc im canadian. 
usa["Map Location"] = usa["City"]
usa["Region"] = usa["State"]


combined = pd.concat([canada, usa], ignore_index=True)


combined["Map Location"] = combined["Map Location"].astype("string").str.strip()
combined["Region"] = combined["Region"].astype("string").str.strip()

combined["Architectural Classifications"] = (
    combined["Architectural Classifications"]
    .fillna("")
    .astype(str)
    .str.strip()
)

classified = combined[
    combined["Map Location"].notna()
    & (combined["Map Location"] != "")
    & combined["Region"].notna()
    & (combined["Region"] != "")
    & (combined["Architectural Classifications"] != "")
].copy()


city_counts = (
    classified.groupby(["Region", "Map Location"])
    .size()
    .reset_index(name="Classified Properties")
)


city_counts = city_counts.sort_values(
    ["Region", "Classified Properties"],
    ascending=[True, False]
)


top_cities = city_counts.groupby("Region").head(1)


print("\nCITY WITH THE MOST CLASSIFIED PROPERTIES IN EACH REGION")
print("=" * 65)

for _, row in top_cities.iterrows():
    print(
        f"{row['Region']}: {row['Map Location']} "
        f"({row['Classified Properties']:,} classified properties)"
    )


city_counts.to_csv(
    folder / "All_Cities_Ranked_by_Classified_Properties.csv",
    index=False
)

top_cities.to_csv(
    folder / "Top_City_by_Region.csv",
    index=False
)

print("\nSaved:")
print("- Top_City_by_Region.csv")
print("- All_Cities_Ranked_by_Classified_Properties.csv")

# are u a csv fan or a table person more
