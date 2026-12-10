"""Compare accessibility and environment predictors for historical reporting counts.
Input: one row per equal-area land cell, with independent spatial blocks.
This script does not train on short field sessions and never infers true absence.
"""
import argparse
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestRegressor
from sklearn.dummy import DummyRegressor
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ENV=["forest_pct","wetland_pct","protected_pct","land_cover_diversity"]
ACCESS=["road_density","trail_density","population_density"]

def run(csv_path,output="outputs"):
    df=pd.read_csv(csv_path)
    cols=["cell_id","spatial_block","records"]+ENV+ACCESS
    missing=set(cols)-set(df)
    if missing: raise ValueError(f"Missing columns: {sorted(missing)}")
    if df[cols].isna().any().any(): raise ValueError("Resolve missing inputs explicitly; don't silently replace them with zero.")
    if df.cell_id.duplicated().any() or (df.records<0).any(): raise ValueError("Use unique cells and nonnegative counts.")
    if df.spatial_block.nunique()<3 or len(df)<30: raise ValueError("Need at least 30 cells and 3 independent spatial blocks.")
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    cv=GroupKFold(n_splits=min(5,df.spatial_block.nunique()))
    y=df.records
    metrics=[]; predictions=df[["cell_id","spatial_block","records"]].copy()
    for name,features in [("baseline",ENV+ACCESS),("environment",ENV),("accessibility",ACCESS),("combined",ENV+ACCESS)]:
        model=DummyRegressor(strategy="mean") if name=="baseline" else RandomForestRegressor(n_estimators=200,min_samples_leaf=5,random_state=42,n_jobs=-1)
        pred=cross_val_predict(model,df[features],y,groups=df.spatial_block,cv=cv)
        predictions[name+"_prediction"]=pred
        metrics.append(dict(model=name,MAE=mean_absolute_error(y,pred),RMSE=mean_squared_error(y,pred)**.5,R2=r2_score(y,pred)))
    metrics=pd.DataFrame(metrics)
    predictions["combined_residual"]=y-predictions["combined_prediction"]
    metrics.to_csv(out/"model_metrics.csv",index=False); predictions.to_csv(out/"predictions.csv",index=False)
    ax=metrics.set_index("model")["MAE"].plot.bar(color="#27765b",rot=15)
    ax.set_ylabel("Mean absolute error (records)");ax.set_title("Spatially held-out prediction error (lower is better)")
    plt.tight_layout();plt.savefig(out/"model_comparison.png",dpi=180);plt.close()
    plt.scatter(y,predictions["combined_prediction"],alpha=.5,color="#27765b")
    lo=min(y.min(),predictions.combined_prediction.min()); hi=max(y.max(),predictions.combined_prediction.max())
    plt.plot([lo,hi],[lo,hi],"--",color="gray");plt.xlabel("Observed record count");plt.ylabel("Held-out predicted count")
    plt.title("Combined model: observed vs. predicted reporting");plt.tight_layout();plt.savefig(out/"observed_vs_predicted.png",dpi=180);plt.close()
    return metrics

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("csv");p.add_argument("--output",default="outputs")
    a=p.parse_args();print(run(a.csv,a.output).to_string(index=False))
