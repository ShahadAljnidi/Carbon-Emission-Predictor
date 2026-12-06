"""Train candidate models, pick the best by cross-validation, save it."""

import ast

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from carbonapp.config import Settings
from carbonapp.features import CATEGORICAL, CSV_TO_FIELD, NUMERIC, build_features

SEED= 42



def load_data(path):
    df= pd.read_csv(path)
    df['Vehicle Type'] = df['Vehicle Type'].fillna('None')
    df = df.rename(columns=CSV_TO_FIELD)
    df['recycling'] = df['recycling'].apply(ast.literal_eval)
    df['cooking_with'] = df['cooking_with'].apply(ast.literal_eval)
    return df


def make_pipeline(model):
    binary= [c for c in build_features(load_data_sample()).columns
             if c.startswith(('recycle_','cook_'))]
    prep= ColumnTransformer([
        ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CATEGORICAL),
        ('num', StandardScaler(), NUMERIC),
        ('bin', 'passthrough', binary)
    ])
    return Pipeline([('prep', prep), ('model', model)])


def load_data_sample():
    return load_data(Settings().data_path).head(5)


def with_log(pipe):
    return TransformedTargetRegressor(regressor=pipe, func=np.log1p, inverse_func=np.expm1)



def main():
    settings= Settings()
    df= load_data(settings.data_path)
    X= build_features(df)
    y= df['CarbonEmission']
    X_train, X_test, y_train, y_test= train_test_split(
        X,y, test_size=0.2, random_state=SEED
    )

    bases= {
        'baseline_mean': DummyRegressor(strategy='mean'),
        'ridge': Ridge(alpha=1.0),
        'hist_gb': HistGradientBoostingRegressor(random_state=SEED)
    }
    candidates= {}
    for name, model in bases.items():
        candidates[name]= make_pipeline(model)
        if name != 'baseline_mean':
            candidates[f'{name}_log']= with_log(make_pipeline(model))

    print('5-fold CV on the training set (MAE, lower is better)')
    scores= {}
    for name, est in candidates.items():
        mae= -cross_val_score(est, X_train, y_train, cv=5,
                              scoring='neg_mean_absolute_error').mean()
        scores[name]= mae
        print(f'{name:<16} {mae:8.1f}')


    best= min(scores, key=scores.get)
    model= candidates[best].fit(X_train,y_train)
    pred= model.predict(X_test)
    metrics= {
        'mae': float(mean_absolute_error(y_test, pred)),
        'rmse': float(np.sqrt(mean_squared_error(y_test, pred))),
        'r2': float(r2_score(y_test, pred))
    }
    print(f'\nBest: {best}. Test set: {metrics}')

    settings.model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {'model': model, 'name': best, 'metrics': metrics, 'columns': list(X.columns)},
        settings.model_path,
    )
    print(f'Saved to {settings.model_path}')



if __name__ == "__main__":
    main()