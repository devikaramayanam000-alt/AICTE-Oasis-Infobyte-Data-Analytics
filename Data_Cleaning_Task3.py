"""Task 3: Cleaning Data (plain Python version)
Keep messy_customer_data.csv in the SAME folder as this file, then run:  python Data_Cleaning_Task3.py
Close each chart window to continue.
"""

class Markdown(str): pass
def display(x): print(x)


# # Task 3: Cleaning Data (Beginner-Friendly Notebook)
# 
# ## The story
# Imagine a shop owner gives you a customer sheet typed by five different staff members. One wrote "Male", another "male", another "M". Dates look like `2023-05-14`, `14/05/2023` and `May 14, 2023` in the same column. Some customers appear twice, some ages are 250, and some cells are empty.
# 
# You cannot count or chart anything correctly until you tidy this sheet. **That tidying is data cleaning**, and in real jobs it is about 60% of an analyst's work.
# 
# ## What you will do (matches the task checklist)
# | Step | What we do | Checklist item |
# |---|---|---|
# | 1 | Load the data and write a **data quality report** | Load + quality report |
# | 2 | Make text and dates consistent (**standardisation**) | Standardisation |
# | 3 | Remove **duplicate** rows | Duplicate removal |
# | 4 | Fix impossible values (wrong ages) | Range anomalies |
# | 5 | Fill or drop **missing values**, with a reason for each column | Missing data handling |
# | 6 | Detect **outliers** with the IQR method and decide what to do | Outlier detection |
# | 7 | Correct **data types** | Data type correction |
# | 8 | Build the **before vs after** table | Before vs after summary |
# | 9 | **Save** the clean CSV | Save cleaned dataset |
# 
# **Why this order?** We standardise first, because "Mumbai" and "MUMBAI " look different to a computer. If we removed duplicates first, we would miss hidden duplicates.
# 
# **Tools:** Python, pandas, numpy, matplotlib (only for two small charts), Jupyter Notebook.


# ## 0. Import libraries
# `import` switches on extra toolkits. `pd` = pandas (tables, like Excel), `np` = numpy (numbers), `plt` = matplotlib (charts).

import os, glob
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings("ignore")

pd.set_option("display.max_columns", None)
print(pd.set_option("display.width", 200))


# ## 1. Load the dataset and build the data quality report
# 
# **Excel twin:** open the file and scroll through it, filtering each column to look for blanks and odd values.
# **Python:** a few commands do the same for the whole table at once.

# Looks for the CSV next to this file (or lets you upload it in Google Colab).
FILE = "messy_customer_data.csv"
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
found = [p for p in (os.path.join(HERE, FILE), os.path.join(os.getcwd(), FILE), os.path.join("/content", FILE)) if os.path.exists(p)]
if found:
    FILE = found[0]
else:
    try:
        from google.colab import files
        print("CSV not found. Please upload messy_customer_data.csv")
        FILE = list(files.upload().keys())[0]
    except ImportError:
        raise FileNotFoundError("messy_customer_data.csv not found. Put it in the SAME folder as this notebook or script.")

df_raw = pd.read_csv(FILE)          # untouched copy, used for the before vs after comparison
df = df_raw.copy()                  # we will clean this copy
print("Loaded:", FILE)
display(df.head(10))

print("Shape (rows, columns):", df.shape)

report = pd.DataFrame({
    "dtype": df.dtypes.astype(str),
    "nulls": df.isnull().sum(),
    "null_%": (df.isnull().mean() * 100).round(1),
    "unique_values": df.nunique()
})
print("\nDATA QUALITY REPORT")
display(report)
print("Exact duplicate rows:", df.duplicated().sum())


# **How to read the report**
# - `dtype` is the type of each column. `object` means text. Age shows as `float64` only because blanks force decimals.
# - `nulls` is the number of empty cells, like counting blanks in an Excel column.
# - `unique_values` is useful for text columns. Gender should have 2 values, but it has many, which means inconsistent spelling.

print("GENDER values:\n", df["Gender"].value_counts(dropna=False), "\n")
print("CITY values:\n", df["City"].value_counts(dropna=False), "\n")
print("PAYMENT values:\n", df["Payment_Method"].value_counts(dropna=False), "\n")
print("Sample SIGNUP_DATE values:", df["Signup_Date"].dropna().sample(6, random_state=1).tolist())
print("Sample PURCHASE_AMOUNT values:", df["Purchase_Amount"].dropna().sample(6, random_state=1).tolist())
print("\nAGE range check:")
display(df["Age"].describe())


# **Problems found (write this in your own words too):**
# 1. **Inconsistent text:** Gender (`M`, `male`, `FEMALE`, ` Male`), City (`mumbai`, `MUMBAI`, `Mumbai `) and Payment_Method (`upi`, `UPI`).
# 2. **Three date formats** in one column, stored as text.
# 3. **Purchase_Amount is text** (`$2,528`, `1234.5`), so it cannot be added up.
# 4. **Impossible ages** (negative, 0, 150, 250, 999).
# 5. **Extreme purchase amounts** (for example 999999) that look like typing mistakes.
# 6. **Missing values** in many columns.
# 7. **Duplicate rows**.


# ### Save the "before" numbers
# We store the starting state so the final before vs after table is honest. The dictionary `expected` says what the right type of each column is.

expected = {"Customer_ID": "text", "Name": "text", "Gender": "text", "Age": "int", "City": "text",
            "Signup_Date": "date", "Purchase_Amount": "float", "Rating": "int", "Payment_Method": "text"}

def dtype_ok(series, kind):
    if kind == "text":  return pd.api.types.is_string_dtype(series) or pd.api.types.is_object_dtype(series)
    if kind == "int":   return pd.api.types.is_integer_dtype(series)
    if kind == "float": return pd.api.types.is_float_dtype(series)
    if kind == "date":  return pd.api.types.is_datetime64_any_dtype(series)

def summarise(data):
    ok = sum(dtype_ok(data[c], k) for c, k in expected.items())
    return {"Row count": len(data),
            "Total null cells": int(data.isnull().sum().sum()),
            "Duplicate rows": int(data.duplicated().sum()),
            "Columns with correct dtype": f"{ok} of {len(expected)}"}

before = summarise(df_raw)
nulls_before = df_raw.isnull().sum()
print(before)


# ## 2. Standardisation (make the same thing look the same)
# 
# **Excel twin:** Find & Replace, TRIM(), PROPER(), and Format Cells as Date.
# 
# | Column | Problem | Fix |
# |---|---|---|
# | Gender | `M`, `male`, ` Male`, `FEMALE` | trim spaces, lowercase, then map to **Male / Female** |
# | City | `mumbai`, `MUMBAI `, `Mumbai` | trim spaces, then Title Case |
# | Payment_Method | `upi`, `credit card` | lowercase, then map to clean names |
# | Signup_Date | 3 date formats | convert each to a real date |
# | Purchase_Amount | `$2,528` text | remove `$` and `,`, then convert to number |
# 
# The pattern is always the same: **take the column, clean it, put it back.**

# --- Gender ---
df["Gender"] = df["Gender"].str.strip().str.lower().map({"m": "Male", "male": "Male", "f": "Female", "female": "Female"})

# --- City ---
df["City"] = df["City"].str.strip().str.title()

# --- Payment method ---
df["Payment_Method"] = df["Payment_Method"].str.strip().str.lower().map(
    {"credit card": "Credit Card", "debit card": "Debit Card", "upi": "UPI", "cash": "Cash"})

# --- Purchase amount: text -> number ---
df["Purchase_Amount"] = pd.to_numeric(
    df["Purchase_Amount"].str.replace("$", "", regex=False).str.replace(",", "", regex=False))

# --- Signup date: three formats -> real dates (we assume day/month/year, the Indian style) ---
def parse_date(x):
    if pd.isna(x):
        return pd.NaT
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%B %d, %Y"):
        try:
            return pd.to_datetime(x, format=fmt)
        except ValueError:
            pass
    return pd.NaT

df["Signup_Date"] = pd.to_datetime(df["Signup_Date"].apply(parse_date))

print("Gender:", df["Gender"].value_counts().to_dict())
print("City:", df["City"].value_counts().to_dict())
print("Payment:", df["Payment_Method"].value_counts().to_dict())
print("Signup_Date dtype:", df["Signup_Date"].dtype, "| earliest:", df["Signup_Date"].min().date(), "| latest:", df["Signup_Date"].max().date())


# **Observation:** Gender now has 2 values, City has 6 clean names, Payment_Method has 4 values, dates are real dates, and Purchase_Amount is a number. Nothing was deleted, only made consistent.


# ## 3. Duplicate removal
# 
# **Excel twin:** Data tab, then Remove Duplicates.
# **SQL twin:** `SELECT DISTINCT *`.
# 
# Because we standardised first, **hidden duplicates** (the same customer written as `Mumbai` and `MUMBAI`) now show up as real duplicates.

exact_before_cleaning = int(df_raw.duplicated().sum())
dups_now = int(df.duplicated().sum())
rows_before = len(df)

df = df.drop_duplicates().reset_index(drop=True)

display(Markdown(f'''
**Observations**
- Exact duplicates in the raw file: **{exact_before_cleaning}**.
- Duplicates after standardising: **{dups_now}** (so **{dups_now - exact_before_cleaning} hidden duplicates** were revealed by cleaning the text first).
- Rows: **{rows_before} → {len(df)}** (removed **{rows_before - len(df)}** duplicate rows).
'''))


# ## 4. Fix impossible values (range anomalies)
# 
# An age of 250 or -5 is impossible. These are **errors**, not outliers to keep. We treat them as missing, then fill them properly in the next step.
# Our rule: customers must be between **18 and 100** years old.

bad_age = (df["Age"] < 18) | (df["Age"] > 100)
print("Impossible ages found:", sorted(df.loc[bad_age, "Age"].tolist()))
df.loc[bad_age, "Age"] = np.nan
print("Age range now:", df["Age"].min(), "to", df["Age"].max())


# ## 5. Missing value handling (choose a strategy per column and justify it)
# 
# **Excel twin:** type a value into the blank cells, or delete the row.
# 
# | Column | Strategy | Reason |
# |---|---|---|
# | **Age** | Fill with **median** | Age is a number. The median is not pulled by extreme values. |
# | **Purchase_Amount** | Fill with **median** | Money amounts are skewed, so the median is safer than the mean. |
# | **Rating** (1 to 5) | Fill with **mode** (most common) | Ratings are whole-number categories. An average like 3.4 would be meaningless. |
# | **Gender, City, Payment_Method** | Fill with **"Unknown"** | These are categories. Guessing someone's gender or city would invent data. |
# | **Signup_Date** | **Delete the row** | A date cannot be guessed, and it is only a small share of rows. |
# 
# *Forward fill (copying the value from the row above) is only sensible for ordered data such as daily temperatures, so we do not use it here.*

print("Nulls BEFORE filling:")
print(df.isnull().sum()[df.isnull().sum() > 0].to_string())

df["Age"] = df["Age"].fillna(df["Age"].median())
df["Purchase_Amount"] = df["Purchase_Amount"].fillna(df["Purchase_Amount"].median())
df["Rating"] = df["Rating"].fillna(df["Rating"].mode()[0])
for col in ["Gender", "City", "Payment_Method"]:
    df[col] = df[col].fillna("Unknown")

rows_before = len(df)
df = df.dropna(subset=["Signup_Date"]).reset_index(drop=True)

print("\nRows dropped because Signup_Date was missing:", rows_before - len(df))
print("Total nulls AFTER:", int(df.isnull().sum().sum()))


# ## 6. Outlier detection (IQR method)
# 
# An **outlier** is a value far from the rest.
# **IQR method:** `Q1` = 25th percentile, `Q3` = 75th percentile, `IQR = Q3 - Q1`.
# Anything below `Q1 - 1.5 x IQR` or above `Q3 + 1.5 x IQR` is flagged. **Excel twin:** the box-and-whisker chart uses the same rule.
# 
# Flagging is only half the job. You must decide **cap, remove, or keep**, and write down why.

def iqr_bounds(s):
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    return q1 - 1.5 * iqr, q3 + 1.5 * iqr

for col in ["Age", "Purchase_Amount", "Rating"]:
    low, high = iqr_bounds(df[col])
    n_out = int(((df[col] < low) | (df[col] > high)).sum())
    print(f"{col:16s} allowed range: {low:10.1f} to {high:10.1f}   outliers: {n_out}")


# **Decisions**
# - **Age:** 0 outliers after fixing the impossible ages, so **retain**.
# - **Rating:** 1 to 5 is a fixed scale, so **retain**.
# - **Purchase_Amount:** the IQR rule flags some values. A few are huge (for example 999999 when normal purchases are about 2,500), which look like typing mistakes. The rest are only mildly high or low. We **cap** all flagged values at the IQR limits instead of deleting the customer, so we keep every row and limit the damage. Capping changes the mildly-high values very little.

low, high = iqr_bounds(df["Purchase_Amount"])
n_capped = int(((df["Purchase_Amount"] < low) | (df["Purchase_Amount"] > high)).sum())
print("Max amount BEFORE capping:", df["Purchase_Amount"].max())
amount_before_cap = df["Purchase_Amount"].copy()

df["Purchase_Amount"] = df["Purchase_Amount"].clip(lower=low, upper=high)

n_huge = int((amount_before_cap > 10000).sum())
print("Rows capped:", n_capped, "(of which", n_huge, "were huge, above 10,000, clearly typing mistakes)")
print("Max amount AFTER capping:", round(df["Purchase_Amount"].max(), 2))


# ## 7. Data type correction
# 
# **Excel twin:** Format Cells (Number, Text, Date).
# Right types matter: you cannot do maths on text, and you cannot sort dates stored as text.

df["Customer_ID"] = df["Customer_ID"].astype(str)
df["Age"] = df["Age"].astype(int)
df["Rating"] = df["Rating"].astype(int)
df["Purchase_Amount"] = df["Purchase_Amount"].astype(float).round(2)
# Signup_Date is already datetime64 from Step 2

print(pd.DataFrame({"dtype now": df.dtypes.astype(str), "expected": pd.Series(expected)}))


# ## 8. Before vs after summary

after = summarise(df)
comparison = pd.DataFrame({"Before cleaning": before, "After cleaning": after})
display(comparison)

fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))

nb = nulls_before[nulls_before > 0].sort_values()
axes[0].barh(nb.index, nb.values, color="indianred")
axes[0].set_title("Missing values per column (BEFORE cleaning)")
axes[0].set_xlabel("Number of empty cells")

axes[1].boxplot([amount_before_cap, df["Purchase_Amount"]])
axes[1].set_xticklabels(["Before capping", "After capping"])
axes[1].set_title("Purchase_Amount outliers")
axes[1].set_ylabel("Amount")

plt.tight_layout()
plt.show()


# **Observation:** The left chart shows where the data was empty before cleaning. The right chart shows how a few extreme amounts stretched the scale before capping. After capping, the amounts sit in a sensible range and every column has the correct data type.


# ## 9. Save the cleaned dataset

df.to_csv("clean_customer_data.csv", index=False)

check = pd.read_csv("clean_customer_data.csv")
print("Saved clean_customer_data.csv with", check.shape[0], "rows and", check.shape[1], "columns")
print("Nulls in saved file:", int(check.isnull().sum().sum()))
display(check.head())


# ## Conclusion
# - Started with **525 messy rows** and finished with a clean, analysis-ready file.
# - **Standardisation first** exposed hidden duplicates.
# - Every column got a **strategy and a reason**: median for skewed numbers, mode for ratings, "Unknown" for categories, row deletion for dates.
# - Outliers were **detected with IQR** and each got a documented decision: retain or cap.
# - Data types were corrected so the file is ready for charts, SQL, Excel or Power BI.
# 
# **Skills shown:** data quality checking, imputation, deduplication, standardisation, outlier handling and documenting decisions.
