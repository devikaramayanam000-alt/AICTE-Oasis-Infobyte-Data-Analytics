"""
Project 2: Exploratory Data Analysis (EDA) on Retail Sales Data
Dataset note: the included CSV is a reproducible SYNTHETIC practice dataset,
not real customer or company data.
Run: python Retail_Sales_EDA.py
"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

DATA = Path(__file__).with_name("retail_sales_dataset.csv")
OUT = Path(__file__).with_name("charts")
OUT.mkdir(exist_ok=True)

df = pd.read_csv(DATA, parse_dates=["Date"])
print("DATASET OVERVIEW")
print("Shape:", df.shape)
print("\nData types:\n", df.dtypes)
print("\nMissing values:\n", df.isna().sum())
print("\nDescriptive statistics:\n", df[["Age","Quantity","Price_per_Unit","Total_Amount"]].describe())

df["Month"] = df["Date"].dt.to_period("M").astype(str)
df["Quarter"] = df["Date"].dt.to_period("Q").astype(str)
df["Age_Group"] = pd.cut(df["Age"], [17,25,35,45,55,65,100],
                         labels=["18–25","26–35","36–45","46–55","56–65","66+"])

monthly = df.groupby("Month")["Total_Amount"].sum()
quarterly = df.groupby("Quarter")["Total_Amount"].sum()
age_counts = df["Age_Group"].value_counts().sort_index()
gender_counts = df["Gender"].value_counts()
top_products = df.groupby("Product")["Quantity"].sum().sort_values(ascending=False).head(10)
category_revenue = df.groupby("Product_Category")["Total_Amount"].sum().sort_values(ascending=False)

sns.set_theme()
fig, ax = plt.subplots(figsize=(11,5)); monthly.plot(ax=ax, marker="o")
ax.set(title="Monthly Retail Sales", xlabel="Month", ylabel="Revenue"); plt.xticks(rotation=60); plt.tight_layout(); fig.savefig(OUT/"monthly_sales_trend.png", dpi=160); plt.close(fig)
fig, ax = plt.subplots(figsize=(9,5)); quarterly.plot(kind="line", marker="o", ax=ax)
ax.set(title="Quarterly Retail Sales", xlabel="Quarter", ylabel="Revenue"); plt.tight_layout(); fig.savefig(OUT/"quarterly_sales_trend.png", dpi=160); plt.close(fig)
fig, ax = plt.subplots(figsize=(8,5)); age_counts.plot(kind="bar", ax=ax)
ax.set(title="Customer Age Group Distribution", xlabel="Age group", ylabel="Transactions"); plt.tight_layout(); fig.savefig(OUT/"age_group_distribution.png", dpi=160); plt.close(fig)
fig, ax = plt.subplots(figsize=(6,4)); gender_counts.plot(kind="bar", ax=ax)
ax.set(title="Transactions by Gender", xlabel="Gender", ylabel="Transactions"); plt.tight_layout(); fig.savefig(OUT/"gender_breakdown.png", dpi=160); plt.close(fig)
fig, ax = plt.subplots(figsize=(9,5)); top_products.plot(kind="bar", ax=ax)
ax.set(title="Top 10 Products by Quantity Sold", xlabel="Product", ylabel="Units sold"); plt.tight_layout(); fig.savefig(OUT/"top_10_products.png", dpi=160); plt.close(fig)
fig, ax = plt.subplots(figsize=(7,5)); category_revenue.plot(kind="bar", ax=ax)
ax.set(title="Revenue by Product Category", xlabel="Category", ylabel="Revenue"); plt.tight_layout(); fig.savefig(OUT/"revenue_by_category.png", dpi=160); plt.close(fig)
fig, ax = plt.subplots(figsize=(7,5)); sns.heatmap(df[["Age","Quantity","Price_per_Unit","Total_Amount"]].corr(), annot=True, cmap="coolwarm", fmt=".2f", ax=ax)
ax.set_title("Correlation Heatmap"); plt.tight_layout(); fig.savefig(OUT/"correlation_heatmap.png", dpi=160); plt.close(fig)
fig, ax = plt.subplots(figsize=(8,5)); sns.boxplot(data=df, x="Product_Category", y="Total_Amount", ax=ax)
ax.set(title="Transaction Amount by Product Category", xlabel="Category", ylabel="Transaction amount"); plt.tight_layout(); fig.savefig(OUT/"additional_category_boxplot.png", dpi=160); plt.close(fig)

print("\nKEY FINDINGS")
print(f"Total revenue: {df['Total_Amount'].sum():,.2f}")
print(f"Average transaction amount: {df['Total_Amount'].mean():,.2f}")
print("Highest-revenue category:", category_revenue.index[0])
print("Most units sold:", top_products.index[0])
print("\nCharts saved to:", OUT)
