import pandas as pd
import pickle
from catboost import CatBoostRegressor
from sklearn.model_selection import train_test_split

df = pd.read_csv("C:\\Users\\palan\\OneDrive\\Desktop\\land price predictor\\chennai_full_land_dataset.csv")

X = df.drop("price", axis=1)
y = df["price"]

cat_features = ["location", "land_type"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

model = CatBoostRegressor(
    iterations=300,
    learning_rate=0.1,
    depth=6,
    verbose=100
)

model.fit(X_train, y_train, cat_features=cat_features)

pickle.dump(model, open("model.pkl", "wb"))

print("Model saved as model.pkl")