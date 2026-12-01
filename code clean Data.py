import numpy as np
import pandas as pd

df = pd.read_csv("WA_Fn-UseC_-HR-Employee-Attrition.csv")
print(df.head())
print(df.shape)
df.info()

print(df.isnull().sum().sum())
for col in df.select_dtypes(exclude=np.number).columns:
    print(col, df[col].astype(str).str.strip().isin(["", "?", "NA", "N/A", "null"]).sum())
print(df.duplicated().sum())

df = df.drop(columns=["EmployeeCount", "Over18", "StandardHours", "EmployeeNumber"])

for col in df.select_dtypes(include=np.number).columns:
    if df[col].nunique() > 2:
        q1 = df[col].quantile(0.25)
        q3 = df[col].quantile(0.75)
        iqr = q3 - q1
        n = ((df[col] < q1 - 1.5 * iqr) | (df[col] > q3 + 1.5 * iqr)).sum()
        print(col, n)

df["Attrition"] = df["Attrition"].map({"No": 0, "Yes": 1})
df["OverTime"] = df["OverTime"].map({"No": 0, "Yes": 1})
df["Gender"] = df["Gender"].map({"Female": 0, "Male": 1})
df["BusinessTravel"] = df["BusinessTravel"].map({"Non-Travel": 0, "Travel_Rarely": 1, "Travel_Frequently": 2})

df = pd.get_dummies(df, columns=["Department", "EducationField", "JobRole", "MaritalStatus"], drop_first=True, dtype=int)

print(df.shape)
print(df.isnull().sum().sum())
print(df.select_dtypes(exclude=np.number).columns.tolist())

df.to_csv("clean_data.csv", index=False)